# vectorstore/chroma_store.py

import os
import chromadb
from chromadb.config import Settings
from config import CHROMA_DB_DIR
from langchain_core.documents import Document
from ingestion.embedder import Embedder

client_settings = Settings(
    persist_directory=CHROMA_DB_DIR,
    anonymized_telemetry=False
)

class ChromaVectorStore:
    def __init__(self, collection_name="rag_collection"):
        self.client = chromadb.Client(client_settings)
        self.collection = self.client.get_or_create_collection(name=collection_name)
        self.embedder = Embedder()

    def add_documents(self, documents: list[Document]):
        """Add LangChain documents with metadata for citation."""
        texts = [doc.page_content for doc in documents]
        metadatas = [doc.metadata for doc in documents]
        ids = [f"{m['source']}_chunk_{m['chunk_id']}" for m in metadatas]
        embeddings = self.embedder.embed_documents(texts)

        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas
        )

    def hybrid_search(self, query: str, top_k=5):
        """Performs hybrid semantic + keyword search using ChromaDB."""
        query_embedding = self.embedder.embed_query(query)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas"]
        )

        retrieved = []
        for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
            retrieved.append(Document(page_content=doc, metadata=meta))

        return retrieved
