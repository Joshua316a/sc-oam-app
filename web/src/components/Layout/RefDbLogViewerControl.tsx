import React, { useState, useEffect } from 'react';
import { queryExtractionLogs } from '../../api';
import { getThemeColors } from '../../theme';

interface RefDbLogViewerControlProps {
  isDarkTheme?: boolean;
}

export function RefDbLogViewerControl({ isDarkTheme = true }: RefDbLogViewerControlProps): JSX.Element {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const TEXT_PRIMARY = colors.textPrimary;
  const TEXT_MUTED = colors.textMuted;
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const result = await queryExtractionLogs({
        limit: 50,
      });
      setLogs(result.entries || []);
    } catch (err) {
      console.error('Failed to load logs:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '1rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
        <div style={{ fontSize: '0.7rem', color: TEXT_MUTED }}>
          Extraction Job Log
        </div>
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

      {loading && (
        <div style={{ color: TEXT_MUTED, fontSize: '0.7rem', padding: '0.5rem 0' }}>
          Loading…
        </div>
      )}

      {!loading && logs.length === 0 && (
        <div style={{ color: TEXT_MUTED, fontStyle: 'italic', padding: '1rem' }}>
          No extraction jobs yet.
        </div>
      )}

      {!loading && logs.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
          {logs.map((job: any) => (
            <div
              key={job.job_id || Math.random()}
              style={{
                background: colors.bg,
                border: '1px solid #2a2a3a',
                borderRadius: '0.5rem',
                padding: '0.5rem 0.75rem',
                marginBottom: '0.3rem',
                fontSize: '0.75rem',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
                <span style={{ color: TEXT_PRIMARY, fontWeight: '600' }}>{job.job_id || 'unknown'}</span>
                <span style={{ color: TEXT_MUTED, fontSize: '0.65rem' }}>
                  {new Date((job.requested_at || 0) * 1000).toLocaleTimeString()}
                </span>
              </div>
              <div style={{ fontSize: '0.65rem', color: TEXT_MUTED, marginTop: '0.125rem' }}>
                {job.environment} • Build {job.build_number}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
