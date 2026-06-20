import os
import time
import re
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import logging

from app.ingestion import ingest_pdf
from app.vector_store import (
    upsert_chunks_to_vector_store,
    query_vector_store,
    delete_index,
    init_pinecone_index,
    USE_PINECONE
)
from app.llm import generate_answer
from app.guardrails import check_query_safety, check_response_safety

def get_pdf_dir() -> str:
    """
    Resolves the 'data' directory. Prioritizes the workspace root level 
    data directory, falling back to local current directory.
    """
    workspace_data = os.path.abspath(os.path.join(
        os.path.dirname(__file__), "..", "..", "data"
    ))
    if os.path.exists(workspace_data):
        return workspace_data
    return "data"

# Load environment configs
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MainServer")

app = FastAPI(title="Monkbot RAG Backend")

# Setup CORS to allow Vite frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global ingestion state tracking
ingestion_state = {
    "status": "idle",
    "total_files": 0,
    "processed_files": [],
    "current_file": "",
    "total_chunks": 0,
    "start_time": 0.0,
    "elapsed_time": 0.0,
    "error": None
}

class QueryRequest(BaseModel):
    query: str
    top_k: int = 5

class QueryResponse(BaseModel):
    answer: str
    retrieved_chunks: List[Dict[str, Any]]
    latencies: Dict[str, float]

def run_ingestion_background():
    """
    Background worker that runs the parallel PDF ingestion pipeline.
    """
    global ingestion_state
    try:
        ingestion_state["status"] = "processing"
        ingestion_state["start_time"] = time.time()
        ingestion_state["processed_files"] = []
        ingestion_state["total_chunks"] = 0
        ingestion_state["error"] = None
        
        pdf_dir = get_pdf_dir()
        if not os.path.exists(pdf_dir):
            os.makedirs(pdf_dir, exist_ok=True)
            
        pdf_files = [f for f in os.listdir(pdf_dir) if f.lower().endswith('.pdf')]
        ingestion_state["total_files"] = len(pdf_files)
        
        if len(pdf_files) == 0:
            ingestion_state["status"] = "completed"
            logger.info("No PDF files to ingest.")
            return

        # Ensure Pinecone index exists if configured
        if USE_PINECONE:
            init_pinecone_index(force_check=True)
        else:
            from app.vector_store import init_faiss_index
            init_faiss_index()
        
        for filename in pdf_files:
            ingestion_state["current_file"] = filename
            pdf_path = os.path.join(pdf_dir, filename)
            
            # Ingest & chunk using parallel worker pools
            chunks = ingest_pdf(pdf_path, chunk_size=800, overlap=200)
            
            if chunks:
                # Upsert to Pinecone/FAISS vector store
                success = upsert_chunks_to_vector_store(chunks)
                if success:
                    ingestion_state["total_chunks"] += len(chunks)
                    ingestion_state["processed_files"].append(filename)
                else:
                    raise Exception(f"Failed to upsert embeddings for {filename}.")
            
        ingestion_state["status"] = "completed"
        ingestion_state["current_file"] = ""
        ingestion_state["elapsed_time"] = time.time() - ingestion_state["start_time"]
        logger.info(f"Ingestion worker finished. Ingested {len(ingestion_state['processed_files'])} PDFs, {ingestion_state['total_chunks']} chunks.")
    except Exception as e:
        ingestion_state["status"] = "failed"
        ingestion_state["error"] = str(e)
        ingestion_state["current_file"] = ""
        logger.error(f"Error in background ingestion: {e}")

def lexical_rerank(query: str, chunks: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Reranks retrieved candidate chunks using a lightweight lexical keyword match metric.
    """
    if not chunks:
        return []
    
    # Extract search terms longer than 2 characters
    query_words = [w.lower() for w in re.findall(r'\w+', query) if len(w) > 2]
    if not query_words:
        return chunks[:top_k]
        
    scored_chunks = []
    for chunk in chunks:
        text_lower = chunk['text'].lower()
        match_count = sum(1 for w in query_words if w in text_lower)
        # Apply a mild score boost for key word presence
        boosted_score = chunk['score'] + (match_count * 0.04)
        scored_chunks.append((boosted_score, chunk))
        
    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in scored_chunks[:top_k]]

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "time": time.time()}

@app.post("/api/ingest")
def start_ingestion(background_tasks: BackgroundTasks):
    """
    Triggers the ingestion pipeline asynchronously in the background.
    """
    global ingestion_state
    if ingestion_state["status"] == "processing":
        return {"message": "Ingestion already in progress", "state": ingestion_state}
        
    background_tasks.add_task(run_ingestion_background)
    return {"message": "Ingestion started", "state": ingestion_state}

@app.get("/api/status")
def get_status():
    """
    Returns current status of the ingestion pipeline.
    """
    global ingestion_state
    if ingestion_state["status"] == "processing":
        ingestion_state["elapsed_time"] = time.time() - ingestion_state["start_time"]
    return ingestion_state

@app.get("/api/documents")
def list_documents():
    """
    Lists all PDF files in the data directory and checks which are ingested.
    """
    pdf_dir = get_pdf_dir()
    if not os.path.exists(pdf_dir):
        return {"documents": []}
        
    pdf_files = [f for f in os.listdir(pdf_dir) if f.lower().endswith('.pdf')]
    docs_details = []
    
    for filename in pdf_files:
        pdf_path = os.path.join(pdf_dir, filename)
        size_bytes = os.path.getsize(pdf_path)
        docs_details.append({
            "filename": filename,
            "size_mb": round(size_bytes / (1024 * 1024), 2),
            "status": "ingested" if filename in ingestion_state["processed_files"] else "pending"
        })
        
    return {"documents": docs_details}

@app.post("/api/query", response_model=QueryResponse)
def execute_query(request: QueryRequest):
    """
    Executes low-latency RAG flow: embeds query, searches index, prompts LLM,
    applies input/output safety guardrails, and records precise sub-component latencies.
    """
    query = request.query
    top_k = request.top_k
    
    latencies = {
        "guardrail_query": 0.0,
        "embedding": 0.0,
        "retrieval": 0.0,
        "rerank": 0.0,
        "generation": 0.0,
        "guardrail_response": 0.0,
        "total": 0.0
    }
    
    start_total = time.time()
    
    # 1. Query Safety Guardrail Check
    start_g_query = time.time()
    is_safe, block_reason = check_query_safety(query)
    latencies["guardrail_query"] = round((time.time() - start_g_query) * 1000, 2)
    
    if not is_safe:
        latencies["total"] = round((time.time() - start_total) * 1000, 2)
        return QueryResponse(
            answer=f"Blocked by Query Guardrails: {block_reason}",
            retrieved_chunks=[],
            latencies=latencies
        )
    
    # 2. Embedding calculation
    start_emb = time.time()
    try:
        from app.vector_store import get_embedding
        query_embedding = get_embedding(query)
        latencies["embedding"] = round((time.time() - start_emb) * 1000, 2)
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        raise HTTPException(status_code=500, detail=f"Embedding failure: {str(e)}")
        
    # 3. Vector Database Retrieval
    start_ret = time.time()
    try:
        # Retrieve candidate chunks (top_k * 3 for lexical reranker)
        candidates = query_vector_store(query, top_k=top_k * 3, query_embedding=query_embedding)
        latencies["retrieval"] = round((time.time() - start_ret) * 1000, 2)
    except Exception as e:
        logger.error(f"Error querying vector index: {e}")
        raise HTTPException(status_code=500, detail=f"Retrieval failure: {str(e)}")
        
    if not candidates:
        latencies["total"] = round((time.time() - start_total) * 1000, 2)
        return QueryResponse(
            answer="No relevant context retrieved. Please ingest the PDFs first.",
            retrieved_chunks=[],
            latencies=latencies
        )
        
    # 4. Lexical Reranker
    start_rerank = time.time()
    retrieved_chunks = lexical_rerank(query, candidates, top_k=top_k)
    latencies["rerank"] = round((time.time() - start_rerank) * 1000, 2)
    
    # 5. Synthesis Generation from LLM
    start_gen = time.time()
    try:
        raw_answer = generate_answer(query, retrieved_chunks)
        latencies["generation"] = round((time.time() - start_gen) * 1000, 2)
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        raise HTTPException(status_code=500, detail=f"Generation failure: {str(e)}")
        
    # 6. Response Safety & Citation Guardrail Check
    start_g_resp = time.time()
    _, final_answer = check_response_safety(raw_answer, query, retrieved_chunks)
    latencies["guardrail_response"] = round((time.time() - start_g_resp) * 1000, 2)
    
    latencies["total"] = round((time.time() - start_total) * 1000, 2)
    
    return QueryResponse(
        answer=final_answer,
        retrieved_chunks=retrieved_chunks,
        latencies=latencies
    )

@app.post("/api/reset")
def reset_system():
    """
    Deletes the vector database index and resets local state.
    """
    global ingestion_state
    try:
        delete_index()
        ingestion_state = {
            "status": "idle",
            "total_files": 0,
            "processed_files": [],
            "current_file": "",
            "total_chunks": 0,
            "start_time": 0.0,
            "elapsed_time": 0.0,
            "error": None
        }
        return {"status": "success", "message": "System reset and vector index cleared successfully."}
    except Exception as e:
        logger.error(f"Error resetting system: {e}")
        raise HTTPException(status_code=500, detail=str(e))
