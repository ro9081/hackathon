import React, { useEffect, useState } from 'react';
import { FileText, Play, CheckCircle2, AlertCircle, RefreshCw } from 'lucide-react';

export default function DocumentManager({ backendUrl, onIngestStart, onIngestSuccess }) {
  const [documents, setDocuments] = useState([]);
  const [status, setStatus] = useState({ status: 'idle' });
  const [loading, setLoading] = useState(false);

  const fetchDocuments = async () => {
    try {
      const res = await fetch(`${backendUrl}/api/documents`);
      const data = await res.json();
      setDocuments(data.documents || []);
    } catch (e) {
      console.error("Error fetching documents:", e);
    }
  };

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${backendUrl}/api/status`);
      const data = await res.json();
      setStatus(data);
      
      // If ingestion just completed successfully, refresh docs list
      if (data.status === 'completed') {
        fetchDocuments();
        if (onIngestSuccess) onIngestSuccess();
      }
    } catch (e) {
      console.error("Error fetching ingestion status:", e);
    }
  };

  // Poll status when processing
  useEffect(() => {
    fetchDocuments();
    fetchStatus();
    
    let interval;
    if (status.status === 'processing') {
      interval = setInterval(fetchStatus, 2000);
    } else {
      interval = setInterval(fetchStatus, 10000); // lower frequency when idle
    }
    
    return () => clearInterval(interval);
  }, [status.status]);

  const handleTriggerIngest = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${backendUrl}/api/ingest`, { method: 'POST' });
      const data = await res.json();
      setStatus(data.state);
      if (onIngestStart) onIngestStart();
    } catch (e) {
      console.error("Error triggering ingestion:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    if (!window.confirm("Are you sure you want to clear the vector database? This cannot be undone.")) return;
    setLoading(true);
    try {
      await fetch(`${backendUrl}/api/reset`, { method: 'POST' });
      fetchDocuments();
      fetchStatus();
    } catch (e) {
      console.error("Error resetting index:", e);
    } finally {
      setLoading(false);
    }
  };

  // Calculate processing percentage
  const total = status.total_files || 0;
  const processed = status.processed_files ? status.processed_files.length : 0;
  const progressPercent = total > 0 ? Math.round((processed / total) * 100) : 0;

  return (
    <div className="sidebar-panel glass-panel" style={{ height: '100%' }}>
      <h2 className="panel-title">
        <FileText size={18} className="text-blue-400" />
        Document Corpus
      </h2>

      {status.status === 'processing' ? (
        <div className="progress-panel">
          <div className="progress-header">
            <span className="text-yellow-500 font-semibold flex items-center gap-1">
              <RefreshCw size={12} className="animate-spin" /> Ingesting PDFs...
            </span>
            <span>{progressPercent}%</span>
          </div>
          <div className="progress-bar-container">
            <div 
              className="progress-bar-fill" 
              style={{ width: `${progressPercent}%` }}
            ></div>
          </div>
          <div className="progress-subtext">
            {status.current_file ? (
              <span className="text-gray-400">Processing: <i>{status.current_file}</i></span>
            ) : (
              <span>Finalizing embeddings...</span>
            )}
          </div>
          <div className="progress-subtext" style={{ marginTop: '4px' }}>
            Ingested {processed}/{total} files ({status.total_chunks} chunks).
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }}>
          <button 
            className="ingest-btn" 
            onClick={handleTriggerIngest}
            disabled={loading || status.status === 'processing'}
          >
            <Play size={14} />
            {loading ? "Triggering..." : "Start Ingestion"}
          </button>
          
          <button 
            className="ingest-btn" 
            onClick={handleReset}
            disabled={loading || status.status === 'processing'}
            style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', color: '#ef4444', flexWidth: '60px', boxShadow: 'none' }}
            title="Reset Database"
          >
            Reset
          </button>
        </div>
      )}

      {status.error && (
        <div style={{ marginTop: '12px', padding: '10px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', borderRadius: '8px', color: '#ef4444', fontSize: '0.75rem', display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
          <AlertCircle size={14} style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>Error: {status.error}</span>
        </div>
      )}

      <div className="doc-list">
        {documents.length === 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)', fontSize: '0.85rem', textAlign: 'center', padding: '20px' }}>
            <FileText size={32} style={{ marginBottom: '8px', opacity: 0.3 }} />
            No PDFs found. Make sure PDFs are in the backend data/ directory.
          </div>
        ) : (
          documents.map((doc, idx) => (
            <div key={idx} className="doc-item">
              <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                <span className="doc-name" title={doc.filename}>{doc.filename}</span>
                <span className="doc-size">{doc.size_mb} MB</span>
              </div>
              <span className={`doc-badge ${doc.status}`}>
                {doc.status === 'ingested' ? (
                  <span style={{ display: 'flex', alignItems: 'center', gap: '3px' }}>
                    <CheckCircle2 size={10} /> Ingested
                  </span>
                ) : (
                  'Pending'
                )}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
