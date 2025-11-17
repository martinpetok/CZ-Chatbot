"""
FastAPI Backend for Zorgvinder Healthcare Chatbot
Run with: python run.py (see run.py file)
"""

import sys
import asyncio
from concurrent.futures import ThreadPoolExecutor

# 🔧 Set event loop policy for Windows
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from playwright.sync_api import sync_playwright  # Use sync version
import json
import os
from typing import Dict, Optional, List, Tuple
from dotenv import load_dotenv
from openai import AsyncOpenAI
import traceback

# ========================================
# APP SETUP
# ========================================

app = FastAPI(title="Zorgvinder Healthcare Chatbot API")

# Thread pool for running sync Playwright
executor = ThreadPoolExecutor(max_workers=3)

# CORS - allow frontend to call API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========================================
# CONFIGURATION
# ========================================

# Load environment variables (.env)
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise RuntimeError("OPENAI_API_KEY is not set!")

# Async OpenAI client with increased timeout
client = AsyncOpenAI(
    api_key=api_key,
    timeout=90.0,
    max_retries=3
)

# ========================================
# ZORGVINDER SCRAPER (SYNC VERSION)
# ========================================

def get_care_type(term: str) -> str:
    """Convert English to Dutch care type."""
    mapping = {
    "adhd": "ggz", "mental health": "ggz", "psychiatry": "ggz",
    "psychologist": "psycholoog", "therapist": "psycholoog",
    "doctor": "huisarts", "gp": "huisarts",
    "physiotherapy": "fysiotherapeut", "physio": "fysiotherapeut",
    "physiotherapist": "fysiotherapeut", "physical therapy": "fysiotherapeut",
    "physical therapist": "fysiotherapeut", "fysio": "fysiotherapeut",
    "fysiotherapie": "fysiotherapeut", "pt": "fysiotherapeut",
    "dentist": "tandarts", "pharmacy": "apotheek",
    "hospital": "ziekenhuis",
    }
    return mapping.get(term.lower(), term.lower())

def translate_nl_to_en(text: str) -> str:
    """Translate some Dutch phrases to English."""
    translations = {
        "vergoed": "covered",
        "Nog geen contract: een deel niet vergoed": "No contract: partially not covered",
        "Nog geen contract": "No contract",
        "een deel niet vergoed": "partially not covered",
        "km van uw locatie": "km from your location",
        "op basis van": "based on",
        "waarderingen voor Reviews": "reviews",
        "Reviews": "reviews",
    }
    result = text
    for nl, en in translations.items():
        result = result.replace(nl, en)
    return result


def scrape_zorgvinder_sync(care_type: str, location: str) -> dict:
    """
    SYNC scraper using Playwright (runs in thread pool).
    Returns raw providers list.
    """
    care_slug = care_type.lower().strip().replace(" ", "-")
    location_slug = location.lower().strip().replace(" ", "-")
    url = f"https://zorgvinder.cz.nl/resultaten/{care_slug}/{location_slug}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(3000)

            text = page.evaluate("() => document.body.innerText")
            lines = [line.strip() for line in text.split("\n") if line.strip()]

            print("🔎 Zorgvinder URL:", url)
            print("🔎 Total lines scraped:", len(lines))
            print("🔎 First 40 lines:")
            for line in lines[:40]:
                print("   ", repr(line))

            providers = []
            i = 0

            skip_substrings = [
                "filteropties", "resultatenlijst", "alleen met",
                "zorgverleners", "vind de beste", "naar de inhoud",
                "naar het eind", "cookie", "toestemming", "onze website",
                "privacy", "algemene voorwaarden",
            ]

            while i < len(lines) - 1:
                name = lines[i]
                addr = lines[i + 1]

                # Skip obvious non-provider chunks
                if any(s in name.lower() for s in skip_substrings):
                    i += 1
                    continue
                if any(s in addr.lower() for s in skip_substrings):
                    i += 2
                    continue

                # Name should be non-trivial, not just digits, not obviously meta text
                if (
                    len(name) > 3
                    and not name.isdigit()
                    and not name.lower().startswith("contract")
                    and "km van uw" not in name.lower()
                    and "op basis van" not in name.lower()
                ):
                    # Address line: usually has a comma (e.g. "Straat 1, 5611 AB Eindhoven")
                    if "," in addr and not addr.isdigit():
                        provider = {"name": name, "address": addr}
                        j = i + 2

                        # Attach contract info
                        if j < len(lines) and (
                            "Contract:" in lines[j]
                            or lines[j].startswith("Nog geen contract")
                        ):
                            provider["contract"] = lines[j].replace("Contract:", "").strip()
                            j += 1

                        # Distance
                        if j < len(lines) and "km van uw locatie" in lines[j]:
                            provider["distance"] = lines[j]
                            j += 1

                        # Reviews
                        if j < len(lines) and "op basis van" in lines[j]:
                            provider["review"] = lines[j].replace("- ", "").strip()
                            j += 1

                        providers.append(provider)
                        i = j
                        continue

                i += 1

            browser.close()

            print("✅ Providers found (raw):", len(providers))
            for pvd in providers[:5]:
                print("   Provider sample:", pvd)

            return {
                "success": True,
                "url": url,
                "providers": providers,
                "total": len(providers),
            }

    except Exception as e:
        print("⚠️ Error in scrape_zorgvinder_sync:", repr(e))
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "url": url,
            "providers": [],
            "total": 0,
        }


async def scrape_zorgvinder(care_type: str, location: str) -> dict:
    """
    Async wrapper that runs sync scraper in thread pool.
    """
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        executor,
        scrape_zorgvinder_sync,
        care_type,
        location
    )


async def search_zorgvinder(query: str, location: str) -> dict:
    """High-level wrapper used by the tool. Returns formatted results."""
    care_type = get_care_type(query)
    result = await scrape_zorgvinder(care_type, location)

    if not result["success"]:
        return {
            "results": [],
            "error": result.get("error", "Unknown error"),
            "url": result["url"],
        }

    providers = result["providers"]

    formatted_providers = []
    for pvd in providers[:10]:
        formatted = {
            "name": pvd["name"],
            "address": pvd.get("address", "N/A"),
        }
        if "contract" in pvd:
            formatted["contract"] = translate_nl_to_en(pvd["contract"])
        if "distance" in pvd:
            formatted["distance"] = translate_nl_to_en(pvd["distance"])
        if "review" in pvd:
            formatted["review"] = translate_nl_to_en(pvd["review"])
        formatted_providers.append(formatted)

    return {
        "results": formatted_providers,
        "total_found": result["total"],
        "url": result["url"],
    }


# ========================================
# OPENAI CHATBOT (ASYNC)
# ========================================

tools = [
    {
        "type": "function",
        "function": {
            "name": "search_zorgvinder",
            "description": "Search for healthcare providers in the Netherlands using zorgvinder.cz.nl.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Type of healthcare (e.g., 'ADHD', 'mental health', 'dentist')",
                    },
                    "location": {
                        "type": "string",
                        "description": "City name in the Netherlands (e.g., 'Eindhoven', 'Amsterdam')",
                    },
                },
                "required": ["query", "location"],
            },
        },
    }
]


async def chat_with_gpt(prompt: str, conversation_history: Optional[List[dict]] = None) -> Tuple[str, List[dict]]:
    """
    Async chat with GPT and return response + updated history.
    Returns: (response_text, updated_history)
    """
    if conversation_history is None:
        conversation_history = []

    # Add system message if first message
    if len(conversation_history) == 0:
        conversation_history.append({
            "role": "system",
            "content": (
                "You are a health information assistant for the Netherlands. "
                "You help users find doctors and mental health care via zorgvinder.cz.nl. "
                "You MUST NOT diagnose or give treatment instructions. "
                "If a user asks for a diagnosis, say you cannot diagnose and offer to find professionals instead. "
                "When presenting search results, format them clearly with provider names, addresses, and contract status. "
                "Always include the link to view all results."
            ),
        })

    # Add user message
    conversation_history.append({"role": "user", "content": prompt})

    # First API call with retry logic
    max_retries = 3
    first = None
    
    for attempt in range(max_retries):
        try:
            print(f"🔄 Attempting OpenAI API call (attempt {attempt + 1}/{max_retries})...")
            first = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=conversation_history,
                tools=tools,
            )
            print("✅ OpenAI API call successful!")
            break
        except Exception as e:
            print(f"⚠️ OpenAI API error (attempt {attempt + 1}/{max_retries}): {type(e).__name__} - {str(e)}")
            if attempt == max_retries - 1:
                raise HTTPException(
                    status_code=503,
                    detail=f"OpenAI API connection failed after {max_retries} attempts. Please check your internet connection and try again."
                )
            wait_time = 2 ** attempt
            print(f"⏳ Waiting {wait_time} seconds before retry...")
            await asyncio.sleep(wait_time)
    
    msg = first.choices[0].message

    # If no tool call, return response
    if not getattr(msg, "tool_calls", None):
        conversation_history.append({"role": "assistant", "content": msg.content})
        return msg.content, conversation_history

    # Handle single tool call
    tool_call = msg.tool_calls[0]
    tool_name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)

    if tool_name == "search_zorgvinder":
        print(f"🔍 Calling search_zorgvinder with query='{args.get('query', '')}', location='{args.get('location', '')}'")
        tool_result = await search_zorgvinder(
            query=args.get("query", ""),
            location=args.get("location", ""),
        )
    else:
        tool_result = {"results": [], "error": f"Unknown tool {tool_name}"}

    # Add tool call + tool result to history
    conversation_history.append(msg)
    conversation_history.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(tool_result),
    })

    # Final response with tool results
    final = None
    for attempt in range(max_retries):
        try:
            print(f"🔄 Final OpenAI API call (attempt {attempt + 1}/{max_retries})...")
            final = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=conversation_history,
            )
            print("✅ Final OpenAI API call successful!")
            break
        except Exception as e:
            print(f"⚠️ Final OpenAI API error (attempt {attempt + 1}/{max_retries}): {type(e).__name__} - {str(e)}")
            if attempt == max_retries - 1:
                raise HTTPException(
                    status_code=503,
                    detail=f"OpenAI API connection failed after {max_retries} attempts."
                )
            wait_time = 2 ** attempt
            print(f"⏳ Waiting {wait_time} seconds before retry...")
            await asyncio.sleep(wait_time)

    final_response = final.choices[0].message.content
    conversation_history.append({"role": "assistant", "content": final_response})

    return final_response, conversation_history


# ========================================
# API ENDPOINTS
# ========================================

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[list] = None


class ChatResponse(BaseModel):
    response: str
    conversation_history: list


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint (async)."""
    try:
        response, history = await chat_with_gpt(
            request.message,
            request.conversation_history
        )
        return ChatResponse(
            response=response,
            conversation_history=history
        )
    except HTTPException:
        raise
    except Exception as e:
        print("⚠️ Error in /chat endpoint:", repr(e))
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Zorgvinder Healthcare Chatbot API"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/test-openai")
async def test_openai():
    """Test OpenAI API connectivity"""
    try:
        print("🧪 Testing OpenAI API connection...")
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Say 'Hello'"}],
            max_tokens=10
        )
        result = response.choices[0].message.content
        print(f"✅ OpenAI API test successful! Response: {result}")
        return {
            "status": "success",
            "response": result,
            "message": "OpenAI API is accessible"
        }
    except Exception as e:
        print(f"❌ OpenAI API test failed: {type(e).__name__} - {str(e)}")
        traceback.print_exc()
        return {
            "status": "error",
            "error": str(e),
            "type": type(e).__name__,
            "message": "Cannot connect to OpenAI API."
        }


# ========================================
# STARTUP
# ========================================

if __name__ == "__main__":
    print(f"API Key configured: {api_key[:10]}...")
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, loop="asyncio")