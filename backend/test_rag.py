import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
load_dotenv()

from app.vector_store import query_vector_store
from app.llm import generate_answer

query = "What is deep learning and how does it work?"
print(f"Query: {query}\n")

chunks = query_vector_store(query, top_k=4)
if not chunks:
    print("ERROR: No chunks returned from vector store!")
else:
    print(f"Retrieved {len(chunks)} chunks:")
    for i, c in enumerate(chunks):
        print(f"  [{i+1}] {c['filename']} p.{c['page_number']} (score={c['score']:.4f}): {c['text'][:80]}...")
    print()
    print("Generating answer from Groq LLM...")
    answer = generate_answer(query, chunks)
    print("\n=== ANSWER ===")
    print(answer[:800])
