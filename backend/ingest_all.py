import os
import sys
import time
from dotenv import load_dotenv

# Add app directory to sys.path so we can import app modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.ingestion import ingest_pdf
from app.vector_store import upsert_chunks_to_vector_store, delete_index

load_dotenv()

def main():
    print("=" * 60)
    print("INGESTING ALL PDFS IN DATA DIRECTORY")
    print("=" * 60)
    
    # Resolve the data directory dynamically relative to this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    pdf_dir = os.path.abspath(os.path.join(script_dir, "..", "data"))
    if not os.path.exists(pdf_dir):
        print(f"Error: {pdf_dir} directory not found.")
        return
        
    pdf_files = [f for f in os.listdir(pdf_dir) if f.lower().endswith('.pdf')]
    print(f"Found {len(pdf_files)} PDFs to process: {pdf_files}")
    
    # 1. Clear index first for clean build of all PDFs
    print("\n[1/3] Clearing existing FAISS index...")
    delete_index() 
    
    # 2. Ingest files one by one and upsert them
    total_chunks = 0
    start_all = time.time()
    
    for filename in pdf_files:
        pdf_path = os.path.join(pdf_dir, filename)
        print(f"\n[2/3] Ingesting '{filename}'...")
        start_time = time.time()
        chunks = ingest_pdf(pdf_path, chunk_size=800, overlap=200)
        duration = time.time() - start_time
        print(f"-> Extracted {len(chunks)} chunks in {duration:.2f} seconds.")
        
        if chunks:
            print(f"Upserting {len(chunks)} chunks to FAISS index...")
            start_upsert = time.time()
            success = upsert_chunks_to_vector_store(chunks)
            upsert_duration = time.time() - start_upsert
            if success:
                total_chunks += len(chunks)
                print(f"-> Successfully upserted chunks in {upsert_duration:.2f} seconds.")
            else:
                print(f"-> Failed to upsert chunks for {filename}.")
                
    total_duration = time.time() - start_all
    print("\n" + "=" * 60)
    print(f"SUCCESS: All files ingested in {total_duration:.2f} seconds!")
    print(f"Total chunks in index: {total_chunks}")
    print("=" * 60)

if __name__ == "__main__":
    main()
