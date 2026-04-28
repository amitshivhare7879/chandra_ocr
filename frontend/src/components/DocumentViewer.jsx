import React from 'react';
import { UploadCloud } from 'lucide-react';

export function DocumentViewer({ file, onUpload }) {
    const handleDrop = (e) => {
        e.preventDefault();
        const droppedFile = e.dataTransfer.files[0];
        if (droppedFile) onUpload(droppedFile);
    };

    return (
        <div
            className="flex-1 flex flex-col items-center justify-center p-4 relative"
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
        >
            {file ? (
                <div className="w-full h-full flex items-center justify-center bg-gray-900 rounded-lg overflow-hidden border border-gray-700">
                    {file.type.startsWith('image/') ? (
                        <img
                            src={URL.createObjectURL(file)}
                            alt="Uploaded"
                            className="max-w-full max-h-full object-contain"
                        />
                    ) : (
                        <div className="text-center p-4">
                            <p className="text-lg font-semibold">{file.name}</p>
                            <p className="text-sm text-gray-400">PDF preview not implemented yet.</p>
                        </div>
                    )}
                </div>
            ) : (
                <div className="text-center p-10 border-2 border-dashed border-gray-600 rounded-xl hover:border-gray-400 transition-colors">
                    <UploadCloud size={48} className="mx-auto mb-4 text-gray-500" />
                    <p className="text-lg font-medium text-gray-300">Drag & Drop your file here</p>
                    <p className="text-sm text-gray-500 mt-2">or</p>
                    <label className="mt-4 inline-block px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-md cursor-pointer transition-colors">
                        Browse Files
                        <input
                            type="file"
                            className="hidden"
                            onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
                            accept="image/*,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                        />
                    </label>
                </div>
            )}
        </div>
    );
}
