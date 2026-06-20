import React from 'react';
import { BrainCircuit } from 'lucide-react';
import ChatInterface from './components/ChatInterface';

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export default function App() {
  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header glass-panel">
        <div className="app-logo">
          <BrainCircuit size={24} className="text-blue-500" />
          Nora <span>• Private RAG Chatbot</span>
        </div>
        <div className="system-status-indicator">
          <div className="status-dot"></div>
          <span>System Online</span>
        </div>
      </header>

      {/* Main Container */}
      <main className="chat-container-main" style={{ display: 'flex', flexDirection: 'column', flexGrow: 1, minHeight: 0 }}>
        <section className="chat-content" style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
          <ChatInterface backendUrl={BACKEND_URL} />
        </section>
      </main>
    </div>
  );
}

