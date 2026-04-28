import React, { useState, useEffect } from 'react';
import { ChatPanel } from './components/ChatPanel';
import { DocumentViewer } from './components/DocumentViewer';
import { HtmlViewer } from './components/HtmlViewer';
import { Upload, FileText, Code, MessageSquare, LogOut } from 'lucide-react';
import { LandingPage } from './components/LandingPage';
import { Auth } from './components/Auth';
import { supabase } from './supabaseClient';

function App() {
    const [session, setSession] = useState(null);
    const [showLanding, setShowLanding] = useState(true);
    
    const [documents, setDocuments] = useState([]);
    const [activeDocumentId, setActiveDocumentId] = useState(null);
    
    const [uploadedFile, setUploadedFile] = useState(null);
    const [ocrResult, setOcrResult] = useState(null);
    const [chatMessages, setChatMessages] = useState([
        { role: 'system', content: 'Hello! Upload a document to get started.' }
    ]);
    
    useEffect(() => {
        supabase.auth.getSession().then(({ data: { session } }) => {
            setSession(session);
            if (session) fetchDocuments(session.access_token);
        });

        const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
            setSession(session);
            if (session) fetchDocuments(session.access_token);
        });

        return () => subscription.unsubscribe();
    }, []);

    const fetchDocuments = async (token) => {
        try {
            const res = await fetch('http://localhost:8002/api/documents', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setDocuments(data.documents);
            }
        } catch (e) {
            console.error("Error fetching docs", e);
        }
    };

    const loadDocument = async (docId) => {
        try {
            const res = await fetch(`http://localhost:8002/api/documents/${docId}`, {
                headers: { 'Authorization': `Bearer ${session.access_token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setActiveDocumentId(docId);
                setUploadedFile({ name: data.filename });
                setOcrResult(data.generated_html);
                
                if (data.chat_history && data.chat_history.length > 0) {
                    setChatMessages(data.chat_history);
                } else {
                    setChatMessages([{ role: 'system', content: `Loaded ${data.filename}` }]);
                }
            }
        } catch (e) {
            console.error("Error loading document", e);
        }
    };

    const handleFileUpload = async (file) => {
        setUploadedFile(file);
        setChatMessages([{ role: 'system', content: `Processing ${file.name}...` }]);

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('http://localhost:8002/api/upload', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${session.access_token}`
                },
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || 'Upload failed');
            }

            const data = await response.json();
            setOcrResult(data.generated_text);
            setActiveDocumentId(data.document_id);
            setChatMessages([{ role: 'system', content: 'OCR complete! You can now chat about the document.' }]);
            fetchDocuments(session.access_token);
        } catch (error) {
            console.error(error);
            setChatMessages([{ role: 'system', content: `Error: ${error.message}` }]);
        }
    };

    const handleReset = () => {
        setUploadedFile(null);
        setOcrResult(null);
        setActiveDocumentId(null);
        setChatMessages([{ role: 'system', content: 'Hello! Upload a document to get started.' }]);
    };
    
    const handleChatUpdate = async (newHtml) => {
        setOcrResult(newHtml);
    };

    if (showLanding) {
        return <LandingPage onStart={() => setShowLanding(false)} />;
    }

    if (!session) {
        return <Auth onLogin={setSession} />;
    }

    return (
        <div className="flex h-screen bg-gray-900 text-white overflow-hidden font-sans">
            <div className="w-64 bg-gray-800 flex flex-col border-r border-gray-700">
                <div className="p-4 border-b border-gray-700 flex justify-between items-center">
                    <h1 className="font-bold text-lg text-white flex items-center gap-2">
                        <FileText size={20} className="text-blue-500" /> Chandra OCR
                    </h1>
                    <button onClick={() => supabase.auth.signOut()} className="text-gray-400 hover:text-white" title="Sign Out">
                        <LogOut size={18} />
                    </button>
                </div>
                
                <div className="p-4">
                    <button
                        onClick={handleReset}
                        className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white py-2 rounded-lg transition-colors shadow-lg shadow-blue-900/20 font-medium"
                    >
                        <Upload size={16} /> New Upload
                    </button>
                </div>
                
                <div className="flex-1 overflow-y-auto px-2 pb-4 space-y-1">
                    <div className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-3 px-2 mt-2">Recent Documents</div>
                    {documents.map(doc => (
                        <button
                            key={doc.id}
                            onClick={() => loadDocument(doc.id)}
                            className={`w-full text-left px-3 py-2.5 rounded-lg text-sm truncate flex items-center gap-3 transition-colors ${activeDocumentId === doc.id ? 'bg-gray-700 text-white font-medium shadow-inner' : 'text-gray-400 hover:bg-gray-700/50 hover:text-white'}`}
                        >
                            <FileText size={16} className={activeDocumentId === doc.id ? 'text-blue-400' : 'text-gray-500'} /> {doc.filename}
                        </button>
                    ))}
                    {documents.length === 0 && (
                        <div className="text-gray-500 text-sm px-3 italic text-center mt-4">No documents yet</div>
                    )}
                </div>
            </div>

            <div className="flex-1 flex overflow-hidden">
                <div className="w-1/3 border-r border-gray-700 flex flex-col bg-gray-900 relative">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center justify-between shadow-sm z-10">
                        <div className="flex items-center gap-2">
                            <MessageSquare size={18} className="text-blue-400" /> AI Chat
                        </div>
                    </div>
                    <ChatPanel 
                        messages={chatMessages} 
                        setMessages={setChatMessages} 
                        onHtmlUpdate={handleChatUpdate} 
                        documentId={activeDocumentId} 
                        token={session.access_token}
                    />
                </div>

                <div className="w-1/3 border-r border-gray-700 flex flex-col bg-gray-800">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center gap-2 shadow-sm z-10">
                        <Upload size={18} className="text-green-400" /> Document Viewer
                    </div>
                    <DocumentViewer file={uploadedFile} onUpload={handleFileUpload} />
                </div>

                <div className="w-1/3 flex flex-col bg-gray-900">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center gap-2 shadow-sm z-10">
                        <Code size={18} className="text-purple-400" /> HTML Output
                    </div>
                    <HtmlViewer content={ocrResult} />
                </div>
            </div>
        </div>
    );
}

export default App;
