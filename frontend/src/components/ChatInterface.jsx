import React, { useState, useRef, useEffect } from 'react';
import { Send, MessageSquare, Terminal, ShieldAlert } from 'lucide-react';

export default function ChatInterface({ backendUrl, onQueryResponse, onCitationClick }) {
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState([
    {
      sender: 'bot',
      text: "Hello! I am Nora, your private document assistant. Ask me questions based on the uploaded PDFs, and I will answer with traceable page citations.",
      timestamp: new Date()
    }
  ]);
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef(null);

  // Auto scroll to bottom of chat history
  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const userQuery = query.trim();
    setQuery('');
    setLoading(true);

    // Append user message
    const userMsg = {
      sender: 'user',
      text: userQuery,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, userMsg]);

    try {
      const res = await fetch(`${backendUrl}/api/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: userQuery, top_k: 4 })
      });
      
      if (!res.ok) {
        throw new Error(`Server returned ${res.status}`);
      }
      
      const data = await res.json();
      
      // Append bot message
      const botMsg = {
        sender: 'bot',
        text: data.answer,
        timestamp: new Date(),
        retrieved_chunks: data.retrieved_chunks || [],
        latencies: data.latencies || {}
      };
      setMessages(prev => [...prev, botMsg]);

      // Propagate search response and latency metrics to main dashboard
      if (onQueryResponse) {
        onQueryResponse(data.retrieved_chunks || [], data.latencies || {});
      }
    } catch (e) {
      console.error("Error executing query:", e);
      setMessages(prev => [...prev, {
        sender: 'bot',
        text: `Error connecting to backend: ${e.message}. Please check if the backend is running.`,
        timestamp: new Date()
      }]);
    } finally {
      setLoading(false);
    }
  };

  // Helper to parse text and turn citations into interactive spans
  const renderMessageText = (text) => {
    if (!text) return "";
    const citationRegex = /\[Source:\s*([^,\]]+),\s*Page\s*(\d+)\]/g;
    const parts = [];
    let lastIndex = 0;
    let match;

    while ((match = citationRegex.exec(text)) !== null) {
      const matchIndex = match.index;
      if (matchIndex > lastIndex) {
        parts.push(text.substring(lastIndex, matchIndex));
      }
      
      const filename = match[1];
      const pageNum = parseInt(match[2]);
      
      parts.push(
        <span 
          key={matchIndex} 
          className="citation-tag" 
          onClick={() => onCitationClick && onCitationClick(filename, pageNum)}
        >
          [{filename}, p.{pageNum}]
        </span>
      );
      
      lastIndex = citationRegex.lastIndex;
    }

    if (lastIndex < text.length) {
      parts.push(text.substring(lastIndex));
    }

    return parts.length > 0 ? parts : text;
  };

  return (
    <div className="chat-panel glass-panel" style={{ height: '100%' }}>
      <h2 className="panel-title" style={{ padding: '20px', borderBottom: '1px solid var(--panel-border)', marginBottom: 0 }}>
        <MessageSquare size={18} className="text-blue-400" />
        Conversational Chat
      </h2>

      <div className="chat-history">
        {messages.map((msg, index) => {
          const isBlocked = msg.text && msg.text.startsWith("Blocked by Query Guardrails:");
          const textToShow = isBlocked ? msg.text.replace("Blocked by Query Guardrails:", "").strip : msg.text;

          return (
            <div 
              key={index} 
              className={`chat-message ${msg.sender} ${isBlocked ? 'blocked' : ''}`}
              style={isBlocked ? {
                background: 'rgba(239, 68, 68, 0.15)',
                border: '1px solid rgba(239, 68, 68, 0.3)',
                color: '#f87171'
              } : {}}
            >
              <span className="message-meta">
                {msg.sender === 'user' ? 'You' : 'Nora'} • {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
              </span>
              
              <div style={{ wordBreak: 'break-word', whiteSpace: 'pre-line', display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                {isBlocked && <ShieldAlert size={16} style={{ marginTop: '3px', flexShrink: 0 }} />}
                <div>
                  {isBlocked ? msg.text.replace("Blocked by Query Guardrails:", "").trim() : renderMessageText(msg.text)}
                </div>
              </div>
              
              {msg.retrieved_chunks && msg.retrieved_chunks.length > 0 && (
                <div className="citations-container">
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', width: '100%', gap: '4px', marginBottom: '2px' }}>
                    <Terminal size={10} /> Provenance Sources:
                  </span>
                  {Array.from(new Set(msg.retrieved_chunks.map(c => `${c.filename}_p${c.page_number}`))).map((uniqKey) => {
                    const chunk = msg.retrieved_chunks.find(c => `${c.filename}_p${c.page_number}` === uniqKey);
                    return (
                      <span 
                        key={uniqKey} 
                        className="citation-tag"
                        onClick={() => onCitationClick && onCitationClick(chunk.filename, chunk.page_number)}
                      >
                        {chunk.filename} (Page {chunk.page_number})
                      </span>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
        {loading && (
          <div className="chat-message bot">
            <span className="message-meta">Nora • Thinking...</span>
            <div className="typing-indicator">
              <div className="typing-dot"></div>
              <div className="typing-dot"></div>
              <div className="typing-dot"></div>
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      <form className="chat-input-bar" onSubmit={handleSend}>
        <input 
          type="text" 
          className="chat-input"
          placeholder="Ask a question about the corpus (e.g. 'Explain cybersecurity governance')..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          disabled={loading}
        />
        <button 
          type="submit" 
          className="send-btn"
          disabled={loading || !query.trim()}
        >
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}
