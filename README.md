# Nora — Private RAG Chatbot

A full-stack Retrieval-Augmented Generation (RAG) chatbot named **Nora** that answers questions strictly from your uploaded PDF documents with traceable page citations.

## Features

- 🤖 **Nora AI** — answers only from uploaded PDFs, with inline citations
- 📄 **PDF Ingestion** — parallel processing of multiple PDFs using thread pools
- 🔍 **Local FAISS Vector Store** — no cloud dependency for vector search
- 🧠 **SentenceTransformer Embeddings** — `all-MiniLM-L6-v2` for fast local embeddings
- ⚡ **Groq LLM** — ultra-low latency answer generation via `llama-3.1-8b-instant`
- 🛡️ **Safety Guardrails** — query and response safety checks
- 🔁 **Lexical Reranking** — keyword boosted reranking of retrieved chunks

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React + Vite |
| Backend | FastAPI (Python) |
| Vector DB | FAISS (local) |
| Embeddings | SentenceTransformers |
| LLM | Groq (Llama 3.1 8B) |

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/techwattmonk/monkbot-frontend.git
cd monkbot-frontend
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

Create a `.env` file in `backend/`:
```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
PINECONE_API_KEY=your_pinecone_api_key   # optional
PINECONE_INDEX_NAME=monkbot
PINECONE_NAMESPACE=gemini-rag
```

### 3. Add your PDFs
Place your PDF files in the `data/` directory at the project root.

### 4. Ingest PDFs
```bash
cd backend
python ingest_all.py
```

### 5. Start the backend
```bash
python main.py
```

### 6. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** and chat with Nora!

## Project Structure

```
hackthon/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI routes
│   │   ├── ingestion.py     # PDF ingestion pipeline
│   │   ├── vector_store.py  # FAISS/Pinecone vector store
│   │   ├── llm.py           # Groq LLM generation
│   │   └── guardrails.py    # Safety filters
│   ├── ingest_all.py        # Bulk ingest all PDFs in data/
│   ├── requirements.txt
│   └── main.py              # Server entrypoint
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── components/
│       │   └── ChatInterface.jsx
│       └── index.css
└── data/                    # Place your PDFs here
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/query` | POST | RAG query |
| `/api/ingest` | POST | Trigger ingestion |
| `/api/status` | GET | Ingestion status |
| `/api/documents` | GET | List documents |
| `/api/reset` | POST | Reset vector index |
