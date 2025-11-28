import React from 'react';

export function HtmlViewer({ content }) {
    return (
        <div className="flex-1 flex flex-col h-full">
            <div className="flex-1 overflow-auto p-4 bg-gray-950 text-gray-300 font-mono text-sm">
                {content ? (
                    <div
                        className="w-full h-full bg-white text-black p-4 rounded shadow-lg overflow-auto"
                        dangerouslySetInnerHTML={{ __html: content }}
                    />
                ) : (
                    <div className="h-full flex items-center justify-center text-gray-500 italic">
                        No content generated yet.
                    </div>
                )}
            </div>
        </div>
    );
}
