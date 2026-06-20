import os
import time
import json
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from dotenv import load_dotenv
import logging

logger = logging.getLogger("VectorStore")
load_dotenv()

# Check toggle config
USE_PINECONE = os.getenv("USE_PINECONE", "false").lower() == "true"

# Keys & Names
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "monkbot")
PINECONE_NAMESPACE = os.getenv("PINECONE_NAMESPACE", "gemini-rag")

# FAISS paths dynamically resolved relative to this module (backend/app/vector_store.py -> backend/../data)
def get_data_dir() -> str:
    workspace_data = os.path.abspath(os.path.join(
        os.path.dirname(__file__), "..", "..", "data"
    ))
    if os.path.exists(workspace_data):
        return workspace_data
    return "data"

DATA_DIR = get_data_dir()
FAISS_INDEX_PATH = os.path.join(DATA_DIR, "faiss_index.bin")
FAISS_METADATA_PATH = os.path.join(DATA_DIR, "faiss_metadata.json")

# Active clients
genai_client = None
pc = None
_pinecone_index = None

# Local FAISS references
_faiss_index = None
_faiss_chunks = []
_embedding_model = None

def load_embedding_model():
    """
    Loads local SentenceTransformer model if using local vector store.
    """
    global _embedding_model
    if _embedding_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading local sentence-transformers model 'all-MiniLM-L6-v2'...")
            _embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Local sentence-transformers model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load sentence-transformers library: {e}")
            raise e
    return _embedding_model

def get_embedding(text: str) -> List[float]:
    """
    Generates vector embedding for the input text.
    Uses Pinecone/Gemini if USE_PINECONE is True, otherwise uses local SentenceTransformer.
    """
    if USE_PINECONE:
        global genai_client
        if not genai_client:
            from google import genai
            genai_client = genai.Client(api_key=GEMINI_API_KEY)
            
        for attempt in range(3):
            try:
                response = genai_client.models.embed_content(
                    model="models/gemini-embedding-2",
                    contents=text
                )
                return response.embeddings[0].values
            except Exception as e:
                logger.warning(f"Gemini Embedding attempt {attempt + 1} failed: {e}")
                if attempt == 2:
                    raise e
                time.sleep(1)
        return []
    else:
        model = load_embedding_model()
        emb = model.encode(text, show_progress_bar=False)
        return emb.tolist()

def get_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """
    Generates embeddings in a batch.
    """
    if USE_PINECONE:
        global genai_client
        if not genai_client:
            from google import genai
            genai_client = genai.Client(api_key=GEMINI_API_KEY)
            
        max_retries = 5
        backoff_factor = 2
        
        for attempt in range(max_retries):
            try:
                response = genai_client.models.embed_content(
                    model="models/gemini-embedding-2",
                    contents=texts
                )
                return [emb.values for emb in response.embeddings]
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "quota" in str(e).lower():
                    sleep_time = (backoff_factor ** attempt) + 4
                    logger.warning(f"Rate limit hit. Retrying in {sleep_time}s... (Attempt {attempt+1}/{max_retries})")
                    time.sleep(sleep_time)
                else:
                    logger.error(f"Batch embedding failed: {e}")
                    # Fallback single requests
                    try:
                        return [get_embedding(t) for t in texts]
                    except Exception as fallback_err:
                        logger.error(f"Fallback single embedding failed: {fallback_err}")
                        raise e
        raise Exception("Exceeded max retries for batch embedding.")
    else:
        model = load_embedding_model()
        embs = model.encode(texts, show_progress_bar=False)
        return embs.tolist()

def init_faiss_index() -> Tuple[Any, List[Dict[str, Any]]]:
    """
    Initializes FAISS local index. Loads from disk if exists, otherwise creates.
    """
    global _faiss_index, _faiss_chunks
    if _faiss_index is not None:
        return _faiss_index, _faiss_chunks

    os.makedirs("data", exist_ok=True)
    if os.path.exists(FAISS_INDEX_PATH) and os.path.exists(FAISS_METADATA_PATH):
        try:
            import faiss
            logger.info("Loading existing FAISS index and metadata from disk...")
            _faiss_index = faiss.read_index(FAISS_INDEX_PATH)
            with open(FAISS_METADATA_PATH, "r", encoding="utf-8") as f:
                _faiss_chunks = json.load(f)
            logger.info(f"Loaded FAISS index with {len(_faiss_chunks)} vectors.")
            return _faiss_index, _faiss_chunks
        except Exception as e:
            logger.error(f"Failed to load FAISS index from disk, creating new: {e}")

    try:
        import faiss
        logger.info("Initializing new local FAISS IndexFlatIP (dimension=384 for all-MiniLM-L6-v2)...")
        _faiss_index = faiss.IndexFlatIP(384)
        _faiss_chunks = []
    except Exception as e:
        logger.error(f"Failed to load FAISS library: {e}")
        raise e

    return _faiss_index, _faiss_chunks

def init_pinecone_index(force_check: bool = False) -> Any:
    """
    Initializes connection/reference to Pinecone.
    """
    global _pinecone_index, pc
    if _pinecone_index is not None:
        return _pinecone_index
        
    if not pc:
        from pinecone.grpc import PineconeGRPC as Pinecone
        pc = Pinecone(api_key=PINECONE_API_KEY)
        
    if force_check:
        from pinecone import ServerlessSpec
        existing_indexes = [idx.name for idx in pc.list_indexes()]
        if PINECONE_INDEX_NAME not in existing_indexes:
            logger.info(f"Creating Pinecone Index: {PINECONE_INDEX_NAME} (3072 dimensions)...")
            pc.create_index(
                name=PINECONE_INDEX_NAME,
                dimension=3072,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1")
            )
            while not pc.describe_index(PINECONE_INDEX_NAME).status.ready:
                time.sleep(2)
        else:
            logger.info(f"Pinecone Index '{PINECONE_INDEX_NAME}' already exists.")
            
    _pinecone_index = pc.Index(PINECONE_INDEX_NAME)
    return _pinecone_index

def upsert_chunks_to_vector_store(chunks: List[Dict[str, Any]], batch_size: int = 100) -> bool:
    """
    Upserts document chunks to vector database (Pinecone or local FAISS).
    """
    if not chunks:
        return True
        
    try:
        if USE_PINECONE:
            index = init_pinecone_index()
            total_chunks = len(chunks)
            logger.info(f"Upserting {total_chunks} chunks to Pinecone index '{PINECONE_INDEX_NAME}'...")
            
            for i in range(0, total_chunks, batch_size):
                batch = chunks[i:i + batch_size]
                batch_texts = [chunk['text'] for chunk in batch]
                
                embeddings = get_embeddings_batch(batch_texts)
                
                upsert_data = []
                for chunk, embedding in zip(batch, embeddings):
                    if not embedding:
                        continue
                    upsert_data.append({
                        "id": chunk['id'],
                        "values": embedding,
                        "metadata": {
                            "filename": chunk['filename'],
                            "page_number": int(chunk['page_number']),
                            "chunk_index": int(chunk['chunk_index']),
                            "text": chunk['text']
                        }
                    })
                    
                index.upsert(vectors=upsert_data, namespace=PINECONE_NAMESPACE)
                logger.info(f"Upserted {len(upsert_data)} chunks to Pinecone.")
                
                if i + batch_size < total_chunks:
                    time.sleep(4.5)  # Space out Gemini calls
            return True
            
        else:
            import faiss
            index, store_chunks = init_faiss_index()
            total_chunks = len(chunks)
            logger.info(f"Upserting {total_chunks} chunks to local FAISS index...")
            
            # Embed all chunks
            texts = [chunk['text'] for chunk in chunks]
            embeddings = get_embeddings_batch(texts)
            
            # Convert embeddings to numpy float32 matrix and L2 normalize for cosine similarity via dot product
            emb_matrix = np.array(embeddings).astype('float32')
            faiss.normalize_L2(emb_matrix)
            
            # Add to index
            index.add(emb_matrix)
            
            # Append metadata records
            for chunk in chunks:
                store_chunks.append({
                    "id": chunk['id'],
                    "filename": chunk['filename'],
                    "page_number": int(chunk['page_number']),
                    "chunk_index": int(chunk['chunk_index']),
                    "text": chunk['text']
                })
                
            # Write updated index and metadata back to disk
            logger.info("Saving FAISS index and metadata to disk...")
            faiss.write_index(index, FAISS_INDEX_PATH)
            with open(FAISS_METADATA_PATH, "w", encoding="utf-8") as f:
                json.dump(store_chunks, f, ensure_ascii=False, indent=2)
                
            logger.info(f"FAISS vector store updated successfully. Dimension: {index.d}, total vectors: {index.ntotal}")
            return True
            
    except Exception as e:
        logger.error(f"Error during upsert to vector store: {e}")
        return False

def query_vector_store(query_text: str, top_k: int = 5, query_embedding: Optional[List[float]] = None) -> List[Dict[str, Any]]:
    """
    Queries vector store for nearest neighbors.
    """
    try:
        # Generate query embedding if not provided
        if not query_embedding:
            query_embedding = get_embedding(query_text)
            
        if not query_embedding:
            return []
            
        if USE_PINECONE:
            index = init_pinecone_index()
            response = index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                namespace=PINECONE_NAMESPACE
            )
            results = []
            for match in response.matches:
                metadata = match.metadata or {}
                results.append({
                    "id": match.id,
                    "score": float(match.score),
                    "filename": metadata.get("filename", "Unknown"),
                    "page_number": int(metadata.get("page_number", 0)),
                    "text": metadata.get("text", "")
                })
            return results
            
        else:
            import faiss
            index, store_chunks = init_faiss_index()
            if index.ntotal == 0:
                logger.warning("Query execution attempted on empty FAISS index.")
                return []
                
            # Query embedding L2 normalization
            q_vec = np.array([query_embedding]).astype('float32')
            faiss.normalize_L2(q_vec)
            
            # Execute search
            scores, indices = index.search(q_vec, min(top_k, index.ntotal))
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1 or idx >= len(store_chunks):
                    continue
                metadata = store_chunks[idx]
                results.append({
                    "id": metadata["id"],
                    "score": float(score),
                    "filename": metadata["filename"],
                    "page_number": metadata["page_number"],
                    "text": metadata["text"]
                })
            return results
            
    except Exception as e:
        logger.error(f"Error querying vector store: {e}")
        return []

def delete_index() -> bool:
    """
    Deletes the local FAISS index or clears Pinecone namespace.
    """
    global _faiss_index, _faiss_chunks
    try:
        if USE_PINECONE:
            index = init_pinecone_index()
            logger.info(f"Clearing Pinecone namespace: {PINECONE_NAMESPACE}...")
            index.delete(delete_all=True, namespace=PINECONE_NAMESPACE)
            return True
        else:
            logger.info("Clearing local FAISS index and deleting storage files...")
            _faiss_index = None
            _faiss_chunks = []
            if os.path.exists(FAISS_INDEX_PATH):
                os.remove(FAISS_INDEX_PATH)
            if os.path.exists(FAISS_METADATA_PATH):
                os.remove(FAISS_METADATA_PATH)
            return True
    except Exception as e:
        logger.error(f"Error clearing index in vector store: {e}")
        return False
