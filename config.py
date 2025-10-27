# config.py

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ChromaDB Configuration
CHROMA_DB_DIR = "chroma_db"
PERSIST_DIRECTORY = "chroma_db_storage"

# Embedding model from sentence-transformers
EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini")  # Default to most cost-effective

# Legacy Ollama Configuration (keeping for fallback)
LLM_MODEL_NAME = "mistral"
OLLAMA_BASE_URL = "http://localhost:11434"

# SQLite DB path
SQLITE_DB_PATH = "chat_history.db"

# LangGraph config
GRAPH_NAME = "rag_graph"

# Validate OpenAI configuration
def validate_openai_config():
    """Check if OpenAI configuration is complete"""
    if not OPENAI_API_KEY:
        print("❌ Missing OPENAI_API_KEY in .env file")
        print("Please add your OpenAI API key to the .env file")
        return False
    
    if not OPENAI_API_KEY.startswith('sk-'):
        print("❌ Invalid OpenAI API key format")
        print("OpenAI API keys should start with 'sk-'")
        return False
    
    print(f"✅ OpenAI configuration validated - Model: {OPENAI_MODEL_NAME}")
    return True