import React, { useEffect, useRef } from 'react';
import { Search, Info } from 'lucide-react';

export default function RetrievalExplorer({ retrievedChunks, highlightedCitation }) {
  const containerRef = useRef(null);

  // Auto scroll to highlighted card if active
  useEffect(() => {
    if (highlightedCitation && containerRef.current) {
      const { filename, pageNumber } = highlightedCitation;
      const cardId = `chunk-${filename}-${pageNumber}`;
      const highlightedEl = document.getElementById(cardId);
      if (highlightedEl) {
        highlightedEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    }
  }, [highlightedCitation]);

  return (
    <div className="retrieval-panel glass-panel" style={{ height: '100%' }}>
      <h2 className="panel-title">
        <Search size={18} className="text-blue-400" />
        Retrieval Explorer
      </h2>

      <div className="retrieval-list" ref={containerRef}>
        {(!retrievedChunks || retrievedChunks.length === 0) ? (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)', fontSize: '0.85rem', textAlign: 'center', padding: '20px' }}>
            <Info size={32} style={{ marginBottom: '8px', opacity: 0.3 }} />
            Ask a query to view retrieved context chunks and cosine similarity rankings in real time.
          </div>
        ) : (
          retrievedChunks.map((chunk, idx) => {
            const isHighlighted = highlightedCitation && 
              chunk.filename === highlightedCitation.filename && 
              chunk.page_number === highlightedCitation.pageNumber;
              
            const cardId = `chunk-${chunk.filename}-${chunk.page_number}`;

            return (
              <div 
                key={chunk.id || idx} 
                id={cardId}
                className={`retrieval-card ${isHighlighted ? 'highlight' : ''}`}
                style={{
                  borderLeft: isHighlighted ? '4px solid var(--accent-color)' : '1px solid var(--panel-border)',
                  boxShadow: isHighlighted ? '0 0 15px rgba(59, 130, 246, 0.2)' : 'none'
                }}
              >
                <div className="retrieval-meta">
                  <span style={{ fontWeight: 600, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '200px' }} title={chunk.filename}>
                    {chunk.filename} (p. {chunk.page_number})
                  </span>
                  <span className="retrieval-score">
                    Score: {chunk.score.toFixed(4)}
                  </span>
                </div>
                <div className="retrieval-text">
                  "{chunk.text}"
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
