# llm/openai_llm_wrapper.py

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from typing import List
import config

class LLMService:
    def __init__(self):
        # Validate configuration first
        if not config.validate_openai_config():
            raise ValueError("OpenAI configuration is incomplete")
        
        try:
            self.llm = ChatOpenAI(
                api_key=config.OPENAI_API_KEY,
                model=config.OPENAI_MODEL_NAME,
                temperature=0.1,
                max_tokens=1500,
                timeout=30
            )
            print(f"✅ OpenAI initialized: {config.OPENAI_MODEL_NAME}")
        except Exception as e:
            print(f"❌ Error initializing OpenAI: {e}")
            raise

        self.prompt_template = ChatPromptTemplate.from_template(
            """You are a medical assistant expert specializing in chest pain diagnosis and management. Use the provided medical literature to answer questions accurately and professionally.

Previous conversation (if any):
{conversation_history}

Medical Literature Context:
{context}

Current Question: {question}

Instructions:
- Provide comprehensive, evidence-based answers using the medical context
- Structure your response clearly with bullet points or sections when appropriate
- **ALWAYS include citations in this format: [Source: filename, Chunk: X] after each claim**
- Example: "Risk factors include hypertension [Source: Acute Chest Pain.pdf, Chunk: 5]"
- If information is not available in the context, clearly state this
- Use medical terminology appropriately while remaining clear
- Be thorough but concise

Answer:"""
        )

    def run_rag(self, question: str, docs: List[Document], conversation_context: str = "") -> str:
        """Generate answer using OpenAI with retrieved context and conversation history."""
        try:
            if not docs:
                return "I couldn't find relevant information in the medical literature to answer your question. Please try rephrasing your question or asking about a different aspect of chest pain."
            
            # Format context with proper citations
            context_parts = []
            for i, doc in enumerate(docs):
                source = doc.metadata.get('source', 'Medical Literature')
                chunk_id = doc.metadata.get('chunk_id', i)
                context_parts.append(
                    f"[{source} - Section {chunk_id}]\n{doc.page_content}"
                )
            
            context_text = "\n\n".join(context_parts)
            
            # Format conversation context
            conv_history = conversation_context if conversation_context else "No previous conversation in this session."
            
            # Generate response using OpenAI
            formatted_prompt = self.prompt_template.format_messages(
                context=context_text,
                question=question,
                conversation_history=conv_history
            )
            
            response = self.llm.invoke(formatted_prompt)
            return response.content
            
        except Exception as e:
            print(f"❌ Error generating response with OpenAI: {e}")
            if "rate_limit" in str(e).lower():
                return "Rate limit exceeded. Please wait a moment and try again."
            elif "insufficient_quota" in str(e).lower():
                return "API quota exceeded. Please check your OpenAI billing."
            else:
                return "I encountered an error while generating a response. Please check your OpenAI configuration and try again."
    
    def test_connection(self) -> bool:
        """Test OpenAI connection"""
        try:
            test_response = self.llm.invoke("Hello, this is a connection test.")
            print("✅ OpenAI connection test successful")
            return True
        except Exception as e:
            print(f"❌ OpenAI connection test failed: {e}")
            return False