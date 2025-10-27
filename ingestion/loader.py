# ingestion/loader.py

import os
import fitz  # PyMuPDF
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

def load_pdf_text(pdf_path: str) -> str:
    """Extracts text from a PDF file using PyMuPDF."""
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text

def load_and_split_pdf(pdf_path: str, chunk_size=500, chunk_overlap=100) -> list[Document]:
    """Loads a PDF, splits it into chunks using LangChain splitter."""
    raw_text = load_pdf_text(pdf_path)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", "!", "?", " ", ""],
    )

    documents = text_splitter.create_documents([raw_text])

    # Add metadata for citation support
    for i, doc in enumerate(documents):
        doc.metadata = {
            "source": os.path.basename(pdf_path),
            "chunk_id": i
        }

    return documents
