import React, { useState, useEffect } from 'react';
import { queryExtractionLogs, getLogSummary } from '../../api';
import { getThemeColors } from '../../theme';

interface RefDbLogViewerControlProps {
  isDarkTheme?: boolean;
}

interface LogEntry {
  timestamp: number;
  agent_id?: string;
  operation: string;
  status: string;
  details?: any;
  error?: string;
  source?: string; // frontend | backend | db | game-agent
}

interface RefDbLogViewerControlPropsWithState {
  isDarkTheme?: boolean;
}

export function RefDbLogViewerControl({ isDarkTheme = true }: RefDbLogViewerControlProps): JSX.Element {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const TEXT_PRIMARY = colors.textPrimary;
  const TEXT_MUTED = colors.textMuted;
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [logTypeFilter, setLogTypeFilter] = useState<string>('operations');
  const [jobFilter, setJobFilter] = useState<string>('');

  useEffect(() => {
    fetchLogs();
    fetchSummary();
    const interval = setInterval(() => {
      fetchLogs();
      fetchSummary();
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const result = await queryExtractionLogs({
        log_type: logTypeFilter,
        limit: 100,
      });
      const entries = result.entries || [];
      // Enrich entries with source detection
      const enriched = entries.map((entry: any) => {
        let source = 'backend';
        const op = entry.operation || '';
        const details = entry.details || {};
        const agentId = entry.agent_id || '';

        if (op.includes('frontend') || op.includes('ui') || op.includes('request')) {
          source = 'frontend';
        } else if (agentId && agentId.includes('gameagnt')) {
          source = 'game-agent';
        } else if (op.includes('db') || op.includes('database') || op.includes('postgres')) {
          source = 'db';
        }
        return { ...entry, source };
      });
      setLogs(enriched);
    } catch (err) {
      console.error('Failed to load logs:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchSummary = async () => {
    try {
      const result = await getLogSummary();
      setSummary(result);
    } catch (err) {
      console.error('Failed to load log summary:', err);
    }
  };

  const filteredLogs = logs.filter((log) => {
    if (!jobFilter) return true;
    const jobId = log.agent_id || log.details?.job_id || '';
    return jobId.includes(jobFilter);
  });

  const sourceColor = (source: string) => {
    switch (source) {
      case 'frontend': return colors.accent;
      case 'backend': return colors.success;
      case 'db': return colors.warning;
      case 'game-agent': return colors.error;
      default: return TEXT_MUTED;
    }
  };

  const statusColor = (status: string) => {
    switch (status) {
      case 'completed': return colors.success;
      case 'failed': return colors.error;
      case 'started': return colors.warning;
      case 'progress': return colors.accent;
      default: return TEXT_MUTED;
    }
  };

  return (
    <div style={{ padding: '1rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
        <div style={{ fontSize: '0.7rem', color: TEXT_MUTED }}>
          Extraction Job Log — Cross-Component Timeline
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <select
            value={logTypeFilter}
            onChange={(e) => {
              setLogTypeFilter(e.target.value);
            }}
            style={{
              padding: '0.3rem',
              background: colors.bg,
              border: '1px solid #3a3a4a',
              borderRadius: '0.25rem',
              color: TEXT_PRIMARY,
              fontSize: '0.7rem',
            }}
          >
            <option value="operations">Operations</option>
            <option value="errors">Errors</option>
            <option value="system">System</option>
          </select>
          <input
            type="text"
            placeholder="Filter by job_id..."
            value={jobFilter}
            onChange={(e) => setJobFilter(e.target.value)}
            style={{
              padding: '0.3rem',
              background: colors.bg,
              border: '1px solid #3a3a4a',
              borderRadius: '0.25rem',
              color: TEXT_PRIMARY,
              fontSize: '0.7rem',
              width: '150px',
            }}
          />
          <button
            onClick={fetchLogs}
            style={{
              background: colors.panelBorder,
              border: '1px solid #3a3a4a',
              borderRadius: '0.375rem',
              padding: '0.4rem 0.8rem',
              color: TEXT_PRIMARY,
              cursor: 'pointer',
              fontSize: '0.75rem',
            }}
          >
            Refresh
          </button>
        </div>
      </div>

      {loading && (
        <div style={{ color: TEXT_MUTED, fontSize: '0.7rem', padding: '0.5rem 0' }}>
          Loading…
        </div>
      )}

      {summary && (
        <div style={{ marginBottom: '0.75rem', fontSize: '0.7rem', color: TEXT_MUTED }}>
          <span style={{ fontWeight: '600' }}>Log Summary:</span>{' '}
          {Object.entries(summary).map(([type, data]: any) => {
            const d = data as any;
            return (
              <span key={type} style={{ marginLeft: '0.5rem' }}>
                {type}: {d.total} entries
              </span>
            );
          })}
        </div>
      )}

      {!loading && filteredLogs.length === 0 && (
        <div style={{ color: TEXT_MUTED, fontStyle: 'italic', padding: '1rem' }}>
          No log entries found.
        </div>
      )}

      {!loading && filteredLogs.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
          {filteredLogs.map((entry: LogEntry) => {
            const isError = entry.status === 'failed' || entry.status === 'error';
            const time = entry.timestamp
              ? new Date(entry.timestamp * 1000).toLocaleTimeString()
              : '—';
            return (
              <div
                key={`${entry.timestamp}-${entry.operation}-${Math.random()}`}
                style={{
                  background: colors.bg,
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  padding: '0.4rem 0.6rem',
                  marginBottom: '0.25rem',
                  fontSize: '0.7rem',
                  borderLeft: `3px solid ${isError ? colors.error : sourceColor(entry.source || 'backend')}`,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginBottom: '0.125rem' }}>
                  <span style={{ color: TEXT_PRIMARY, fontWeight: '600', fontSize: '0.7rem' }}>
                    {entry.operation}
                  </span>
                  <span style={{ color: TEXT_MUTED, fontSize: '0.6rem' }}>{time}</span>
                  <span
                    style={{
                      fontSize: '0.6rem',
                      padding: '0.05rem 0.3rem',
                      borderRadius: '0.2rem',
                      background: (sourceColor(entry.source || 'backend') + '22'),
                      color: sourceColor(entry.source || 'backend'),
                      fontWeight: '600',
                    }}
                  >
                    {entry.source || 'backend'}
                  </span>
                  <span
                    style={{
                      fontSize: '0.6rem',
                      padding: '0.05rem 0.3rem',
                      borderRadius: '0.2rem',
                      background: (statusColor(entry.status) + '22'),
                      color: statusColor(entry.status),
                      fontWeight: '600',
                    }}
                  >
                    {entry.status}
                  </span>
                </div>
                {entry.agent_id && (
                  <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>
                    <span style={{ fontWeight: '600', marginRight: '0.25rem' }}>Agent:</span>
                    {entry.agent_id}
                  </div>
                )}
                {entry.error && (
                  <div style={{ fontSize: '0.6rem', color: colors.error, marginBottom: '0.125rem', background: colors.error + '11', padding: '0.25rem', borderRadius: '0.2rem' }}>
                    Error: {entry.error}
                  </div>
                )}
                {entry.details && (
                  <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>
                    <span style={{ fontWeight: '600', marginRight: '0.25rem' }}>Details:</span>
                    {typeof entry.details === 'string' ? entry.details.slice(0, 200) : JSON.stringify(entry.details).slice(0, 200)}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
