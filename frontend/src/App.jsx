import React, { useState, useEffect } from 'react';
import { ChatPanel } from './components/ChatPanel';
import { DocumentViewer } from './components/DocumentViewer';
import { HtmlViewer } from './components/HtmlViewer';
import { Upload, FileText, Code, MessageSquare, LogOut, Activity, CheckCircle } from 'lucide-react';
import { LandingPage } from './components/LandingPage';
import { Auth } from './components/Auth';
import { supabase } from './supabaseClient';

const DEFAULT_SESSION = {
    access_token: 'local-dev-token',
    user: { email: 'guest@chandra.bot', id: 'development-user-id' }
};

function App() {
    const [session, setSession] = useState(DEFAULT_SESSION);
    const [showLanding, setShowLanding] = useState(false);
    
    const [documents, setDocuments] = useState([]);
    const [activeDocumentId, setActiveDocumentId] = useState(null);
    
    const [uploadedFile, setUploadedFile] = useState(null);
    const [ocrResult, setOcrResult] = useState(null);
    const [pageCount, setPageCount] = useState(0);
    const [anomalies, setAnomalies] = useState([]);
    const [activeTab, setActiveTab] = useState('preview');
    
    const [chatMessages, setChatMessages] = useState([
        { role: 'system', content: 'Hello! Upload a document to get started.' }
    ]);
    
    useEffect(() => {
        fetchDocuments(DEFAULT_SESSION.access_token);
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

    const fetchAnomalies = async (docId, token) => {
        try {
            const res = await fetch(`http://localhost:8002/api/documents/${docId}/anomalies`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setAnomalies(data.anomalies || []);
            }
        } catch (e) {
            console.error("Error fetching anomalies", e);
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
                setUploadedFile({ name: data.filename, id: docId });
                setOcrResult(data.generated_html);
                setPageCount(data.page_count || 0);
                
                if (data.chat_history && data.chat_history.length > 0) {
                    setChatMessages(data.chat_history);
                } else {
                    setChatMessages([{ role: 'system', content: `Loaded ${data.filename}` }]);
                }
                
                fetchAnomalies(docId, session.access_token);
            }
        } catch (e) {
            console.error("Error loading document", e);
        }
    };

    const handleFileUpload = async (file) => {
        setUploadedFile(file);
        setChatMessages([{ role: 'system', content: `Processing ${file.name}...` }]);
        setAnomalies([]);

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
            setOcrResult(data.generated_html || data.generated_text);
            setActiveDocumentId(data.document_id);
            setPageCount(data.page_count || 0);
            setUploadedFile(prev => ({ ...prev, id: data.document_id }));
            setChatMessages([{ role: 'system', content: 'OCR complete! You can now chat about the document.' }]);
            fetchDocuments(session.access_token);
            fetchAnomalies(data.document_id, session.access_token);
        } catch (error) {
            console.error(error);
            setChatMessages([{ role: 'system', content: `Error: ${error.message}` }]);
        }
    };

    const handleReset = () => {
        setUploadedFile(null);
        setOcrResult(null);
        setActiveDocumentId(null);
        setPageCount(0);
        setAnomalies([]);
        setChatMessages([{ role: 'system', content: 'Hello! Upload a document to get started.' }]);
    };
    
    const handleChatUpdate = async (newHtml) => {
        setOcrResult(newHtml);
        if (activeDocumentId) {
            fetchAnomalies(activeDocumentId, session.access_token);
        }
    };

    const handleSignOut = async () => {
        try {
            await supabase.auth.signOut();
        } catch (e) {
            console.error("Sign out error", e);
        }
        setSession(null);
    };

    if (showLanding) {
        return <LandingPage onStart={() => setShowLanding(false)} />;
    }

    return (
        <div className="flex h-screen bg-gray-900 text-white overflow-hidden font-sans">
            <div className="w-64 bg-gray-800 flex flex-col border-r border-gray-700">
                <div className="p-4 border-b border-gray-700 flex justify-between items-center">
                    <h1 className="font-bold text-lg text-white flex items-center gap-2">
                        <FileText size={20} className="text-blue-500" /> Chandra OCR
                    </h1>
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

            <div className="flex-1 flex overflow-x-auto overflow-y-hidden">
                <div className="w-1/4 min-w-[260px] max-w-[360px] border-r border-gray-700 flex flex-col bg-gray-900 relative">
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

                <div className="w-1/4 min-w-[260px] max-w-[360px] border-r border-gray-700 flex flex-col bg-gray-800">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center gap-2 shadow-sm z-10">
                        <Upload size={18} className="text-green-400" /> Ingestion Stream
                    </div>
                    <DocumentViewer 
                        file={uploadedFile} 
                        onUpload={handleFileUpload} 
                        activeDocumentId={activeDocumentId} 
                        pageCount={pageCount} 
                    />
                </div>

                <div className="flex-1 min-w-[400px] flex flex-col bg-gray-900">
                    <div className="border-b border-gray-700 font-semibold flex items-center justify-between shadow-sm z-10 px-2 h-[57px]">
                        <div className="flex">
                            <button
                                onClick={() => setActiveTab('preview')}
                                className={`px-4 py-4 text-sm font-semibold flex items-center gap-2 border-b-2 transition-all ${activeTab === 'preview' ? 'border-purple-500 text-purple-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                            >
                                <Code size={16} /> Live Preview
                            </button>
                            <button
                                onClick={() => setActiveTab('diagnostics')}
                                className={`px-4 py-4 text-sm font-semibold flex items-center gap-2 border-b-2 transition-all ${activeTab === 'diagnostics' ? 'border-amber-500 text-amber-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                            >
                                <Activity size={16} /> Failure Diagnosis {anomalies.length > 0 && (
                                    <span className="px-1.5 py-0.5 bg-amber-500/20 text-amber-400 text-xs rounded-full border border-amber-500/30 animate-pulse">{anomalies.length}</span>
                                )}
                            </button>
                        </div>
                    </div>
                    
                    {activeTab === 'preview' ? (
                        <HtmlViewer content={ocrResult} />
                    ) : (
                        <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gray-950/40">
                            <div className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">Failure Pattern Diagnosis</div>
                            {anomalies.map((anom, idx) => (
                                <div key={idx} className="p-3.5 bg-gray-900/60 rounded-xl border border-gray-800 backdrop-blur-sm flex flex-col gap-2 transition-all hover:border-gray-700">
                                    <div className="flex justify-between items-start">
                                        <span className={`text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full ${
                                            anom.anomaly_type === 'REFLECTION_MAX_ATTEMPTS' || anom.anomaly_type === 'PDF_CONVERSION_ERROR' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                                            anom.anomaly_type === 'OCR_SERVICE_ERROR' ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20' :
                                            'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                                        }`}>
                                            {anom.anomaly_type.replace(/_/g, ' ')}
                                        </span>
                                        <span className="text-[10px] text-gray-500">{new Date(anom.timestamp).toLocaleTimeString()}</span>
                                    </div>
                                    <p className="text-xs font-medium text-gray-200 leading-relaxed">{anom.message}</p>
                                    {anom.details && (
                                        <div className="text-[10px] bg-gray-950/80 p-2 rounded-lg font-mono text-gray-400 break-words leading-normal max-h-32 overflow-y-auto">
                                            {anom.details}
                                        </div>
                                    )}
                                </div>
                            ))}
                            {anomalies.length === 0 && (
                                <div className="h-full flex flex-col items-center justify-center text-center p-8 m-auto">
                                    <div className="p-3 bg-green-500/10 text-green-400 rounded-full border border-green-500/20 mb-3 shadow-lg shadow-green-500/5 font-semibold">
                                        <CheckCircle size={24} />
                                    </div>
                                    <p className="text-sm font-semibold text-gray-300">System Healthy</p>
                                    <p className="text-xs text-gray-500 mt-1">No parsing anomalies or validation warnings detected for this session.</p>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export default App;
