# api_main.py - FastAPI application

import os
import warnings
from contextlib import asynccontextmanager
from typing import List, Dict, Optional
from datetime import datetime

# Suppress ChromaDB telemetry warnings
os.environ["ANONYMIZED_TELEMETRY"] = "False"
warnings.filterwarnings("ignore", message=".*telemetry.*")
warnings.filterwarnings("ignore", message=".*capture.*")

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

try:
    from ingestion.loader import load_and_split_pdf
    from vectorstore.chroma_store import ChromaVectorStore
    from chat.langgraph_flow import run_rag_pipeline
    from chat.memory import ChatHistory
    import config
except ImportError as e:
    print(f"Import error: {e}")
    print("Please ensure all dependencies are installed")
    exit(1)

PDF_FILE = "Acute Chest Pain.pdf"

# Global variables for shared resources
chroma_store = None
is_initialized = False

# Pydantic models for API requests/responses
class ChatRequest(BaseModel):
    question: str = Field(..., description="User's question about chest pain", min_length=1, max_length=1000)
    session_id: str = Field(default="default_session", description="Session ID for conversation continuity")

class ChatResponse(BaseModel):
    answer: str = Field(..., description="AI assistant's response")
    session_id: str = Field(..., description="Session ID used")
    timestamp: str = Field(..., description="Response timestamp")
    sources_used: int = Field(..., description="Number of document sources used")

class HealthResponse(BaseModel):
    status: str
    message: str
    openai_configured: bool
    vector_store_ready: bool
    pdf_ingested: bool

class HistoryResponse(BaseModel):
    messages: List[Dict]
    total_messages: int
    session_id: str

class StatusResponse(BaseModel):
    status: str
    uptime: str
    total_sessions: int
    vector_store_chunks: int

# NEW: Additional models for conversation history
class ConversationThread(BaseModel):
    session_id: str
    title: str
    date: str
    first_message_time: str
    message_count: int

class ConversationGroup(BaseModel):
    group_name: str
    conversations: List[ConversationThread]

class AllConversationsResponse(BaseModel):
    conversation_groups: List[ConversationGroup]
    total_conversations: int

class ConversationDetailRequest(BaseModel):
    session_id: str
    conversation_title: str

class ConversationDetailResponse(BaseModel):
    session_id: str
    conversation_title: str
    messages: List[Dict]
    total_messages: int

# Initialize resources
async def initialize_app():
    """Initialize the RAG application resources"""
    global chroma_store, is_initialized
    
    try:
        print("🚀 Initializing RAG application...")
        
        # Validate OpenAI configuration
        if not config.validate_openai_config():
            raise ValueError("OpenAI configuration is incomplete")
        
        # Initialize vector store
        chroma_store = ChromaVectorStore()
        
        # Check if PDF needs to be ingested
        if not os.path.exists("chroma_db") or len(os.listdir("chroma_db")) == 0:
            if not os.path.exists(PDF_FILE):
                raise FileNotFoundError(f"PDF file '{PDF_FILE}' not found")
            
            print(f"📄 Ingesting PDF: {PDF_FILE}")
            docs = load_and_split_pdf(PDF_FILE)
            chroma_store.add_documents(docs)
            print(f"✅ Ingested {len(docs)} chunks into vector store")
        else:
            print("✅ Using existing vector store")
        
        is_initialized = True
        print("✅ RAG application initialized successfully")
        
    except Exception as e:
        print(f"❌ Failed to initialize application: {e}")
        raise

# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await initialize_app()
    yield
    # Shutdown
    print("🛑 Shutting down RAG application")

# Create FastAPI app
app = FastAPI(
    title="Medical Chest Pain RAG Assistant API",
    description="A RAG-powered API for answering questions about chest pain diagnosis and management",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes

@app.get("/", response_model=Dict)
async def root():
    """Welcome endpoint"""
    return {
        "message": "Medical Chest Pain RAG Assistant API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    try:
        # Check OpenAI configuration
        openai_ok = config.validate_openai_config()
        
        # Check vector store
        vector_store_ok = is_initialized and chroma_store is not None
        
        # Check PDF ingestion
        pdf_ok = os.path.exists("chroma_db") and len(os.listdir("chroma_db")) > 0
        
        if openai_ok and vector_store_ok and pdf_ok:
            status = "healthy"
            message = "All systems operational"
        else:
            status = "degraded"
            message = "Some components not ready"
        
        return HealthResponse(
            status=status,
            message=message,
            openai_configured=openai_ok,
            vector_store_ready=vector_store_ok,
            pdf_ingested=pdf_ok
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint for asking questions about chest pain"""
    try:
        if not is_initialized:
            raise HTTPException(status_code=503, detail="Application not initialized")
        
        # Run the RAG pipeline
        answer = run_rag_pipeline(
            session_id=request.session_id,
            user_question=request.question
        )
        
        # Count sources (rough estimate based on typical retrieval)
        sources_used = 3  # This could be made more accurate by modifying the pipeline
        
        return ChatResponse(
            answer=answer,
            session_id=request.session_id,
            timestamp=datetime.now().isoformat(),
            sources_used=sources_used
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")

# UPDATED: Enhanced history endpoint (backward compatibility)
@app.get("/history/{session_id}", response_model=HistoryResponse)
async def get_chat_history(session_id: str, limit: int = 10):
    """Get chat history for a specific session (backward compatibility)"""
    try:
        history = ChatHistory(session_id)
        messages = history.get_messages(limit=limit)
        
        return HistoryResponse(
            messages=messages,
            total_messages=len(messages),
            session_id=session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")

@app.delete("/history/{session_id}")
async def clear_chat_history(session_id: str):
    """Clear chat history for a specific session"""
    try:
        history = ChatHistory(session_id)
        history.clear_history()
        
        return {"message": f"Chat history cleared for session: {session_id}"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear history: {str(e)}")

# NEW: Enhanced conversation history endpoints
@app.get("/conversations", response_model=AllConversationsResponse)
async def get_all_conversations():
    """Get all conversations grouped by date"""
    try:
        # Create a temporary ChatHistory instance to access class methods
        temp_history = ChatHistory("temp")
        grouped_conversations = temp_history.get_all_conversations()
        
        conversation_groups = []
        total_count = 0
        
        for group_name, conversations in grouped_conversations.items():
            conversation_threads = []
            for conv in conversations:
                conversation_threads.append(ConversationThread(
                    session_id=conv["session_id"],
                    title=conv["title"],
                    date=conv["date"],
                    first_message_time=conv["first_message_time"],
                    message_count=conv["message_count"]
                ))
            
            conversation_groups.append(ConversationGroup(
                group_name=group_name,
                conversations=conversation_threads
            ))
            total_count += len(conversations)
        
        return AllConversationsResponse(
            conversation_groups=conversation_groups,
            total_conversations=total_count
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve conversations: {str(e)}")

@app.post("/conversations/detail", response_model=ConversationDetailResponse)
async def get_conversation_detail(request: ConversationDetailRequest):
    """Get detailed conversation thread for a specific session and title"""
    try:
        # Create a temporary ChatHistory instance to access the method
        temp_history = ChatHistory("temp")
        messages = temp_history.get_conversation_thread(
            request.session_id, 
            request.conversation_title
        )
        
        return ConversationDetailResponse(
            session_id=request.session_id,
            conversation_title=request.conversation_title,
            messages=messages,
            total_messages=len(messages)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve conversation detail: {str(e)}")

@app.delete("/conversations/all")
async def clear_all_conversations():
    """Clear all conversation history (admin function)"""
    try:
        temp_history = ChatHistory("admin")
        temp_history.clear_all_history()
        
        return {"message": "All conversation history cleared successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear all conversations: {str(e)}")

@app.get("/status", response_model=StatusResponse)
async def get_status():
    """Get detailed application status"""
    try:
        # Count vector store chunks (rough estimate)
        chunk_count = 0
        if os.path.exists("chroma_db"):
            chunk_count = len([f for f in os.listdir("chroma_db") if os.path.isfile(os.path.join("chroma_db", f))])
        
        # This is a simplified session count - in production you might track this properly
        session_count = 1
        
        return StatusResponse(
            status="running" if is_initialized else "initializing",
            uptime="N/A",  # You could track actual uptime
            total_sessions=session_count,
            vector_store_chunks=chunk_count
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")

@app.post("/reingest")
async def reingest_pdf(background_tasks: BackgroundTasks):
    """Re-ingest the PDF document (useful for updates)"""
    try:
        if not os.path.exists(PDF_FILE):
            raise HTTPException(status_code=404, detail=f"PDF file '{PDF_FILE}' not found")
        
        def reingest_task():
            global chroma_store
            print(f"🔄 Re-ingesting PDF: {PDF_FILE}")
            
            # Clear existing data
            if os.path.exists("chroma_db"):
                import shutil
                shutil.rmtree("chroma_db")
            
            # Re-initialize and ingest
            chroma_store = ChromaVectorStore()
            docs = load_and_split_pdf(PDF_FILE)
            chroma_store.add_documents(docs)
            print(f"✅ Re-ingested {len(docs)} chunks")
        
        background_tasks.add_task(reingest_task)
        
        return {"message": "PDF re-ingestion started in background"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Re-ingestion failed: {str(e)}")

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return {"error": "Endpoint not found", "message": "Please check the API documentation at /docs"}

@app.exception_handler(500)
async def server_error_handler(request, exc):
    return {"error": "Internal server error", "message": "Please try again later or contact support"}

if __name__ == "__main__":
    print("🚀 Starting Medical Chest Pain RAG API...")
    uvicorn.run(
        "api_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )