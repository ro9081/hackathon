import os
import sys
import time
from dotenv import load_dotenv

# Add app directory to sys.path so we can import app modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.vector_store import query_vector_store
from app.llm import generate_answer

load_dotenv()

def test_rag_flow(query: str):
    print("=" * 60)
    print(f"RAG QUERY TEST: '{query}'")
    print("=" * 60)
    
    # 1. Retrieval Phase
    print("\n[Phase 1] Retrieving relevant context from Pinecone...")
    start_retrieval = time.time()
    try:
        from app.vector_store import get_embedding
        start_emb = time.time()
        _ = get_embedding(query)
        emb_latency = (time.time() - start_emb) * 1000
        
        start_search = time.time()
        results = query_vector_store(query, top_k=3)
        search_latency = (time.time() - start_search) * 1000
        
        retrieval_latency = (time.time() - start_retrieval) * 1000
        print(f"-> Found {len(results)} matching chunks.")
        print(f"-> Embedding Latency: {emb_latency:.2f} ms")
        print(f"-> Search Latency: {search_latency:.2f} ms")
        print(f"-> Combined Retrieval Latency: {retrieval_latency:.2f} ms")
    except Exception as e:
        print(f"ERROR during retrieval: {e}")
        return

    # Print context snippets
    for idx, match in enumerate(results):
        print(f"\n  Match {idx+1}: {match['filename']} (Page {match['page_number']}) | Similarity Score: {match['score']:.4f}")
        snippet_preview = match['text'][:150].replace('\n', ' ') + "..."
        print(f"  Snippet: {snippet_preview}")

    if not results:
        print("\nNo context retrieved. Make sure the database has been ingested.")
        return

    # 2. Generation Phase
    print("\n[Phase 2] Generating response from Groq (llama-3.1-8b-instant)...")
    start_gen = time.time()
    try:
        answer = generate_answer(query, results)
        gen_latency = (time.time() - start_gen) * 1000
        print(f"-> Generation Latency: {gen_latency:.2f} ms")
    except Exception as e:
        print(f"ERROR during generation: {e}")
        return

    print("\n" + "-" * 50)
    print("GENERATED RESPONSE:")
    print("-" * 50)
    print(answer)
    print("-" * 50)
    
    total_latency = retrieval_latency + gen_latency
    print(f"\nTotal End-to-End Latency: {total_latency:.2f} ms ({total_latency/1000:.2f} seconds)")
    print("=" * 60)

if __name__ == "__main__":
    test_query = "What is quantum superposition and how is it explained by Schrodinger?"
    if len(sys.argv) > 1:
        test_query = " ".join(sys.argv[1:])
        
    test_rag_flow(test_query)
