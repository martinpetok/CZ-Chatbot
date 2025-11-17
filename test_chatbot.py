"""
Test script for Zorgvinder Healthcare Chatbot
Run this to verify everything is working before deployment
"""

import requests
import sys

def test_backend():
    """Test if backend is running and responding."""
    print("Testing backend...")
    
    try:
        # Test health endpoint
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ Backend is running!")
        else:
            print(f"❌ Backend health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend. Is it running on port 8000?")
        print("   Start it with: uvicorn backend:app --reload")
        return False
    
    return True


def test_chat_api():
    """Test the chat endpoint."""
    print("\nTesting chat API...")
    
    test_message = "I need ADHD care in Eindhoven"
    
    try:
        response = requests.post(
            "http://localhost:8000/chat",
            json={"message": test_message},
            timeout=60  # Scraping can take time
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Chat API is working!")
            print(f"\nTest query: '{test_message}'")
            print(f"Response preview: {data['response'][:200]}...")
            return True
        else:
            print(f"❌ Chat API failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Chat API test failed: {str(e)}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Zorgvinder Healthcare Chatbot - Test Suite")
    print("=" * 60)
    print()
    
    # Test 1: Backend health
    if not test_backend():
        sys.exit(1)
    
    # Test 2: Chat API
    if not test_chat_api():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Open index.html in your browser")
    print("2. Try chatting with the bot")
    print("3. Check README_SETUP.md for deployment instructions")


if __name__ == "__main__":
    main()
