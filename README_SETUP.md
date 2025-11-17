# CZ Healthcare Provider Chatbot

AI-powered chatbot that helps users find healthcare providers in the Netherlands through natural conversation.

---

## Overview

**What it does:** Searches for healthcare providers in the Netherlands using real-time data from zorgvinder.cz.nl

**How it works:** Users ask questions in plain English → GPT-4 analyzes intent → Playwright scrapes live data → Results returned conversationally

**Built for:** CZ Health Insurance - Zorgvinder website 
**Status:** Production Ready - keep cmd running in background

---

## Project Structure

```
Chatbot/
├── backend.py                # FastAPI backend server
├── chat.html                 # Popup widget interface
├── index.html                # Full-page interface
├── requirements.txt          # Python dependencies
├── .env                      # API keys (you need to create this)
├── start_chatbot.bat         # Windows startup script
├── test_chatbot.py           # Test script
├── AI_Chatbot.png           # Chatbot icon
├── czlogo.png               # CZ logo
└── README.md                # This file
```

---

## Quick Start 
- click start-chatbot.bat to run and keep cmd (back-end) running in background 

### Prerequisites
- Python 3.8+
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- Windows/Mac/Linux

### Installation (5 minutes)

**Step 1: Install Dependencies**
```bash
pip install -r requirements.txt
```

**Step 2: Install Chromium Browser**
```bash
python -m playwright install chromium
```

**Step 3: Configure API Key**

Create a `.env` file in the project root:
```bash
OPENAI_API_KEY=sk-your-actual-key-here
```

**Step 4: Start the Backend**

**Windows:**
```bash
# Double-click start_chatbot.bat
# OR run in terminal:
start_chatbot.bat
```

**Mac/Linux:**
```bash
python -m uvicorn backend:app --reload
```

**Step 5: Test the System**
```bash
# Run the test script
python test_chatbot.py
```

**Step 6: Open the Frontend**
- For popup version: Open `chat.html` in your browser
- For full-page version: Open `index.html` in your browser

---

## Verify Installation

### Test 1: Backend Health Check
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy"}
```

### Test 2: OpenAI Connection
```bash
curl http://localhost:8000/test-openai
# Should return: {"status": "success"}
```

### Test 3: Run Test Script
```bash
python test_chatbot.py
# Should pass all tests
```

### Test 4: Try the Chatbot
1. Open `chat.html` in browser
2. Click the chat bubble (bottom-right)
3. Type: "I need ADHD care in Eindhoven"
4. Should see provider results in 4-5 seconds

---

## Using the Interfaces

### Option 1: Popup Widget (chat.html)

**Features:**
- Floating chat bubble (bottom-right corner)
- Custom CZ logo and branding
- Minimizable interface
- Perfect for embedding on websites

**Customization:**
```html
<!-- Change the chat bubble image -->
<img src="AI_Chatbot.png" alt="Chat">

<!-- Change the header logo -->
<img src="czlogo.png" alt="Healthcare Icon">
```

### Option 2: Full-Page Chat (index.html)

**Features:**
- Full-screen chat experience
- Larger conversation area
- Better for dedicated chat page

**Use case:** When you want a standalone chat page

---

## Configuration

### Backend Configuration

**API Endpoint (in HTML files):**
```javascript
const API_URL = 'http://localhost:8000/chat';
```

**For production, change to:**
```javascript
const API_URL = 'https://yourdomain.com/api/chat';
```

## Testing

### Example Queries

Try these in the chatbot:
- "I need ADHD care in Eindhoven"
- "Find me a dentist in Amsterdam"
- "Looking for a physiotherapist in Rotterdam"
- "Where can I find mental health support in Utrecht?"
- "I need a GP in The Hague"

### API Testing

```bash
# Health check
curl http://localhost:8000/health

# Test chat endpoint
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I need ADHD care in Eindhoven", "conversation_history": []}'
```

### View API Documentation

Once backend is running:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Features
 
**Real-Time Data** - Scrapes live provider information  
**Insurance Coverage** - Shows if provider is covered by CZ  
**Location-Based** - Includes distance from search location  
**Conversational Memory** - Maintains context across messages  
**Multi-Turn Conversations** - Ask follow-up questions  
**Error Recovery** - Gracefully handles timeouts and errors   
**Two Interfaces** - Popup widget + full-page chat  

---

## Technical Details

### Backend (Python)
- **Framework:** FastAPI
- **AI:** OpenAI GPT-4o-mini
- **Web Scraping:** Playwright (headless Chromium)
- **Concurrency:** AsyncIO + ThreadPoolExecutor (max 3 workers)
- **Server:** Uvicorn ASGI

### Frontend (JavaScript)
- **Stack:** Vanilla JavaScript (no frameworks)
- **UI:** HTML5/CSS3
- **Communication:** Fetch API
- **State:** In-memory conversation history

### Files Explained

| File | Purpose |
|------|---------|
| `backend.py` | FastAPI server with GPT-4 + Playwright scraper |
| `chat.html` | Popup widget interface with CZ branding |
| `index.html` | Full-page chat interface |
| `start_chatbot.bat` | Windows startup script |
| `test_chatbot.py` | Automated testing script |
| `requirements.txt` | Python package dependencies |
| `.env` | API keys (create this yourself) |
| `AI_Chatbot.png` | Chat bubble icon |
| `czlogo.png` | CZ company logo |

---

## Troubleshooting

### "OPENAI_API_KEY is not set"

**Solution:**
```bash
# Create .env file with your API key
echo "OPENAI_API_KEY=sk-your-key" > .env
# Restart backend
```

### "Playwright browser not found"

**Solution:**
```bash
python -m playwright install chromium
```

### Backend Won't Start

**Common causes:**
- Port 8000 already in use
- Virtual environment not activated
- Missing dependencies

**Solutions:**
```bash
# Check if port is in use
netstat -ano | findstr :8000

# Reinstall dependencies
pip install -r requirements.txt

# Try different port
python -m uvicorn backend:app --port 8001 --reload
```

### Test Script Fails

**Run diagnostics:**
```bash
python test_chatbot.py
```

**If it fails:**
1. Make sure backend is running
2. Check `.env` file exists
3. Verify OpenAI API key is valid
4. Check internet connection

---

## Deployment

### Option 1: Same Server (Recommended)

**Deploy Backend:**
```bash
# Install production server
pip install gunicorn

# Run with Gunicorn
gunicorn backend:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

**Deploy Frontend:**
1. Copy `chat.html` to your website
2. Update API_URL to your backend URL
3. Ensure `AI_Chatbot.png` and `czlogo.png` are accessible

### Option 2: Separate Hosting

**Backend Options:**
- Heroku
- Railway
- Render
- AWS EC2
- DigitalOcean

**Frontend Options:**
- Netlify
- Vercel
- GitHub Pages
- Your own web server

### Production Checklist

- [ ] Set `OPENAI_API_KEY` environment variable
- [ ] Update CORS to specific domain
- [ ] Use HTTPS for both frontend and backend
- [ ] Test on multiple browsers
- [ ] Verify mobile responsiveness
- [ ] Set up error monitoring
- [ ] Configure rate limiting
- [ ] Backup configuration files

---

## Dependencies

From `requirements.txt`:
```txt
playwright==1.48.0          # Web scraping
openai==1.54.0              # GPT-4 AI
nest-asyncio==1.6.0         # Async compatibility
fastapi==0.115.0            # Backend framework
uvicorn==0.32.0             # ASGI server
python-multipart==0.0.12    # File uploads
```

---

## API Endpoints

**POST /chat**
- Main chatbot endpoint
- Request: `{"message": str, "conversation_history": list}`
- Response: `{"response": str, "conversation_history": list}`
- Timeout: 90 seconds

**GET /**
- Health check
- Response: `{"status": "ok"}`

**GET /health**
- Health check
- Response: `{"status": "healthy"}`

**GET /test-openai**
- Test OpenAI connectivity
- Response: `{"status": "success|error", "response": str}`

---

## Quick Commands Reference

```bash
# Install everything
pip install -r requirements.txt
python -m playwright install chromium

# Start backend (Windows)
start_chatbot.bat

# Start backend (Mac/Linux)
python -m uvicorn backend:app --reload

# Run tests
python test_chatbot.py

# Check health
curl http://localhost:8000/health

# View API docs
# Open: http://localhost:8000/docs
```

---

## Summary

**You have:**
- Complete AI chatbot system
- Two frontend interfaces (popup + full-page)
- Production-ready backend
- Automated test script
- Windows startup script
- Custom CZ branding
- Full documentation

---

**Version:** 1.0  
**Last Updated:** November 2024  
**Quick Start:** Run `start_chatbot.bat` → Open `chat.html` → cmd in background → Begin using
