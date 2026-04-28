import React, { useState } from 'react';
import {
    Shield,
    Cpu,
    Users,
    Zap,
    ArrowRight,
    CheckCircle,
    Play,
    Layout,
    FileText,
    Settings,
    GraduationCap,
    Building2,
    ScanText,
    Bot,
    Wand2,
    Upload
} from 'lucide-react';

export function LandingPage({ onStart }) {
    const [activeTab, setActiveTab] = useState('campus'); // 'campus' or 'business'

    return (
        <div className="min-h-screen bg-white text-gray-900 font-sans selection:bg-blue-100">
            {/* --- NAVBAR --- */}
            <nav className="fixed top-0 left-0 right-0 z-50 bg-white/80 backdrop-blur-md border-b border-gray-100">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold">
                            C
                        </div>
                        <span className="text-xl font-bold tracking-tight text-gray-900">Chandra Bot</span>
                    </div>

                    <div className="hidden md:flex items-center gap-8 text-sm font-medium text-gray-600">
                        <a href="#" className="hover:text-blue-600 transition-colors">Features</a>
                        <a href="#" className="hover:text-blue-600 transition-colors">OCR Tech</a>
                        <a href="#" className="hover:text-blue-600 transition-colors">API</a>
                        <a href="#" className="hover:text-blue-600 transition-colors">Security</a>
                    </div>

                    <div className="flex items-center gap-4">
                        <button className="text-sm font-medium text-gray-600 hover:text-gray-900">Log in</button>
                        <button
                            onClick={onStart}
                            className="bg-gray-900 text-white px-4 py-2 rounded-full text-sm font-medium hover:bg-gray-800 transition-all flex items-center gap-2"
                        >
                            Try Demo <ArrowRight size={16} />
                        </button>
                    </div>
                </div>
            </nav>

            {/* --- HERO SECTION --- */}
            <section className="pt-32 pb-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto text-center">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 text-blue-600 text-xs font-semibold mb-8 border border-blue-100">
                    <span className="relative flex h-2 w-2">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500"></span>
                    </span>
                    Powered by Florence-2 & LLMs
                </div>

                <h1 className="text-5xl md:text-7xl font-bold tracking-tight text-gray-900 mb-6">
                    Transform Static Documents into <br />
                    <span className="inline-flex items-center gap-3 align-middle mx-2 bg-gray-100 rounded-full p-1 pr-4 text-lg md:text-xl font-medium text-gray-500 cursor-pointer border border-gray-200">
                        <span className="bg-white text-blue-600 px-4 py-1.5 rounded-full shadow-sm">Live HTML</span>
                        <span>Editable Data</span>
                    </span>
                </h1>

                <p className="text-xl text-gray-500 max-w-2xl mx-auto mb-10 leading-relaxed">
                    Stop manually retyping data. Chandra Bot combines state-of-the-art OCR with Generative AI to instantly digitize, format, and edit your documents via chat.
                </p>

                <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
                    <button className="px-8 py-4 rounded-full bg-white text-gray-700 border border-gray-200 font-medium hover:bg-gray-50 transition-all">
                        View Documentation
                    </button>
                    <button
                        onClick={onStart}
                        className="px-8 py-4 rounded-full bg-blue-600 text-white font-medium hover:bg-blue-700 shadow-lg shadow-blue-200 transition-all flex items-center gap-2"
                    >
                        Start Editing Now <ArrowRight size={18} />
                    </button>
                </div>

                {/* --- LOGO STRIP --- */}
                <div className="mt-20 pt-10 border-t border-gray-100">
                    <p className="text-sm text-gray-400 font-medium mb-6">POWERED BY NEXT-GEN TECH</p>
                    <div className="flex flex-wrap justify-center items-center gap-8 md:gap-16 opacity-60 grayscale hover:grayscale-0 transition-all duration-500">
                        <div className="flex items-center gap-2 font-bold text-xl"><ScanText size={24} /> Florence-2</div>
                        <div className="flex items-center gap-2 font-bold text-xl"><Bot size={24} /> LangChain</div>
                        <div className="flex items-center gap-2 font-bold text-xl"><Cpu size={24} /> OpenRouter</div>
                        <div className="flex items-center gap-2 font-bold text-xl"><Zap size={24} /> FastAPI</div>
                        <div className="flex items-center gap-2 font-bold text-xl"><Layout size={24} /> React</div>
                    </div>
                </div>
            </section>

            {/* --- FEATURES SECTION --- */}
            <section className="py-24 bg-gray-50">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="text-center mb-16">
                        <span className="text-blue-600 font-semibold tracking-wider text-sm uppercase">Core Capabilities</span>
                        <h2 className="text-3xl md:text-4xl font-bold mt-2 text-gray-900">
                            Intelligent Document Processing
                        </h2>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        {/* Card 1 */}
                        <div className="bg-white p-8 rounded-3xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                            <div className="w-12 h-12 bg-blue-100 rounded-2xl flex items-center justify-center text-blue-600 mb-6">
                                <ScanText size={24} />
                            </div>
                            <h3 className="text-xl font-bold mb-3">High-Fidelity OCR Extraction</h3>
                            <p className="text-gray-500 mb-6">
                                Leveraging the Florence-2 Vision-Language Model to accurately extract text, layout, and structure from complex ID cards and documents.
                            </p>
                            <div className="bg-gray-50 rounded-xl p-4 border border-gray-100 flex items-center justify-center gap-4">
                                <div className="px-3 py-1 bg-white rounded-lg shadow-sm text-xs font-bold border border-gray-200">ID Cards</div>
                                <div className="px-3 py-1 bg-white rounded-lg shadow-sm text-xs font-bold border border-gray-200">Invoices</div>
                                <div className="px-3 py-1 bg-blue-600 text-white rounded-lg shadow-sm text-xs font-bold">Forms</div>
                                <div className="px-3 py-1 bg-white rounded-lg shadow-sm text-xs font-bold border border-gray-200">PDFs</div>
                            </div>
                        </div>

                        {/* Card 2 */}
                        <div className="bg-white p-8 rounded-3xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
                            <div className="w-12 h-12 bg-indigo-100 rounded-2xl flex items-center justify-center text-indigo-600 mb-6">
                                <Wand2 size={24} />
                            </div>
                            <h3 className="text-xl font-bold mb-3">Generative AI Auto-Formatting</h3>
                            <p className="text-gray-500 mb-6">
                                Raw text is instantly transformed into clean, professional HTML by our LLM pipeline. No more messy JSON outputs.
                            </p>
                            <div className="bg-gray-50 rounded-xl p-4 border border-gray-100 flex items-center gap-3">
                                <div className="flex-1 bg-white p-3 rounded-lg shadow-sm border border-gray-100 text-sm flex items-center gap-2">
                                    <FileText size={16} className="text-red-500" /> Raw OCR
                                </div>
                                <ArrowRight size={16} className="text-gray-400" />
                                <div className="flex-1 bg-white p-3 rounded-lg shadow-sm border border-gray-100 text-sm flex items-center gap-2">
                                    <Layout size={16} className="text-green-500" /> Clean HTML
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* --- WORKFLOW SECTION --- */}
            <section className="py-24 bg-white overflow-hidden">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="text-center mb-20">
                        <span className="text-blue-600 font-semibold tracking-wider text-sm uppercase">The Pipeline</span>
                        <h2 className="text-3xl md:text-4xl font-bold mt-2 text-gray-900 mb-4">
                            From Image to Edited Document <br /> in Seconds
                        </h2>
                        <p className="text-gray-500 max-w-2xl mx-auto">
                            Our streamlined architecture handles the complexity of vision processing and LLM orchestration so you don't have to.
                        </p>
                    </div>

                    <div className="relative">
                        {/* Connecting Lines (Abstract) */}
                        <div className="absolute top-1/2 left-0 w-full h-0.5 bg-gray-100 -z-10 hidden md:block"></div>

                        <div className="grid grid-cols-1 md:grid-cols-3 gap-12">
                            {/* Step 1 */}
                            <div className="bg-white p-6 rounded-2xl shadow-lg border border-gray-100 relative">
                                <div className="absolute -top-6 left-1/2 -translate-x-1/2 bg-white p-2 rounded-full border border-gray-100 shadow-sm">
                                    <Upload size={24} className="text-blue-600" />
                                </div>
                                <h4 className="text-lg font-bold mt-4 text-center">1. Upload & OCR</h4>
                                <p className="text-sm text-gray-500 text-center mt-2">Upload any image or PDF. Florence-2 extracts text with high precision.</p>
                            </div>

                            {/* Step 2 (Center) */}
                            <div className="bg-blue-600 p-8 rounded-full w-48 h-48 mx-auto flex flex-col items-center justify-center text-white shadow-2xl shadow-blue-200 relative z-10">
                                <Bot size={40} className="mb-2" />
                                <span className="font-bold text-lg">AI Agent</span>
                                <div className="absolute inset-0 border-4 border-blue-100 rounded-full scale-110 -z-10 animate-pulse"></div>
                            </div>

                            {/* Step 3 */}
                            <div className="bg-white p-6 rounded-2xl shadow-lg border border-gray-100 relative">
                                <div className="absolute -top-6 left-1/2 -translate-x-1/2 bg-white p-2 rounded-full border border-gray-100 shadow-sm">
                                    <CheckCircle className="text-green-600" size={24} />
                                </div>
                                <h4 className="text-lg font-bold mt-4 text-center">3. Edit & Preview</h4>
                                <p className="text-sm text-gray-500 text-center mt-2">Chat with the bot to modify data. See changes instantly in the live preview.</p>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* --- FOOTER CTA --- */}
            <section className="py-20 bg-gray-900 text-white text-center">
                <div className="max-w-4xl mx-auto px-4">
                    <h2 className="text-3xl md:text-4xl font-bold mb-6">Ready to automate your document workflow?</h2>
                    <p className="text-gray-400 mb-10 text-lg">Experience the power of Agentic AI document processing.</p>
                    <button
                        onClick={onStart}
                        className="px-8 py-4 rounded-full bg-blue-600 text-white font-medium hover:bg-blue-500 transition-all"
                    >
                        Launch Chandra Bot
                    </button>
                </div>
            </section>
        </div>
    );
}
