import os
import io
import sys
import re
import uvicorn
import httpx
import base64
import uuid
from typing import Optional, Dict, List
from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

# --- LANGCHAIN & OPENROUTER IMPORTS ---
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# --- CONFIGURATION ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "your-openrouter-key")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3-5-sonnet-20241022")

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://your-project.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "your-anon-key")

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    print(f"Warning: Failed to initialize Supabase client: {e}")
    supabase = None

# External OCR Service
CHANDRA_OCR_URL = "http://34.27.210.23:8001/predict"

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
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- DATA MODELS ---
class ChatRequest(BaseModel):
    message: str
    document_id: str
    current_html: Optional[str] = None

# --- AUTH DEPENDENCY ---
async def get_user_id(authorization: str = Header(None)):
    if not authorization:
        # Fallback for dev mode if auth isn't fully wired yet
        return "development-user-id"
    token = authorization.split(" ")[1] if " " in authorization else authorization
    try:
        if not supabase:
            return "development-user-id"
        user_response = supabase.auth.get_user(token)
        if not user_response or not user_response.user:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_response.user.id
    except Exception as e:
        # For simplicity while testing without real Auth:
        print(f"Auth verification failed: {e}")
        return "development-user-id"

# --- UTILS ---
def clean_html_output(text: str) -> str:
    """Remove markdown fences and extract clean HTML"""
    if not text:
        return ""
    text = re.sub(r'^```html\s*\n?', '', text, flags=re.IGNORECASE | re.MULTILINE)
    text = re.sub(r'^```\s*\n?', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n?```$', '', text)
    return text.strip()

def detect_image_format(file_content: bytes) -> str:
    """Detect actual image format from bytes"""
    if file_content[:4] == b'\xff\xd8\xff\xe0' or file_content[:4] == b'\xff\xd8\xff\xe1':
        return 'image/jpeg'
    elif file_content[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    elif file_content[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    elif file_content[:2] == b'BM':
        return 'image/bmp'
    elif file_content[:4] == b'RIFF' and file_content[8:12] == b'WEBP':
        return 'image/webp'
    return 'image/jpeg'

def get_llm(max_tokens: int = 8192):
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not set.")
    return ChatOpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        model=OPENROUTER_MODEL,
        temperature=0.1,
        max_tokens=max_tokens,
        model_kwargs={"top_p": 0.9}
    )

def create_fallback_html(content: str, title: str = "Document Content") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        body {{ font-family: sans-serif; line-height: 1.6; max-width: 900px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        .document {{ background: white; padding: 40px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .content {{ white-space: pre-wrap; word-wrap: break-word; }}
    </style>
</head>
<body>
    <div class="document">
        <h1>{title}</h1>
        <div class="content">{content}</div>
    </div>
</body>
</html>"""

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...), user_id: str = Depends(get_user_id)):
    print(f"\n📥 FILE UPLOAD STARTED: {file.filename} by {user_id}")
    
    try:
        file_content = await file.read()
        original_content = file_content
        filename = file.filename
        content_type = file.content_type
        
        # 1. Upload Original File to Storage
        public_url = ""
        if supabase and user_id != "development-user-id":
            storage_path = f"{user_id}/{uuid.uuid4()}_{filename}"
            try:
                supabase.storage.from_("chandra_documents").upload(
                    file=original_content,
                    path=storage_path,
                    file_options={"content-type": content_type}
                )
                public_url = supabase.storage.from_("chandra_documents").get_public_url(storage_path)
            except Exception as e:
                print(f"⚠️ Storage upload failed: {e}")

        # 2. PDF Conversion
        if content_type == "application/pdf" or filename.lower().endswith('.pdf'):
            if not PDF_SUPPORT:
                raise HTTPException(400, detail="PDF support missing on server.")
            try:
                images = convert_from_bytes(file_content, dpi=300, fmt='jpeg')
                img_byte_arr = io.BytesIO()
                images[0].save(img_byte_arr, format='JPEG', quality=95)
                file_content = img_byte_arr.getvalue()
                filename = f"{os.path.splitext(file.filename)[0]}.jpg"
                content_type = "image/jpeg"
            except Exception as e:
                raise HTTPException(400, detail=f"PDF Conversion Failed: {str(e)}")

        # 3. DOCX Check
        is_docx = False
        generated_text = ""
        if content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or filename.lower().endswith('.docx'):
            is_docx = True
            try:
                from docx import Document
                doc = Document(io.BytesIO(file_content))
                full_text = [para.text for para in doc.paragraphs if para.text.strip()]
                generated_text = "\n\n".join(full_text)
            except Exception as e:
                raise HTTPException(400, detail=f"DOCX Read Failed: {str(e)}")

        # 4. OCR Service
        if not is_docx:
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    response = await client.post(
                        CHANDRA_OCR_URL,
                        files={'file': (filename, file_content, content_type)},
                        params={"task_prompt": "<OCR>"}
                    )
                    if response.status_code == 200:
                        result = response.json()
                        generated_text = result.get("result", {}).get("<OCR>", "")
                        if not generated_text and isinstance(result.get("result"), str):
                            generated_text = result["result"]
            except Exception as e:
                print(f"⚠️ External OCR error: {e}")

        # 5. Vision HTML Generation
        formatted_html = ""
        try:
            llm = get_llm(max_tokens=8192)
            if is_docx:
                system_prompt = "You are an expert at converting document text into beautiful, professional HTML. Output ONLY complete HTML code. Start with <!DOCTYPE html>."
                user_prompt = f"Convert this text into HTML:\n{generated_text}"
                messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            else:
                detected_format = detect_image_format(file_content)
                base64_image = base64.b64encode(file_content).decode('utf-8')
                system_prompt = "You are an expert at recreating documents from images exactly as HTML/CSS. Match colors, fonts, layouts exactly. Output ONLY complete HTML code."
                ocr_info = f"OCR TEXT:\n{generated_text}" if generated_text else "Extract text from image manually."
                user_prompt = f"Recreate this document exactly as shown in the image.\n{ocr_info}"
                
                messages = [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=[
                        {"type": "text", "text": user_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{detected_format};base64,{base64_image}"}}
                    ])
                ]
            
            response = llm.invoke(messages)
            formatted_html = clean_html_output(response.content)
            
            if not ('<' in formatted_html and '>' in formatted_html):
                formatted_html = create_fallback_html(generated_text, "Extracted Document")
        except Exception as e:
            print(f"HTML Gen Error: {e}")
            formatted_html = create_fallback_html(generated_text, "Document Error")

        # 6. Save to Supabase DB
        doc_id = str(uuid.uuid4())
        if supabase and user_id != "development-user-id":
            doc_data = {
                "user_id": user_id,
                "filename": file.filename,
                "original_file_url": public_url,
                "ocr_text": generated_text,
                "generated_html": formatted_html
            }
            res = supabase.table("documents").insert(doc_data).execute()
            if res.data:
                doc_id = res.data[0]['id']
        else:
            # Fallback for dev mode without DB
            global dev_document_store
            if 'dev_document_store' not in globals():
                global dev_document_store
                dev_document_store = {}
            dev_document_store[doc_id] = formatted_html
            
        print(f"✅ UPLOAD COMPLETE. Doc ID: {doc_id}")
        return {
            "document_id": doc_id,
            "filename": file.filename,
            "generated_text": formatted_html,
            "message": "File processed successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {e}")
        raise HTTPException(500, detail=f"Upload error: {str(e)}")

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest, user_id: str = Depends(get_user_id)):
    print(f"\n💬 CHAT REQUEST for doc: {request.document_id}")
    
    context_content = request.current_html
    
    # 1. Retrieve Document
    if supabase and user_id != "development-user-id":
        res = supabase.table("documents").select("generated_html").eq("id", request.document_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Document not found")
        if not context_content:
            context_content = res.data[0]['generated_html']
    else:
        # Dev fallback
        if 'dev_document_store' in globals() and request.document_id in dev_document_store:
            if not context_content:
                context_content = dev_document_store[request.document_id]

    if not context_content:
        return {"response": "No document loaded.", "updated_content": None}

    # 2. Save User Chat to DB
    if supabase and user_id != "development-user-id":
        supabase.table("chat_messages").insert({
            "document_id": request.document_id,
            "user_id": user_id,
            "role": "user",
            "content": request.message
        }).execute()

    # 3. LLM Request
    system_prompt = "You are an expert HTML document editor. Modify the HTML based on the user's request. Keep existing styling intact. Return ONLY the complete updated HTML code."
    user_prompt = f"CURRENT HTML DOCUMENT:\n{context_content}\n\nREQUESTED CHANGE: {request.message}\n\nOUTPUT ONLY THE UPDATED HTML CODE."

    try:
        llm = get_llm(max_tokens=8192)
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        
        response = llm.invoke(messages)
        ai_reply = clean_html_output(response.content)
        
        if not ai_reply or len(ai_reply) < 100:
            ai_reply = context_content

        # 4. Save AI Response to DB and update Document
        if supabase and user_id != "development-user-id":
            supabase.table("chat_messages").insert({
                "document_id": request.document_id,
                "user_id": user_id,
                "role": "assistant",
                "content": "Document updated."
            }).execute()
            
            supabase.table("documents").update({"generated_html": ai_reply}).eq("id", request.document_id).execute()
        else:
            if 'dev_document_store' in globals():
                dev_document_store[request.document_id] = ai_reply

        return {"response": "Document updated successfully", "updated_content": ai_reply}

    except Exception as e:
        print(f"❌ Chat error: {e}")
        raise HTTPException(500, detail=f"AI Chat Error: {str(e)}")

@app.get("/api/documents")
async def list_documents(user_id: str = Depends(get_user_id)):
    if supabase and user_id != "development-user-id":
        res = supabase.table("documents").select("id, filename, created_at").eq("user_id", user_id).order("created_at", desc=True).execute()
        return {"documents": res.data}
    return {"documents": []}

@app.get("/api/documents/{doc_id}")
async def get_document(doc_id: str, user_id: str = Depends(get_user_id)):
    if supabase and user_id != "development-user-id":
        res = supabase.table("documents").select("*").eq("id", doc_id).eq("user_id", user_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Not found")
        
        chats_res = supabase.table("chat_messages").select("*").eq("document_id", doc_id).order("created_at").execute()
        
        data = res.data[0]
        data['chat_history'] = chats_res.data
        return data
    
    if 'dev_document_store' in globals() and doc_id in dev_document_store:
        return {"id": doc_id, "generated_html": dev_document_store[doc_id], "chat_history": []}
        
    raise HTTPException(status_code=404, detail="Not found")

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "supabase_connected": supabase is not None,
        "pdf_support": PDF_SUPPORT
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)