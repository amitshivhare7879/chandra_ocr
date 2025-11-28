import React, { useState } from 'react';
import { ChatPanel } from './components/ChatPanel';
import { DocumentViewer } from './components/DocumentViewer';
import { HtmlViewer } from './components/HtmlViewer';
import { Upload, FileText, Code, MessageSquare } from 'lucide-react';

function App() {
    const [uploadedFile, setUploadedFile] = useState(null);
    const [ocrResult, setOcrResult] = useState(null);
    const [chatMessages, setChatMessages] = useState([
        { role: 'system', content: 'Hello! Upload a document to get started.' }
    ]);

    const handleFileUpload = async (file) => {
        setUploadedFile(file);
        // Add a temporary message
        setChatMessages(prev => [...prev, { role: 'system', content: `Processing ${file.name}...` }]);

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('http://localhost:8002/api/upload', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || 'Upload failed');
            }

            const data = await response.json();
            setOcrResult(data.generated_text);
            setChatMessages(prev => [...prev, { role: 'system', content: 'OCR complete! You can now chat about the document.' }]);
        } catch (error) {
            console.error(error);
            setChatMessages(prev => [...prev, { role: 'system', content: `Error: ${error.message}` }]);
        }
    };

    return (
        <div className="flex h-screen bg-gray-900 text-white overflow-hidden font-sans">
            {/* Sidebar / Navigation (Optional, keeping it simple for now) */}
            <div className="w-16 bg-gray-800 flex flex-col items-center py-4 border-r border-gray-700">
                <div className="p-2 bg-blue-600 rounded-lg mb-4">
                    <FileText size={24} />
                </div>
                <div className="flex-1 space-y-4">
                    <button className="p-2 hover:bg-gray-700 rounded-lg text-gray-400 hover:text-white"><MessageSquare size={20} /></button>
                    <button className="p-2 hover:bg-gray-700 rounded-lg text-gray-400 hover:text-white"><Upload size={20} /></button>
                    <button className="p-2 hover:bg-gray-700 rounded-lg text-gray-400 hover:text-white"><Code size={20} /></button>
                </div>
            </div>

            {/* Main Content - 3 Panes */}
            <div className="flex-1 flex overflow-hidden">

                {/* Pane 1: Chat */}
                <div className="w-1/3 border-r border-gray-700 flex flex-col bg-gray-900">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center gap-2">
                        <MessageSquare size={18} className="text-blue-400" /> AI Chat
                    </div>
                    <ChatPanel messages={chatMessages} setMessages={setChatMessages} onHtmlUpdate={setOcrResult} filename={uploadedFile?.name} />
                </div>

                {/* Pane 2: Document Viewer */}
                <div className="w-1/3 border-r border-gray-700 flex flex-col bg-gray-800">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center gap-2">
                        <Upload size={18} className="text-green-400" /> Uploaded Document
                    </div>
                    <DocumentViewer file={uploadedFile} onUpload={handleFileUpload} />
                </div>

                {/* Pane 3: HTML/Code Viewer */}
                <div className="w-1/3 flex flex-col bg-gray-900">
                    <div className="p-4 border-b border-gray-700 font-semibold flex items-center gap-2">
                        <Code size={18} className="text-purple-400" /> Generated Document
                    </div>
                    <HtmlViewer content={ocrResult} />
                </div>

            </div>
        </div>
    );
}

export default App;
