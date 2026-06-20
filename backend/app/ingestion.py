import os
import re
import hashlib
from typing import List, Dict, Any
import pypdf
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Ingestion")

# Setup OCR variables
OCR_AVAILABLE = False
try:
    import pytesseract
    from pdf2image import convert_from_path
    OCR_AVAILABLE = True
    logger.info("OCR tools (pytesseract, pdf2image) successfully loaded.")
except ImportError:
    logger.warning("OCR packages (pytesseract, pdf2image) not installed. Native text extraction only.")

def clean_text(text: str) -> str:
    """
    Cleans extracted text: removes headers, footers, consecutive whitespaces,
    and normalizes line breaks.
    """
    if not text:
        return ""
    # Remove common header/footer patterns (e.g., "Page 1 of 100", "Chapter [0-9]+")
    text = re.sub(r'(?i)page\s+\d+(\s+of\s+\d+)?', '', text)
    text = re.sub(r'(?i)confidential', '', text)
    text = re.sub(r'(?i)[a-z_]+ corpus', '', text)
    
    # Normalize whitespaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def detect_language(text: str) -> str:
    """
    Detects the language of the text. Falls back to English if detection fails
    or if langdetect is not installed.
    """
    # 1. Stop words heuristic first (very reliable and ultra-fast for English text)
    text_lower = text.lower()
    common_english = {"the", "and", "of", "to", "in", "is", "that", "it", "he", "was", "for", "on", "with", "as", "by", "at", "an"}
    words = set(re.findall(r'\b[a-z]+\b', text_lower)[:100])
    if len(common_english.intersection(words)) >= 2:
        return "en"

    try:
        from langdetect import detect
        return detect(text)
    except Exception:
        return "unknown"

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 200) -> List[str]:
    """
    Splits text into overlapping chunks of sentences.
    Ensures that sentences are not cut in half unless a single sentence exceeds the chunk_size.
    """
    chunks = []
    if not text:
        return chunks
        
    # Split text into sentences using simple regex
    # Looks for sentence-ending punctuation followed by whitespace
    sentence_endings = re.compile(r'(?<=[.!?])\s+')
    sentences = sentence_endings.split(text)
    
    current_chunk = []
    current_len = 0
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        sentence_len = len(sentence)
        
        # If a single sentence exceeds the chunk_size, split it character-wise
        if sentence_len > chunk_size:
            # If we have accumulated text, save it first
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_len = 0
            
            # Split the long sentence character-wise
            start = 0
            while start < sentence_len:
                end = start + chunk_size
                if end < sentence_len:
                    space_idx = sentence.rfind(' ', end - 30, end)
                    if space_idx != -1:
                        end = space_idx
                chunks.append(sentence[start:end].strip())
                start = end - overlap
                if start >= end:
                    start = end
            continue
            
        # Standard sentence grouping
        if current_len + sentence_len + (1 if current_chunk else 0) <= chunk_size:
            current_chunk.append(sentence)
            current_len += sentence_len + (1 if len(current_chunk) > 1 else 0)
        else:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
            
            # Carry over sentences that fit in the overlap window
            overlap_chunk = []
            overlap_len = 0
            for s in reversed(current_chunk):
                s_len = len(s)
                if overlap_len + s_len + (1 if overlap_chunk else 0) <= overlap:
                    overlap_chunk.insert(0, s)
                    overlap_len += s_len + (1 if len(overlap_chunk) > 1 else 0)
                else:
                    break
            
            current_chunk = overlap_chunk + [sentence]
            current_len = overlap_len + sentence_len + (1 if len(current_chunk) > 1 else 0)
            
    if current_chunk:
        chunks.append(" ".join(current_chunk))
        
    return chunks

def extract_page_text(pdf_path: str, page_num: int, page_obj) -> str:
    """
    Extracts text from a page object. If native extraction fails and OCR is active,
    falls back to performing OCR on that page.
    """
    text = ""
    try:
        text = page_obj.extract_text() or ""
    except Exception as e:
        logger.error(f"Error natively extracting page {page_num} of {pdf_path}: {e}")
        
    # Trigger OCR if page text is suspiciously short (e.g., scanned image)
    if len(text.strip()) < 50 and OCR_AVAILABLE:
        try:
            logger.info(f"Page {page_num} has short text ({len(text)} chars). Attempting OCR fallback...")
            images = convert_from_path(pdf_path, first_page=page_num, last_page=page_num)
            if images:
                ocr_text = pytesseract.image_to_string(images[0])
                if ocr_text:
                    logger.info(f"OCR successfully extracted {len(ocr_text)} characters from page {page_num}.")
                    text = ocr_text
        except Exception as ocr_err:
            logger.error(f"OCR failed for page {page_num} of {pdf_path}: {ocr_err}")
            
    return text

def process_single_page(pdf_path: str, page_num: int, doc_id: str, filename: str, chunk_size: int, overlap: int) -> List[Dict[str, Any]]:
    """
    Extracts, cleans, language-detects, and chunks a single page.
    Suitable for running inside a ThreadPoolExecutor.
    """
    try:
        with open(pdf_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            if page_num > len(reader.pages):
                return []
            page_obj = reader.pages[page_num - 1]
            raw_text = extract_page_text(pdf_path, page_num, page_obj)
            cleaned_text = clean_text(raw_text)
            
            if not cleaned_text:
                return []
                
            # Verify language is English (fallback to 'en' if detect fails)
            lang = detect_language(cleaned_text)
            if lang != 'en' and lang != 'unknown':
                logger.warning(f"Skipped page {page_num} in {filename} due to non-English language: {lang}")
                return []

            page_chunks = chunk_text(cleaned_text, chunk_size, overlap)
            
            chunks = []
            for chunk_idx, text_chunk in enumerate(page_chunks):
                chunk_id = f"{doc_id}_p{page_num}_c{chunk_idx}"
                chunks.append({
                    "id": chunk_id,
                    "doc_id": doc_id,
                    "filename": filename,
                    "page_number": page_num,
                    "chunk_index": chunk_idx,
                    "text": text_chunk
                })
            return chunks
    except Exception as e:
        logger.error(f"Error processing page {page_num} of {filename}: {e}")
        return []

def ingest_pdf(pdf_path: str, chunk_size: int = 800, overlap: int = 200, max_workers: int = None) -> List[Dict[str, Any]]:
    """
    Ingests a single PDF by processing all pages in parallel.
    """
    filename = os.path.basename(pdf_path)
    doc_id = hashlib.md5(filename.encode()).hexdigest()
    
    logger.info(f"Ingesting PDF (parallel): {filename} (ID: {doc_id})")
    chunks_with_metadata = []
    
    try:
        with open(pdf_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            total_pages = len(reader.pages)
        
        logger.info(f"'{filename}' has {total_pages} pages. Launching thread pool...")
        
        workers = max_workers or min(32, os.cpu_count() * 4 or 4)
        
        # Parallelize page extraction
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [
                executor.submit(process_single_page, pdf_path, p_num, doc_id, filename, chunk_size, overlap)
                for p_num in range(1, total_pages + 1)
            ]
            
            for future in as_completed(futures):
                res = future.result()
                if res:
                    chunks_with_metadata.extend(res)
                    
        # Sort chunks to maintain standard sequence order
        chunks_with_metadata.sort(key=lambda x: (x['page_number'], x['chunk_index']))
        logger.info(f"Finished ingesting {filename}. Generated {len(chunks_with_metadata)} chunks.")
        
    except Exception as e:
        logger.error(f"Failed to ingest PDF {pdf_path}: {e}")
        
    return chunks_with_metadata

def ingest_directory(directory_path: str, chunk_size: int = 800, overlap: int = 200) -> List[Dict[str, Any]]:
    """
    Scans a directory for PDFs and processes all of them in parallel.
    """
    all_chunks = []
    if not os.path.exists(directory_path):
        logger.error(f"Directory {directory_path} does not exist.")
        return all_chunks
        
    pdf_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.pdf')]
    logger.info(f"Found {len(pdf_files)} PDF files in {directory_path}. Processing files in parallel...")
    
    # Process multiple files concurrently
    with ThreadPoolExecutor(max_workers=min(4, len(pdf_files) or 1)) as executor:
        futures = {
            executor.submit(ingest_pdf, os.path.join(directory_path, f), chunk_size, overlap): f
            for f in pdf_files
        }
        
        for future in as_completed(futures):
            filename = futures[future]
            try:
                chunks = future.result()
                all_chunks.extend(chunks)
            except Exception as e:
                logger.error(f"Failed to ingest file {filename} in directory run: {e}")
                
    # Sort all chunks by filename first, then page, then index
    all_chunks.sort(key=lambda x: (x['filename'], x['page_number'], x['chunk_index']))
    logger.info(f"Ingestion of directory completed. Total chunks generated: {len(all_chunks)}")
    return all_chunks
