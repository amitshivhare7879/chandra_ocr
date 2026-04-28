# Chandra OCR Bot

Chandra OCR Bot is a full-stack, AI-powered document processing and editing application. It allows users to upload documents (PDFs, Images, DOCX), extracts text using advanced OCR, recreates the document precisely as an editable HTML format via LLMs, and lets users naturally edit the document through a chat interface.

## Tech Stack
- **Frontend**: React, Vite, Tailwind CSS, `@supabase/supabase-js`
- **Backend**: Python, FastAPI, Langchain, OpenRouter, Supabase
- **OCR Engine**: Florence-2 (External service)
- **Database/Auth**: Supabase (PostgreSQL, Storage, Auth)

## Setup Instructions

### 1. Supabase Setup
This project requires a [Supabase](https://supabase.com) project for Authentication, PostgreSQL Database, and Object Storage.
1. Create a new Supabase project.
2. Go to the **SQL Editor** in Supabase and run the commands found in `supabase_schema.sql` to create your tables and storage buckets.
3. Obtain your **Project URL** and **Anon Key** from the Supabase Project Settings (API).

### 2. Backend Setup
1. Open a terminal and navigate to the `backend` directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure Environment Variables:
   Open or create `backend/.env` and add:
   ```env
   OPENROUTER_API_KEY=your_openrouter_api_key
   OPENROUTER_MODEL=anthropic/claude-3-5-sonnet-20241022
   SUPABASE_URL=your_supabase_project_url
   SUPABASE_KEY=your_supabase_anon_or_service_key
   ```
5. Run the FastAPI Server:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8002 --reload
   ```

### 3. Frontend Setup
1. Open a new terminal and navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Configure Environment Variables:
   Open or create `frontend/.env` and add:
   ```env
   VITE_SUPABASE_URL=your_supabase_project_url
   VITE_SUPABASE_KEY=your_supabase_anon_key
   ```
4. Run the Vite Development Server:
   ```bash
   npm run dev
   ```

## Usage
1. Open your browser to `http://localhost:5173`.
2. Sign up for a new account on the Auth screen.
3. Upload a document (PDF, PNG, JPG, or DOCX).
4. Wait for the OCR to extract the text and the LLM to format it into HTML.
5. Use the chat pane to request edits (e.g., "Change the date to January 1, 2025").
6. The updated document is saved automatically to your workspace.
