import React, { useState } from 'react';
import { Send } from 'lucide-react';

export function ChatPanel({ messages, setMessages, onHtmlUpdate, filename }) {
    const [input, setInput] = useState('');

    const handleSend = async () => {
        if (!input.trim()) return;

        const userMsg = { role: 'user', content: input };
        setMessages(prev => [...prev, userMsg]);
        setInput('');

        try {
            const response = await fetch('http://localhost:8002/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: input, filename }),
            });
            const data = await response.json();
            setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);

            if (data.updated_content && onHtmlUpdate) {
                onHtmlUpdate(data.updated_content);
            }
        } catch (error) {
            setMessages(prev => [...prev, { role: 'system', content: 'Failed to send message.' }]);
        }
    };

    return (
        <div className="flex flex-col h-full">
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map((msg, idx) => (
                    <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[80%] p-3 rounded-lg ${msg.role === 'user' ? 'bg-blue-600 text-white' :
                            msg.role === 'system' ? 'bg-gray-700 text-gray-300 text-sm italic' :
                                'bg-gray-700 text-gray-100'
                            }`}>
                            {msg.content}
                        </div>
                    </div>
                ))}
            </div>
            <div className="p-4 border-t border-gray-700 bg-gray-800">
                <div className="flex gap-2">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                        placeholder="Type your message..."
                        className="flex-1 bg-gray-900 border border-gray-600 rounded-md px-3 py-2 text-white focus:outline-none focus:border-blue-500"
                    />
                    <button onClick={handleSend} className="p-2 bg-blue-600 rounded-md hover:bg-blue-700">
                        <Send size={20} />
                    </button>
                </div>
            </div>
        </div>
    );
}
