import React, { useState } from 'react';
import { UploadCloud, ChevronLeft, ChevronRight, FileText } from 'lucide-react';

export function DocumentViewer({ file, onUpload, activeDocumentId, pageCount }) {
    const [currentPage, setCurrentPage] = useState(0);

    // Reset page when activeDocumentId changes
    React.useEffect(() => {
        setCurrentPage(0);
    }, [activeDocumentId]);

    const handleDrop = (e) => {
        e.preventDefault();
        const droppedFile = e.dataTransfer.files[0];
        if (droppedFile) onUpload(droppedFile);
    };

    const handlePrev = () => {
        setCurrentPage(prev => Math.max(0, prev - 1));
    };

    const handleNext = () => {
        setCurrentPage(prev => Math.min(pageCount - 1, prev + 1));
    };

    return (
        <div
            className="flex-1 flex flex-col items-center justify-between p-6 relative bg-gray-800/30 overflow-hidden"
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
        >
            {activeDocumentId ? (
                <div className="w-full h-full flex flex-col items-center justify-between bg-gray-900/60 rounded-xl overflow-hidden border border-gray-700 backdrop-blur-md shadow-2xl p-4">
                    <div className="w-full flex justify-between items-center px-2 pb-2 border-b border-gray-800 text-xs text-gray-400 font-medium">
                        <span className="truncate max-w-[200px]" title={file?.name}>{file?.name}</span>
                        {pageCount > 0 && (
                            <span>Page {currentPage + 1} of {pageCount}</span>
                        )}
                    </div>
                    
                    <div className="flex-1 w-full flex items-center justify-center overflow-hidden p-4 relative group">
                        {pageCount > 0 ? (
                            <img
                                src={`http://localhost:8002/api/documents/${activeDocumentId}/page/${currentPage}`}
                                alt={`Page ${currentPage + 1}`}
                                className="max-w-full max-h-[70vh] object-contain rounded border border-gray-800 shadow-lg transition-transform duration-200"
                            />
                        ) : (
                            <div className="text-center p-8 flex flex-col items-center gap-4">
                                <FileText size={64} className="text-blue-500 animate-pulse" />
                                <div className="space-y-1">
                                    <p className="text-lg font-semibold text-gray-200">Text-Based Document</p>
                                    <p className="text-sm text-gray-400">Content extracted directly without layout page previews.</p>
                                </div>
                            </div>
                        )}
                    </div>

                    {pageCount > 1 && (
                        <div className="w-full flex items-center justify-center gap-6 pt-3 border-t border-gray-800">
                            <button
                                onClick={handlePrev}
                                disabled={currentPage === 0}
                                className="p-2 bg-gray-800 hover:bg-gray-700 text-gray-200 rounded-lg transition-all border border-gray-700 disabled:opacity-30 disabled:hover:bg-gray-800"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <span className="text-sm font-semibold text-gray-300">
                                {currentPage + 1} / {pageCount}
                            </span>
                            <button
                                onClick={handleNext}
                                disabled={currentPage === pageCount - 1}
                                className="p-2 bg-gray-800 hover:bg-gray-700 text-gray-200 rounded-lg transition-all border border-gray-700 disabled:opacity-30 disabled:hover:bg-gray-800"
                            >
                                <ChevronRight size={20} />
                            </button>
                        </div>
                    )}
                </div>
            ) : file ? (
                <div className="w-full h-full flex flex-col items-center justify-center bg-gray-900/60 rounded-xl border border-gray-700 backdrop-blur-md shadow-2xl p-4">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mb-4"></div>
                    <p className="text-lg font-semibold text-gray-300">Processing {file.name}...</p>
                    <p className="text-sm text-gray-500 mt-2">Converting pages, running OCR, and generating layout...</p>
                </div>
            ) : (
                <div className="m-auto text-center p-12 border-2 border-dashed border-gray-700 hover:border-gray-500 rounded-2xl transition-all duration-300 bg-gray-900/40 hover:bg-gray-900/60 shadow-inner max-w-sm">
                    <UploadCloud size={56} className="mx-auto mb-5 text-blue-500 animate-bounce" />
                    <p className="text-lg font-semibold text-gray-200">Ingest Document Stream</p>
                    <p className="text-sm text-gray-500 mt-2 leading-relaxed">Drag & Drop any PDF, image, or DOCX file to start OCR parsing</p>
                    <div className="mt-6 flex justify-center">
                        <label className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 active:scale-95 text-white font-semibold text-sm rounded-lg cursor-pointer transition-all shadow-lg shadow-blue-500/20 border border-blue-400/20">
                            Browse Files
                            <input
                                type="file"
                                className="hidden"
                                onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
                                accept="image/*,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            />
                        </label>
                    </div>
                </div>
            )}
        </div>
    );
}
