# Chandra Bot - Technical Report

## 1. Project Overview
Chandra Bot is an AI-powered document processing and editing application. It allows users to upload documents (Images/PDFs), extracts text using OCR, and enables users to edit the content via a chat interface. The system automatically formats raw OCR text into professional HTML documents and provides a live preview of changes.

## 2. Architecture
The application follows a modern client-server architecture:
- **Frontend**: Single Page Application (SPA) built with React and Vite.
- **Backend**: REST API built with FastAPI (Python).
- **AI/ML Layer**: Integrates with external OCR services (Florence-2) and LLMs (via OpenRouter/LangChain) for text processing.

## 3. Tech Stack & Tools

### Frontend
- **Framework**: React (v18)
- **Build Tool**: Vite
- **Styling**: Tailwind CSS (for utility-first styling)
- **Icons**: Lucide React (vector icons)
- **State Management**: React `useState` (Local state)
- **HTTP Client**: Native `fetch` API

### Backend
- **Framework**: FastAPI
- **Server**: Uvicorn
- **AI Orchestration**: LangChain (for managing LLM interactions)
- **LLM Provider**: OpenRouter (accessing models like GPT-OSS)
- **OCR Integration**: HTTPX (async requests to external Chandra OCR service)
- **PDF Processing**: `pdf2image` (converts PDFs to images for OCR)
- **Environment Management**: `python-dotenv`

## 4. Key Features & Components

### 4.1 Landing Page (`LandingPage.jsx`)
- **Purpose**: First point of entry for users.
- **Design**: Cloned from a reference design using Tailwind CSS.
- **Features**:
    - Hero section with "Campus/Business" toggle.
    - Feature cards with vector icons.
    - Workflow visualization.
    - "Integrate Now" CTA to enter the main app.

### 4.2 Main Application (`App.jsx`)
- **Layout**: Three-pane interface (Chat, Upload Viewer, Generated Preview).
- **State Management**: Handles file uploads, OCR results, and chat history.

### 4.3 Chat Interface (`ChatPanel.jsx`)
- **Functionality**:
    - Users can send natural language requests (e.g., "Change DOB to...").
    - Communicates with the backend `/api/chat` endpoint.
    - Updates the "Generated Document" in real-time based on AI responses.

### 4.4 Document Viewer (`DocumentViewer.jsx`)
- **Functionality**:
    - Drag-and-drop file upload.
    - Previews uploaded images.
    - Handles PDF uploads (preview pending).

### 4.5 Live HTML Preview (`HtmlViewer.jsx`)
- **Functionality**:
    - Renders the AI-generated HTML content safely using `dangerouslySetInnerHTML`.
    - Provides a visual representation of the edited document (ID cards, letters, etc.).

### 4.6 Backend Logic (`main.py`)
- **`/api/upload`**:
    - Accepts files, converts PDFs to images.
    - Sends images to the Chandra OCR service.
    - **Auto-Format**: Uses an LLM to immediately convert raw OCR text into structured HTML.
- **`/api/chat`**:
    - Maintains context of the current document.
    - Uses a specialized system prompt to instruct the LLM to edit HTML while preserving data accuracy.
    - Enforces visual styles (white background, professional fonts).

## 5. External Integrations
- **Chandra OCR Service**: Hosted on a VM (`http://34.27.210.23:8001`), uses Florence-2 model for text extraction.
- **OpenRouter**: Provides access to LLMs for text formatting and editing.

## 6. Future Improvements
- **Real-time Image Editing**: Currently, the system edits an HTML recreation. Future work could involve using bounding box data from OCR to overlay text on the original image.
- **Database**: Replace in-memory `DOCUMENT_STORE` with a persistent database (Redis/PostgreSQL).
- **Authentication**: Add user login/signup.
