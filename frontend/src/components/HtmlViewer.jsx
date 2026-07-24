import React, { useState } from 'react';
import { Maximize2, Minimize2, ZoomIn, ZoomOut, RotateCcw } from 'lucide-react';

export function HtmlViewer({ content }) {
    const [zoom, setZoom] = useState(100);
    const [isFullscreen, setIsFullscreen] = useState(false);

    if (!content) {
        return (
            <div className="h-full flex items-center justify-center text-gray-500 italic bg-gray-950 p-4">
                No content generated yet. Upload a document to start.
            </div>
        );
    }

    return (
        <div className={`flex-1 flex flex-col h-full bg-gray-950 ${isFullscreen ? 'fixed inset-0 z-50 p-4 bg-gray-950' : 'relative'}`}>
            <div className="flex items-center justify-between px-3 py-2 bg-gray-900 border-b border-gray-800 text-xs text-gray-400 select-none">
                <div className="flex items-center gap-2">
                    <button 
                        onClick={() => setZoom(z => Math.max(50, z - 10))}
                        className="p-1.5 hover:bg-gray-800 rounded hover:text-white transition-colors"
                        title="Zoom Out"
                    >
                        <ZoomOut size={14} />
                    </button>
                    <span className="font-mono text-[11px] w-12 text-center text-gray-300">{zoom}%</span>
                    <button 
                        onClick={() => setZoom(z => Math.min(200, z + 10))}
                        className="p-1.5 hover:bg-gray-800 rounded hover:text-white transition-colors"
                        title="Zoom In"
                    >
                        <ZoomIn size={14} />
                    </button>
                    <button 
                        onClick={() => setZoom(100)}
                        className="p-1.5 hover:bg-gray-800 rounded hover:text-white transition-colors ml-1"
                        title="Reset Zoom"
                    >
                        <RotateCcw size={14} />
                    </button>
                </div>
                <button
                    onClick={() => setIsFullscreen(!isFullscreen)}
                    className="flex items-center gap-1.5 px-2.5 py-1 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 border border-purple-500/30 rounded-md transition-all text-xs font-medium"
                >
                    {isFullscreen ? <Minimize2 size={13} /> : <Maximize2 size={13} />}
                    <span>{isFullscreen ? 'Exit Fullscreen' : 'Expand Preview'}</span>
                </button>
            </div>
            
            <div className="flex-1 overflow-auto p-2 bg-gray-950 flex justify-center items-start">
                <div 
                    className="w-full h-full bg-white rounded shadow-xl overflow-hidden transition-all origin-top"
                    style={{ 
                        transform: zoom !== 100 ? `scale(${zoom / 100})` : 'none', 
                        transformOrigin: 'top center',
                        height: zoom > 100 ? `${100 * (zoom / 100)}%` : '100%'
                    }}
                >
                    <iframe
                        title="Document Live Preview"
                        srcDoc={content}
                        className="w-full h-full border-0 bg-white"
                        sandbox="allow-same-origin allow-scripts"
                    />
                </div>
            </div>
        </div>
    );
}
