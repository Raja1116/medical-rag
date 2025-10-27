# test_api.py - Examples of how to use the API

import requests
import json

# Base URL for your API
BASE_URL = "http://localhost:8000"

def test_health():
    """Test the health endpoint"""
    print("🔍 Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_chat(question, session_id="test_session"):
    """Test the chat endpoint"""
    print(f"💬 Testing chat with question: '{question}'")
    
    payload = {
        "question": question,
        "session_id": session_id
    }
    
    response = requests.post(f"{BASE_URL}/chat", json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Answer: {result['answer'][:200]}...")
        print(f"Session: {result['session_id']}")
        print(f"Sources used: {result['sources_used']}")
    else:
        print(f"Error: {response.text}")
    print()

def test_history(session_id="test_session"):
    """Test the chat history endpoint"""
    print(f"📜 Testing history for session: {session_id}")
    response = requests.get(f"{BASE_URL}/history/{session_id}")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Total messages: {result['total_messages']}")
        for msg in result['messages'][-3:]:  # Show last 3 messages
            print(f"  {msg['type']}: {msg['content'][:100]}...")
    else:
        print(f"Error: {response.text}")
    print()

def test_status():
    """Test the status endpoint"""
    print("📊 Testing status endpoint...")
    response = requests.get(f"{BASE_URL}/status")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

if __name__ == "__main__":
    print("🧪 Testing Medical Chest Pain RAG API\n")
    
    # Test all endpoints
    test_health()
    test_status()
    
    # Test chat functionality
    test_chat("What are the risk factors for cardiac chest pain?")
    test_chat("What are the symptoms of acute coronary syndrome?", "test_session")
    
    # Test history
    test_history("test_session")
    
    print("✅ API testing completed!")

# Example cURL commands:
"""
# Health check
curl -X GET "http://localhost:8000/health"

# Chat request
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the risk factors for cardiac chest pain?",
    "session_id": "my_session"
  }'

# Get chat history
curl -X GET "http://localhost:8000/history/my_session"

# Clear chat history
curl -X DELETE "http://localhost:8000/history/my_session"

# Check status
curl -X GET "http://localhost:8000/status"
"""