# chat/langgraph_flow.py

from typing import TypedDict, List
from langgraph.graph import END, StateGraph
from langchain_core.documents import Document

from vectorstore.chroma_store import ChromaVectorStore
from llm.llm_wrapper import LLMService
from chat.memory import ChatHistory

# Define state schema
class RAGState(TypedDict):
    session_id: str
    question: str
    docs: List[Document]
    answer: str
    conversation_context: str

# Shared components
chroma = ChromaVectorStore()
llm = LLMService()

def get_conversation_context_node(state: RAGState) -> RAGState:
    """Get conversation context from memory"""
    session_id = state["session_id"]
    history = ChatHistory(session_id)
    context = history.get_conversation_context(max_messages=6)
    state["conversation_context"] = context
    return state

def hybrid_search_node(state: RAGState) -> RAGState:
    """Search for relevant documents"""
    query = state["question"]
    docs = chroma.hybrid_search(query)
    state["docs"] = docs
    return state

def generate_response_node(state: RAGState) -> RAGState:
    """Generate response using LLM with conversation context"""
    docs = state["docs"]
    question = state["question"]
    conversation_context = state.get("conversation_context", "")
    answer = llm.run_rag(question, docs, conversation_context)
    state["answer"] = answer
    return state

def store_memory_node(state: RAGState) -> RAGState:
    """Store conversation in memory"""
    session_id = state["session_id"]
    history = ChatHistory(session_id)
    history.add_user_message(state["question"])
    history.add_ai_message(state["answer"])
    return state

# Building the LangGraph state machine
def build_rag_graph():
    """Build and compile the RAG workflow graph"""
    workflow = StateGraph(RAGState)

    # Add nodes
    workflow.add_node("get_context", get_conversation_context_node)
    workflow.add_node("hybrid_search", hybrid_search_node)
    workflow.add_node("generate_answer", generate_response_node)
    workflow.add_node("store_history", store_memory_node)

    # Set entry point
    workflow.set_entry_point("get_context")
    
    # Add edges
    workflow.add_edge("get_context", "hybrid_search")
    workflow.add_edge("hybrid_search", "generate_answer")
    workflow.add_edge("generate_answer", "store_history")
    workflow.add_edge("store_history", END)

    # Compile the graph
    app = workflow.compile()
    return app

# Entry function to call the flow
def run_rag_pipeline(session_id: str, user_question: str) -> str:
    """Run the complete RAG pipeline"""
    try:
        rag_graph = build_rag_graph()
        final_state = rag_graph.invoke({
            "session_id": session_id,
            "question": user_question,
            "docs": [],
            "answer": "",
            "conversation_context": ""
        })
        return final_state["answer"]
    except Exception as e:
        print(f"Error in RAG pipeline: {e}")
        return "I'm sorry, I encountered an error while processing your question. Please try again."