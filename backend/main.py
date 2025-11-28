import os
import io
import sys
import uvicorn
import httpx
from typing import Optional, Dict, List
from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
load_dotenv()
# --- LANGCHAIN & OPENROUTER IMPORTS ---
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# --- CONFIGURATION ---
# 1. OpenRouter API Key (Set this in your terminal or .env file)
# export OPENROUTER_API_KEY="sk-or-v1-..."
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = "openai/gpt-oss-20b:free" # Cost-effective and fast for HTML editing

# 2. External OCR Service (Your VM URL)
CHANDRA_OCR_URL = "http://34.27.210.23:8001/predict"

# 3. In-Memory Store (To remember document content for the chat)
# In production, use a database (Redis/Postgres).
# Structure: { "filename": "extracted text/html content" }
DOCUMENT_STORE: Dict[str, str] = {}

# --- PDF SUPPORT CHECK ---
try:
    from pdf2image import convert_from_bytes
    PDF_SUPPORT = True
except (ImportError, Exception):
    print("WARNING: pdf2image not found. PDF support disabled.")
    PDF_SUPPORT = False

app = FastAPI(title="Chandra Bot Backend")

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- DATA MODELS ---
class ChatRequest(BaseModel):
    message: str
    filename: Optional[str] = None # The file the user is talking about
    current_html: Optional[str] = None # The current HTML in the editor (if user manually edited it)

# --- UTILS ---
def get_llm():
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not set.")
    
    return ChatOpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        model=OPENROUTER_MODEL,
        temperature=0.2 # Low temperature for precise code editing
    )

# --- ENDPOINTS ---

@app.get("/")
async def root():
    return {"message": "Chandra Backend with LangChain is Running"}

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    print(f"📥 Received file: {file.filename}")
    
    try:
        file_content = await file.read()
        filename = file.filename
        content_type = file.content_type

        # 1. Handle PDF Conversion
        if content_type == "application/pdf":
            if not PDF_SUPPORT:
                raise HTTPException(400, detail="PDF support missing on server.")
            try:
                images = convert_from_bytes(file_content)
                img_byte_arr = io.BytesIO()
                images[0].save(img_byte_arr, format='JPEG')
                file_content = img_byte_arr.getvalue()
                filename = f"{file.filename}.jpg"
                content_type = "image/jpeg"
            except Exception as e:
                raise HTTPException(400, detail=f"PDF Conversion Failed: {str(e)}")

        # 2. Send to Chandra/Florence-2 for OCR
        print(f"🔄 Sending to OCR Service: {CHANDRA_OCR_URL}")
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    CHANDRA_OCR_URL,
                    files={'file': (filename, file_content, content_type)},
                    params={"task_prompt": "<OCR>"}, 
                    timeout=60.0
                )
            except httpx.RequestError as e:
                raise HTTPException(503, detail=f"OCR Service Unreachable: {e}")

            if response.status_code != 200:
                raise HTTPException(response.status_code, detail=f"OCR Error: {response.text}")

            result = response.json()
            
            # 3. Extract the actual text from the complex response
            # Florence-2 returns something like: {'<OCR>': 'The text...'}
            generated_text = result.get("result", {}).get("<OCR>", "")
            
            # Fallback if structure is different
            if not generated_text and isinstance(result.get("result"), str):
                generated_text = result["result"]

            # 4. Auto-Format with LLM
            print(f"🎨 Auto-Formatting OCR text with LLM...")
            try:
                llm = get_llm()
                format_system_prompt = """
                You are an expert AI Document Formatter.
                Your goal is to take raw, messy OCR text and convert it into a clean, professional HTML document.
                
                RULES:
                1. **ACCURACY**: Do not change the actual data (names, dates, IDs). Just structure it.
                2. **VISUAL STYLE**:
                   - Create a realistic HTML representation of the document (e.g., ID card, letter).
                   - Use a **WHITE BACKGROUND** (`background-color: white;`) for the card/document container.
                   - Use **BLACK TEXT** (`color: black;`) for the main content.
                   - Use a professional font (sans-serif).
                   - Add a border, padding, and shadow to make it look like a real card/paper.
                3. **OUTPUT**: Return ONLY the valid HTML code. No markdown fences.
                """
                
                format_user_prompt = f"RAW OCR TEXT:\n{generated_text}"
                
                messages = [
                    SystemMessage(content=format_system_prompt),
                    HumanMessage(content=format_user_prompt)
                ]
                
                response = llm.invoke(messages)
                formatted_html = response.content
                print("✅ Auto-Format Complete.")
                
            except Exception as e:
                print(f"⚠️ Auto-Format Failed: {e}")
                formatted_html = f"<pre>{generated_text}</pre>" # Fallback to raw text

            # 5. Save to Memory (So the Chatbot can access it later)
            # Use original filename as key
            original_name = file.filename 
            DOCUMENT_STORE[original_name] = formatted_html
            
            print(f"✅ OCR Success. Stored {len(formatted_html)} chars for '{original_name}'")
            
            return {
                "filename": original_name,
                "generated_text": formatted_html, 
                "message": "File processed and formatted successfully"
            }

    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(500, detail=str(e))


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """
    This endpoint handles the 'Edit this HTML' logic using LangChain.
    """
    print(f"💬 Chat Request: {request.message}")
    
    # 1. Context Retrieval
    # If frontend sends current_html (user manual edits), prefer that.
    # Otherwise, fetch from our server memory.
    context_content = request.current_html
    if not context_content and request.filename:
        context_content = DOCUMENT_STORE.get(request.filename, "")
    
    if not context_content:
        # If no document is loaded, just chat normally
        context_content = "No document is currently loaded."

    # 2. Construct Prompt for HTML Editing
    system_prompt = """
    You are an expert AI Document Editor. 
    Your goal is to help the user edit the content of a document that was just scanned via OCR.
    
    RULES:
    1. The user will ask you to change, format, or fix the text.
    2. You MUST return the FULL updated content in valid, renderable HTML format.
    3. Do NOT explain what you did. JUST return the HTML code.
    4. **ACCURACY IS CRITICAL**: 
       - Do NOT confuse "Name" with "Father's Name" (S/O). 
       - If the document is an ID card (like Aadhaar), ensure the Name, DOB, and ID Number are extracted correctly from the context.
       - "Amit Shivhare" is likely the Name, "Harishankar Shivhare" is likely the Father.
    5. **VISUAL STYLE**:
       - Create a realistic HTML representation of the document.
       - Use a **WHITE BACKGROUND** (`background-color: white;`) for the card/document container.
       - Use **BLACK TEXT** (`color: black;`) for the main content.
       - Use a professional font (sans-serif).
       - Add a border and padding to make it look like a real card.
    6. Apply the user's requested changes (e.g., "change DOB to 13/03/2004") PRECISELY to the content.
    7. Do NOT include markdown code fences (like ```html). Just return the raw HTML.
    """

    user_prompt = f"""
    --- CURRENT DOCUMENT CONTENT ---
    {context_content}
    --------------------------------
    
    USER REQUEST: {request.message}
    
    OUTPUT:
    """

    try:
        # 3. Call OpenRouter via LangChain
        llm = get_llm()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = llm.invoke(messages)
        ai_reply = response.content

        # 4. Update Store with new version (optional, keeps backend in sync)
        if request.filename:
            DOCUMENT_STORE[request.filename] = ai_reply

        return {
            "response": "Here is the updated document:",
            "updated_content": ai_reply # Frontend should display this in the Right Panel
        }

    except Exception as e:
        print(f"LLM Error: {e}")
        raise HTTPException(500, detail=f"AI Chat Error: {str(e)}")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)