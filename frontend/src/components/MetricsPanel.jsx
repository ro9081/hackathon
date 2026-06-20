import React from 'react';
import { Cpu, Database, Brain, Hourglass, ShieldAlert, Sparkles } from 'lucide-react';

export default function MetricsPanel({ latencies }) {
  const formatLatency = (ms) => {
    if (ms === undefined || ms === null || ms === 0) return '-- ms';
    if (ms >= 1000) return `${(ms / 1000).toFixed(2)} s`;
    return `${ms.toFixed(0)} ms`;
  };

  return (
    <div className="metrics-panel">
      <h3 className="metrics-title">Performance Metrics</h3>
      <div className="metrics-grid">
        
        <div className="metric-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <ShieldAlert size={12} className="text-blue-400" />
            <span className="metric-label">Query Guardrail</span>
          </div>
          <span className="metric-value">
            {formatLatency(latencies?.guardrail_query)}
          </span>
        </div>

        <div className="metric-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <Cpu size={12} className="text-cyan-400" />
            <span className="metric-label">Local Embedding</span>
          </div>
          <span className="metric-value">
            {formatLatency(latencies?.embedding)}
          </span>
        </div>

        <div className="metric-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <Database size={12} className="text-green-400" />
            <span className="metric-label">DB Retrieval</span>
          </div>
          <span className="metric-value">
            {formatLatency(latencies?.retrieval)}
          </span>
        </div>

        <div className="metric-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <Sparkles size={12} className="text-orange-400" />
            <span className="metric-label">Lexical Rerank</span>
          </div>
          <span className="metric-value">
            {formatLatency(latencies?.rerank)}
          </span>
        </div>

        <div className="metric-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <Brain size={12} className="text-yellow-400" />
            <span className="metric-label">LLM Generation</span>
          </div>
          <span className="metric-value">
            {formatLatency(latencies?.generation)}
          </span>
        </div>

        <div className="metric-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <ShieldAlert size={12} className="text-red-400" />
            <span className="metric-label">Output Guardrail</span>
          </div>
          <span className="metric-value">
            {formatLatency(latencies?.guardrail_response)}
          </span>
        </div>

        <div className="metric-card" style={{ gridColumn: 'span 2', border: '1px solid rgba(167, 139, 250, 0.3)', background: 'rgba(167, 139, 250, 0.05)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '4px' }}>
            <Hourglass size={12} className="text-purple-400" />
            <span className="metric-label">Total End-to-End Latency</span>
          </div>
          <span className="metric-value total">
            {formatLatency(latencies?.total)}
          </span>
        </div>

      </div>
    </div>
  );
}
