import os
from typing import List, Dict, Any
from groq import Groq
from dotenv import load_dotenv
import logging

logger = logging.getLogger("LLM")

# Load environment variables
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    logger.error("GROQ_API_KEY not found in environment.")

try:
    groq_client = Groq(api_key=GROQ_API_KEY)
except Exception as e:
    logger.error(f"Failed to initialize Groq client: {e}")
    groq_client = None

SYSTEM_PROMPT = """You are a highly intelligent, precise, and professional RAG Chatbot assistant named Nora. 
Your objective is to answer user queries using ONLY the retrieved document contexts provided below.

Rules:
1. Base your answer solely on the retrieved snippets. If the context does not contain the answer or is insufficient, state clearly: "I cannot find the answer in the provided documents." Do NOT make up information or use external knowledge.
2. For EVERY claim or piece of information you provide, you MUST cite the source document. Format citations as [Source: filename, Page X] in the text (e.g., "...as discovered in 1912 [Source: quantum_physics.pdf, Page 45]").
3. Do not combine citations in a way that obscures which statement came from which document.
4. Keep your formatting clean, professional, and use markdown lists or bold headers when helpful.
5. If the user asks a greeting (e.g., 'hello', 'hi'), you can reply politely as Nora and ask how you can help them with the uploaded documents, without needing citations.
"""

def generate_answer(query: str, retrieved_chunks: List[Dict[str, Any]]) -> str:
    """
    Formulates a context-rich prompt and calls the Groq API to synthesize a response
    conditioned strictly on the retrieved chunks, including inline provenance citations.
    """
    if not groq_client:
        raise ValueError("Groq client is not initialized.")
        
    if not retrieved_chunks:
        return "No relevant documents found. Please ingest documents first or ask a different question."
        
    # Format the retrieved chunks as context for the prompt
    context_str = ""
    for idx, chunk in enumerate(retrieved_chunks):
        context_str += f"--- CONTEXT SNIPPET {idx + 1} ---\n"
        context_str += f"Document: {chunk['filename']}\n"
        context_str += f"Page: {chunk['page_number']}\n"
        context_str += f"Score: {chunk['score']:.4f}\n"
        context_str += f"Content: {chunk['text']}\n\n"
        
    user_prompt = f"RETRIVED CONTEXTS:\n{context_str}\nUSER QUERY: {query}\n\nGenerated Response:"
    
    try:
        logger.info("Calling Groq completion API...")
        completion = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",  # Ultra-low latency model
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # Keep responses highly deterministic and focused on context
            max_tokens=1024
        )
        answer = completion.choices[0].message.content
        logger.info("LLM generation successful.")
        return answer
    except Exception as e:
        logger.error(f"Error calling Groq API: {e}")
        return f"An error occurred while generating the response: {str(e)}"
