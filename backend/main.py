import os
import io
import sys
import re

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

import uvicorn
import httpx
import base64
import uuid
import logging
import json
from datetime import datetime
from typing import Optional, Dict, List
from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Header, Depends
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from supabase import create_client, Client
from html.parser import HTMLParser

load_dotenv()

# --- LANGCHAIN & OPENROUTER IMPORTS ---
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# --- CONFIGURATION ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "your-openrouter-key")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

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
HAS_PYMUPDF = False
HAS_PDF2IMAGE = False

try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    pass

try:
    from pdf2image import convert_from_bytes
    HAS_PDF2IMAGE = True
except (ImportError, Exception):
    pass

PDF_SUPPORT = HAS_PYMUPDF or HAS_PDF2IMAGE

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
LOG_FILE = os.path.join(os.path.dirname(__file__), "parsing_anomalies.log")

def log_anomaly(doc_id: str, filename: str, anomaly_type: str, message: str, details: str = ""):
    log_entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "doc_id": doc_id,
        "filename": filename,
        "anomaly_type": anomaly_type,
        "message": message,
        "details": details
    }
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        print(f"Failed to write log: {e}")

class HTMLSyntaxChecker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.errors = []
        
    def handle_starttag(self, tag, attrs):
        self_closing = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
        if tag not in self_closing:
            self.tags.append((tag, self.getpos()))
            
    def handle_endtag(self, tag):
        self_closing = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
        if tag in self_closing:
            return
        if not self.tags:
            self.errors.append(f"Unexpected closing tag </{tag}> at line {self.getpos()[0]}, col {self.getpos()[1]}")
            return
        expected, pos = self.tags.pop()
        if expected != tag:
            self.errors.append(f"Mismatched tag: expected </{expected}> (opened at line {pos[0]}), but found </{tag}> at line {self.getpos()[0]}")

    def check(self, html_content: str):
        try:
            self.feed(html_content)
        except Exception as e:
            self.errors.append(f"HTML Parsing fatal error: {str(e)}")
        while self.tags:
            tag, pos = self.tags.pop()
            self.errors.append(f"Unclosed tag <{tag}> opened at line {pos[0]}, col {pos[1]}")
        return self.errors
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
    model_name = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not set.")
    return ChatOpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        model=model_name,
        temperature=0.1,
        max_tokens=max_tokens,
        top_p=0.9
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

def generate_html_with_reflection(doc_id: str, filename: str, ocr_text: str, image_bytes_list: List[bytes] = None, is_docx: bool = False, max_attempts: int = 3) -> str:
    llm = get_llm(max_tokens=8192)
    
    # 1. Prepare initial generation prompt
    if is_docx:
        system_prompt = "You are an expert at converting document text into beautiful, professional HTML. Output ONLY complete HTML code. Start with <!DOCTYPE html>."
        user_prompt = f"Convert this text into HTML:\n{ocr_text}"
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    else:
        # If there are images, use the first image for layout matching
        base64_image = ""
        detected_format = "image/jpeg"
        if image_bytes_list and len(image_bytes_list) > 0:
            base64_image = base64.b64encode(image_bytes_list[0]).decode('utf-8')
            detected_format = detect_image_format(image_bytes_list[0])
            
        system_prompt = "You are an expert at recreating documents from images exactly as HTML/CSS. Match colors, fonts, layouts exactly. Output ONLY complete HTML code."
        ocr_info = f"OCR TEXT:\n{ocr_text}" if ocr_text else "Extract text from image manually."
        user_prompt = f"Recreate this document exactly as shown in the image.\n{ocr_info}"
        
        if base64_image:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=[
                    {"type": "text", "text": user_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{detected_format};base64,{base64_image}"}}
                ])
            ]
        else:
            messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            
    current_html = ""
    
    for attempt in range(1, max_attempts + 1):
        print(f"🔄 Reflection loop: Attempt {attempt} for {filename}")
        try:
            response = llm.invoke(messages)
            current_html = clean_html_output(response.content)
        except Exception as e:
            log_anomaly(doc_id, filename, "OCR_SERVICE_ERROR", f"LLM execution failed on attempt {attempt}: {str(e)}")
            if current_html:
                break
            else:
                raise e
                
        # Perform validation
        # Check 1: Programmatic syntax check
        syntax_checker = HTMLSyntaxChecker()
        syntax_errors = syntax_checker.check(current_html)
        
        # Check 2: LLM Validation
        llm_errors = []
        try:
            validation_system_prompt = (
                "You are a strict document validation auditor. Compare the generated HTML content against the original OCR text.\n"
                "Identify if there are any data transcription errors, missing fields, or incorrect numbers.\n"
                "Confirm that all text facts present in the OCR are accurate in the HTML. No fake names, numbers, or dates.\n"
                "Check that there are no markdown wrappers like ```html in the code itself.\n"
                "Provide your response in strict JSON format:\n"
                "{\n"
                '  "is_valid": true/false,\n'
                '  "errors": ["list of specific discrepancies or data issues found"]\n'
                "}"
            )
            validation_user_prompt = (
                f"ORIGINAL OCR TEXT:\n{ocr_text}\n\n"
                f"GENERATED HTML:\n{current_html}\n\n"
                "Perform auditing and output JSON."
            )
            
            val_llm = get_llm(max_tokens=1000)
            val_messages = [
                SystemMessage(content=validation_system_prompt),
                HumanMessage(content=validation_user_prompt)
            ]
            val_response = val_llm.invoke(val_messages)
            val_text = val_response.content.strip()
            
            json_match = re.search(r'\{.*\}', val_text, re.DOTALL)
            if json_match:
                val_json = json.loads(json_match.group(0))
                if not val_json.get("is_valid", True):
                    llm_errors = val_json.get("errors", ["Data mismatch identified"])
            else:
                print("Warning: Validator response not in JSON format")
        except Exception as e:
            print(f"Warning: LLM Auditor failed: {e}")
            
        all_errors = syntax_errors + llm_errors
        
        if not all_errors:
            print(f"✅ Reflection loop: Success on attempt {attempt}!")
            break
        else:
            error_summary = "; ".join(all_errors)
            anomaly_type = "HTML_SYNTAX_ERROR" if syntax_errors else "LLM_VALIDATION_ERROR"
            log_anomaly(doc_id, filename, anomaly_type, f"Attempt {attempt} validation failed: {error_summary[:300]}")
            print(f"❌ Validation errors on attempt {attempt}: {all_errors}")
            
            if attempt == max_attempts:
                log_anomaly(doc_id, filename, "REFLECTION_MAX_ATTEMPTS", f"Failed to correct HTML after {max_attempts} attempts.")
                break
                
            messages.append(HumanMessage(content=f"Attempt {attempt} HTML output:\n{current_html}"))
            feedback_msg = (
                f"The HTML output from attempt {attempt} has some issues. Please correct them and output the complete updated HTML.\n"
                "ISSUES IDENTIFIED:\n" + "\n".join(f"- {err}" for err in all_errors) + "\n\n"
                "Generate the corrected HTML. Output ONLY the updated HTML. Do not include markdown codeblocks."
            )
            messages.append(HumanMessage(content=feedback_msg))
            
    return current_html

def edit_html_with_reflection(doc_id: str, current_html: str, message: str, max_attempts: int = 2) -> str:
    llm = get_llm(max_tokens=8192)
    system_prompt = "You are an expert HTML document editor. Modify the HTML based on the user's request. Keep existing styling intact. Return ONLY the complete updated HTML code."
    user_prompt = f"CURRENT HTML DOCUMENT:\n{current_html}\n\nREQUESTED CHANGE: {message}\n\nOUTPUT ONLY THE UPDATED HTML CODE."
    
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    
    updated_html = current_html
    for attempt in range(1, max_attempts + 1):
        print(f"🔄 Chat Reflection loop: Attempt {attempt} for doc {doc_id}")
        try:
            response = llm.invoke(messages)
            updated_html = clean_html_output(response.content)
        except Exception as e:
            log_anomaly(doc_id, "unknown", "OCR_SERVICE_ERROR", f"LLM Chat edit failed: {str(e)}")
            return current_html
            
        syntax_checker = HTMLSyntaxChecker()
        syntax_errors = syntax_checker.check(updated_html)
        
        if not syntax_errors:
            break
        else:
            error_summary = "; ".join(syntax_errors)
            log_anomaly(doc_id, "unknown", "HTML_SYNTAX_ERROR", f"Chat Edit attempt {attempt} invalid syntax: {error_summary[:300]}")
            
            if attempt == max_attempts:
                break
                
            messages.append(HumanMessage(content=f"Attempt {attempt} HTML output:\n{updated_html}"))
            feedback = (
                f"The HTML output has syntax errors. Please correct them.\n"
                "SYNTAX ERRORS:\n" + "\n".join(f"- {err}" for err in syntax_errors) + "\n\n"
                "Output ONLY the corrected HTML code."
            )
            messages.append(HumanMessage(content=feedback))
            
    return updated_html

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...), user_id: str = Depends(get_user_id)):
    print(f"\n📥 FILE UPLOAD STARTED: {file.filename} by {user_id}")
    doc_id = str(uuid.uuid4())
    filename = file.filename
    content_type = file.content_type
    
    try:
        file_content = await file.read()
        original_content = file_content
        
        # 1. Upload Original File to Storage
        public_url = ""
        if supabase and user_id != "development-user-id":
            storage_path = f"{user_id}/{doc_id}_{filename}"
            try:
                supabase.storage.from_("chandra_documents").upload(
                    file=original_content,
                    path=storage_path,
                    file_options={"content-type": content_type}
                )
                public_url = supabase.storage.from_("chandra_documents").get_public_url(storage_path)
            except Exception as e:
                print(f"⚠️ Storage upload failed: {e}")

        # 2. PDF Conversion & Image Extraction
        is_docx = False
        generated_text = ""
        images_bytes = []
        
        if content_type == "application/pdf" or filename.lower().endswith('.pdf'):
            if not PDF_SUPPORT:
                log_anomaly(doc_id, filename, "PDF_CONVERSION_ERROR", "PDF support missing on server.")
                raise HTTPException(400, detail="PDF support missing on server.")
            pdf_extracted_texts = []
            try:
                if HAS_PYMUPDF:
                    doc = fitz.open(stream=file_content, filetype="pdf")
                    for page in doc:
                        pix = page.get_pixmap(dpi=150)
                        images_bytes.append(pix.tobytes("jpeg"))
                        txt = page.get_text("text").strip()
                        if txt:
                            pdf_extracted_texts.append(txt)
                else:
                    pdf_pages = convert_from_bytes(file_content, dpi=150, fmt='jpeg')
                    for idx, page in enumerate(pdf_pages):
                        img_byte_arr = io.BytesIO()
                        page.save(img_byte_arr, format='JPEG', quality=85)
                        images_bytes.append(img_byte_arr.getvalue())
                print(f"Converted PDF to {len(images_bytes)} page images.")
            except Exception as e:
                log_anomaly(doc_id, filename, "PDF_CONVERSION_ERROR", f"PDF Conversion Failed: {str(e)}")
                raise HTTPException(400, detail=f"PDF Conversion Failed: {str(e)}")
        
        elif content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or filename.lower().endswith('.docx'):
            is_docx = True
            try:
                from docx import Document
                doc = Document(io.BytesIO(file_content))
                full_text = [para.text for para in doc.paragraphs if para.text.strip()]
                generated_text = "\n\n".join(full_text)
            except Exception as e:
                log_anomaly(doc_id, filename, "PDF_CONVERSION_ERROR", f"DOCX Read Failed: {str(e)}")
                raise HTTPException(400, detail=f"DOCX Read Failed: {str(e)}")
        
        else:
            # It's an image
            images_bytes = [file_content]

        # 3. Local Page Image Caching
        if images_bytes:
            cache_dir = os.path.join(os.path.dirname(__file__), "cache", doc_id)
            os.makedirs(cache_dir, exist_ok=True)
            for idx, img_bytes in enumerate(images_bytes):
                page_path = os.path.join(cache_dir, f"page_{idx}.jpg")
                with open(page_path, "wb") as f:
                    f.write(img_bytes)
            print(f"Cached {len(images_bytes)} page images locally.")

        # 4. OCR Service Loop with PyMuPDF direct text and Vision fallback
        ocr_texts = []
        if not is_docx and images_bytes:
            for idx, img_bytes in enumerate(images_bytes):
                page_name = f"page_{idx}.jpg"
                page_ocr_success = False
                
                # Try external OCR service first with 5s timeout
                try:
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        response = await client.post(
                            CHANDRA_OCR_URL,
                            files={'file': (page_name, img_bytes, "image/jpeg")},
                            params={"task_prompt": "<OCR>"}
                        )
                        if response.status_code == 200:
                            result = response.json()
                            text = result.get("result", {}).get("<OCR>", "")
                            if not text and isinstance(result.get("result"), str):
                                text = result["result"]
                            if text:
                                ocr_texts.append(f"--- Page {idx+1} ---\n{text}")
                                page_ocr_success = True
                except Exception as e:
                    print(f"⚠️ External OCR service unavailable/timed out for page {idx+1}: {e}")
                    log_anomaly(doc_id, filename, "OCR_SERVICE_ERROR", f"External OCR failed on page {idx+1}: {str(e)}")

                if not page_ocr_success:
                    # Fallback 1: Use text extracted directly from PDF if available
                    if idx < len(pdf_extracted_texts) and pdf_extracted_texts[idx]:
                        print(f"ℹ️ Using PyMuPDF direct text for page {idx+1}")
                        ocr_texts.append(f"--- Page {idx+1} ---\n{pdf_extracted_texts[idx]}")
                    else:
                        # Fallback 2: Vision LLM will read the image directly (don't inject failure strings)
                        print(f"ℹ️ Relying on Vision LLM for page {idx+1}")
                        ocr_texts.append("")

            generated_text = "\n\n".join([t for t in ocr_texts if t])

        # 5. HTML Generation with Reflection Loop
        formatted_html = ""
        try:
            formatted_html = generate_html_with_reflection(
                doc_id=doc_id,
                filename=filename,
                ocr_text=generated_text,
                image_bytes_list=images_bytes,
                is_docx=is_docx,
                max_attempts=3
            )
            if not ('<' in formatted_html and '>' in formatted_html):
                formatted_html = create_fallback_html(generated_text, "Extracted Document")
        except Exception as e:
            log_anomaly(doc_id, filename, "LLM_VALIDATION_ERROR", f"HTML generation failed: {str(e)}")
            formatted_html = create_fallback_html(generated_text, "Extracted Document")

        # 6. Save to Supabase DB or Local Dev Store
        if supabase and user_id != "development-user-id":
            doc_data = {
                "id": doc_id,
                "user_id": user_id,
                "filename": filename,
                "original_file_url": public_url,
                "ocr_text": generated_text,
                "generated_html": formatted_html
            }
            res = supabase.table("documents").insert(doc_data).execute()
            if res.data:
                doc_id = res.data[0]['id']
        else:
            global dev_document_store
            if 'dev_document_store' not in globals():
                dev_document_store = {}
            dev_document_store[doc_id] = {
                "generated_html": formatted_html,
                "page_count": len(images_bytes) if not is_docx else 0,
                "filename": filename
            }
            
        print(f"✅ UPLOAD COMPLETE. Doc ID: {doc_id}")
        return {
            "document_id": doc_id,
            "filename": filename,
            "generated_html": formatted_html,
            "generated_text": generated_text,
            "page_count": len(images_bytes) if not is_docx else 0,
            "message": "File processed successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        log_anomaly(doc_id, filename, "PDF_CONVERSION_ERROR", f"General upload/processing error: {str(e)}")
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
                entry = dev_document_store[request.document_id]
                if isinstance(entry, dict):
                    context_content = entry.get("generated_html")
                else:
                    context_content = entry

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

    # 3. LLM Request with Reflection
    try:
        ai_reply = edit_html_with_reflection(
            doc_id=request.document_id,
            current_html=context_content,
            message=request.message,
            max_attempts=2
        )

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
                entry = dev_document_store[request.document_id]
                if isinstance(entry, dict):
                    entry["generated_html"] = ai_reply
                else:
                    dev_document_store[request.document_id] = ai_reply

        return {"response": "Document updated successfully", "updated_content": ai_reply}

    except Exception as e:
        print(f"❌ Chat error: {e}")
        raise HTTPException(500, detail=f"AI Chat Error: {str(e)}")

def get_cached_page_count(doc_id: str) -> int:
    cache_dir = os.path.join(os.path.dirname(__file__), "cache", doc_id)
    if os.path.exists(cache_dir):
        return len([f for f in os.listdir(cache_dir) if f.startswith("page_") and f.endswith(".jpg")])
    return 0

@app.get("/api/documents/{doc_id}/page/{page_num}")
async def get_document_page(doc_id: str, page_num: int):
    cache_path = os.path.join(os.path.dirname(__file__), "cache", doc_id, f"page_{page_num}.jpg")
    if not os.path.exists(cache_path):
        raise HTTPException(status_code=404, detail="Page not found")
    return FileResponse(cache_path, media_type="image/jpeg")

@app.get("/api/documents/{doc_id}/anomalies")
async def get_document_anomalies(doc_id: str):
    anomalies = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        log_entry = json.loads(line)
                        if log_entry.get("doc_id") == doc_id:
                            anomalies.append(log_entry)
        except Exception as e:
            print(f"Error reading logs: {e}")
    return {"anomalies": anomalies}

@app.get("/api/anomalies")
async def get_all_anomalies():
    anomalies = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        anomalies.append(json.loads(line))
        except Exception as e:
            print(f"Error reading logs: {e}")
    return {"anomalies": anomalies}

@app.get("/api/documents")
async def list_documents(user_id: str = Depends(get_user_id)):
    if supabase and user_id != "development-user-id":
        res = supabase.table("documents").select("id, filename, created_at").eq("user_id", user_id).order("created_at", desc=True).execute()
        return {"documents": res.data}
    
    # Guest mode doc listing
    docs = []
    if 'dev_document_store' in globals():
        for doc_id, entry in dev_document_store.items():
            filename = entry.get("filename", "document.jpg") if isinstance(entry, dict) else "document.jpg"
            docs.append({
                "id": doc_id,
                "filename": filename,
                "created_at": datetime.utcnow().isoformat() + "Z"
            })
    return {"documents": docs}

@app.get("/api/documents/{doc_id}")
async def get_document(doc_id: str, user_id: str = Depends(get_user_id)):
    if supabase and user_id != "development-user-id":
        res = supabase.table("documents").select("*").eq("id", doc_id).eq("user_id", user_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Not found")
        
        chats_res = supabase.table("chat_messages").select("*").eq("document_id", doc_id).order("created_at").execute()
        
        data = res.data[0]
        data['chat_history'] = chats_res.data
        data['page_count'] = get_cached_page_count(doc_id)
        return data
    
    if 'dev_document_store' in globals() and doc_id in dev_document_store:
        entry = dev_document_store[doc_id]
        if isinstance(entry, dict):
            page_count = get_cached_page_count(doc_id)
            return {
                "id": doc_id,
                "generated_html": entry.get("generated_html"),
                "filename": entry.get("filename"),
                "page_count": page_count,
                "chat_history": []
            }
        else:
            return {"id": doc_id, "generated_html": entry, "chat_history": [], "page_count": 0}
        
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