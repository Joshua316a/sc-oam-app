import React, { useState, useEffect } from 'react';
import { listExtractionJobs } from '../../api';
import { getThemeColors } from '../../theme';

interface ExtractionJobInfo {
  job_id: string;
  agent_id: string;
  agent_type: string;
  environment: string;
  build_number?: number;
  status: string;
  requested_by: string;
  requested_at: number;
  started_at?: number;
  completed_at?: number;
  error_message?: string;
  progress?: number;
  current_phase?: string;
  files_processed?: number;
  total_files?: number;
  databases_created?: string[];
  record_counts?: Record<string, number>;
  pause_at_transition?: boolean;
  db_lock?: boolean;
  phase_config?: {
    phase_0_dcb?: boolean;
    phase_1_metadata?: boolean;
    phase_2_content?: boolean;
  };
  content_filter?: {
    sub_phases?: Array<{
      name: string;
      enabled?: boolean;
      path_patterns?: string[];
      record_types?: string[];
    }>;
  };
  validate_correct?: Record<string, boolean>;
  diagnostic_report?: any;
}

interface JobHistoryControlProps {
  isDarkTheme?: boolean;
}

const colors = getThemeColors('dark');

function JobTypeBadge({ jobId }: { jobId: string }) {
  const prefix = jobId.split('-')[0];
  const config: Record<string, { label: string; color: string }> = {
    extract: { label: 'Extraction', color: colors.accent },
    backup: { label: 'Backup', color: colors.warning },
    restore: { label: 'Restore', color: colors.pending },
    delete: { label: 'Delete', color: colors.error },
    purge: { label: 'Purge', color: colors.error },
  };
  const c = config[prefix] || { label: prefix.charAt(0).toUpperCase() + prefix.slice(1), color: colors.textMuted };
  return (
    <span
      style={{
        display: 'inline-block',
        padding: '0.1rem 0.4rem',
        borderRadius: '0.25rem',
        fontSize: '0.6rem',
        fontWeight: '600',
        background: c.color + '22',
        color: c.color,
        border: '1px solid ' + c.color + '55',
        textTransform: 'uppercase',
        letterSpacing: '0.05em',
      }}
    >
      {c.label}
    </span>
  );
}

function StatusBadge({ status }: { status: string }) {
  const config: Record<string, { label: string; color: string }> = {
    pending: { label: 'Pending', color: colors.textMuted },
    running: { label: 'Running', color: colors.pending },
    completed: { label: 'Completed', color: colors.success },
    failed: { label: 'Failed', color: colors.error },
    cancelled: { label: 'Cancelled', color: colors.textMuted },
  };
  const c = config[status] || { label: status, color: colors.textMuted };
  return (
    <span
      style={{
        display: 'inline-block',
        padding: '0.1rem 0.4rem',
        borderRadius: '0.25rem',
        fontSize: '0.6rem',
        fontWeight: '600',
        background: c.color + '22',
        color: c.color,
        border: '1px solid ' + c.color + '55',
      }}
    >
      {c.label}
    </span>
  );
}

function formatTime(ts: number | undefined): string {
  if (!ts) return '—';
  return new Date(ts * 1000).toLocaleString();
}

function JobHistoryControl({ isDarkTheme = true }: JobHistoryControlProps) {
  const [jobs, setJobs] = useState<ExtractionJobInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [jobTypeFilter, setJobTypeFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [diagnosticExpanded, setDiagnosticExpanded] = useState<string | null>(null);

  useEffect(() => {
    fetchJobs();
    const interval = setInterval(fetchJobs, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchJobs = async () => {
    setLoading(true);
    try {
      const result = await listExtractionJobs();
      setJobs(result.jobs || []);
    } catch (err) {
      console.error('Failed to load jobs:', err);
    } finally {
      setLoading(false);
    }
  };

  const jobTypes = Array.from(new Set(jobs.map(j => j.job_id.split('-')[0])));
  const statuses = Array.from(new Set(jobs.map(j => j.status)));

  const filteredJobs = jobs.filter(job => {
    const type = job.job_id.split('-')[0];
    const typeMatch = jobTypeFilter === 'all' || type === jobTypeFilter;
    const statusMatch = statusFilter === 'all' || job.status === statusFilter;
    return typeMatch && statusMatch;
  });

  return (
    <div style={{ padding: '1rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
        <div style={{ fontSize: '0.85rem', color: colors.textMuted, fontWeight: '600' }}>
          Job History
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <select
            value={jobTypeFilter}
            onChange={(e) => setJobTypeFilter(e.target.value)}
            style={{
              padding: '0.4rem',
              background: colors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.25rem',
              color: colors.textPrimary,
              fontSize: '0.7rem',
            }}
          >
            <option value="all">All Types</option>
            {jobTypes.map(t => (
              <option key={t} value={t}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            style={{
              padding: '0.4rem',
              background: colors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.25rem',
              color: colors.textPrimary,
              fontSize: '0.7rem',
            }}
          >
            <option value="all">All Statuses</option>
            {statuses.map(s => (
              <option key={s} value={s}>
                {s.charAt(0).toUpperCase() + s.slice(1)}
              </option>
            ))}
          </select>
          <button
            onClick={fetchJobs}
            style={{
              background: colors.panelBorder,
              color: colors.textPrimary,
              border: '1px solid #3a3a4a',
              borderRadius: '0.25rem',
              padding: '0.4rem 0.8rem',
              fontSize: '0.7rem',
              cursor: 'pointer',
            }}
          >
            Refresh
          </button>
        </div>
      </div>

      {loading && (
        <div style={{ color: colors.textMuted, fontSize: '0.7rem', padding: '0.5rem 0' }}>
          Loading jobs…
        </div>
      )}

      {!loading && filteredJobs.length === 0 && (
        <div style={{ color: colors.textMuted, fontStyle: 'italic', padding: '1rem' }}>
          No jobs found.
        </div>
      )}

      {!loading && filteredJobs.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
          {filteredJobs.map((job) => {
            const type = job.job_id.split('-')[0];
            const duration = job.started_at && job.completed_at
              ? Math.round((job.completed_at - job.started_at) * 10) / 10 + 's'
              : '—';
            const dbList = job.databases_created?.length
              ? job.databases_created.join(', ')
              : '—';
            const counts = job.record_counts || {};
            const countStr = Object.entries(counts)
              .filter(([, v]) => v)
              .map(([k, v]) => `${k}: ${v}`)
              .join(' • ');
            return (
              <div
                key={job.job_id}
                style={{
                  background: colors.bg,
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.5rem',
                  padding: '0.6rem 0.75rem',
                  marginBottom: '0.2rem',
                  fontSize: '0.7rem',
                  display: 'grid',
                  gridTemplateColumns: '1fr 120px 100px 120px 1fr',
                  gap: '0.5rem',
                  alignItems: 'start',
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.125rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ color: colors.textPrimary, fontWeight: '600' }}>{job.job_id}</span>
                    <JobTypeBadge jobId={job.job_id} />
                  </div>
                  <span style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                    {job.environment} • Build {job.build_number || '—'}
                  </span>
                  {job.content_filter?.sub_phases?.length > 0 && (
                    <div style={{ fontSize: '0.6rem', color: colors.accent, marginTop: '0.05rem' }}>
                      {job.content_filter.sub_phases
                        .filter((sp: any) => sp.enabled)
                        .map((sp: any) => sp.name)
                        .join(' • ')}
                    </div>
                  )}
                  <span style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                    Requested: {formatTime(job.requested_at)}
                  </span>
                  {job.started_at && (
                    <span style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                      Started: {formatTime(job.started_at)}
                    </span>
                  )}
                  {job.completed_at && (
                    <span style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                      Completed: {formatTime(job.completed_at)} ({duration})
                    </span>
                  )}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.125rem' }}>
                  <StatusBadge status={job.status} />
                  <span style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                    Progress: {job.progress?.toFixed(0) ?? 0}%
                  </span>
                  <span style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                    Phase: {job.current_phase || '—'}
                  </span>
                  {job.completed_phases?.length > 0 && (
                    <span style={{ fontSize: '0.65rem', color: colors.accent }}>
                      Phases: {job.completed_phases.join(', ')}
                    </span>
                  )}
                </div>
                <div style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                  {dbList}
                </div>
                <div style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                  {countStr || '—'}
                </div>
                <div style={{ fontSize: '0.65rem', color: colors.textMuted }}>
                  {job.requested_by || '—'}
                </div>
                {job.error_message && (
                  <div
                    style={{
                      gridColumn: '1 / -1',
                      fontSize: '0.65rem',
                      color: colors.error,
                      background: colors.error + '11',
                      padding: '0.4rem',
                      borderRadius: '0.25rem',
                      border: '1px solid ' + colors.error + '33',
                      marginTop: '0.25rem',
                    }}
                  >
                    Error: {job.error_message}
                  </div>
                )}
                {job.status === 'failed' && job.diagnostic_report && (
                  <div
                    style={{
                      gridColumn: '1 / -1',
                      marginTop: '0.25rem',
                      border: '1px solid #3a3a4a',
                      borderRadius: '0.25rem',
                      overflow: 'hidden',
                    }}
                  >
                    <div
                      style={{
                        background: colors.panel,
                        padding: '0.35rem 0.5rem',
                        fontSize: '0.7rem',
                        fontWeight: '600',
                        color: colors.textPrimary,
                        cursor: 'pointer',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                      onClick={() => {
                        setDiagnosticExpanded((prev) =>
                          prev !== job.job_id ? job.job_id : null
                        );
                      }}
                    >
                      <span>🔍 Diagnostic Report</span>
                      <span style={{ fontSize: '0.6rem', opacity: 0.7 }}>
                        {diagnosticExpanded === job.job_id ? '▲' : '▼'}
                      </span>
                    </div>
                    {diagnosticExpanded === job.job_id && (
                      <div style={{ padding: '0.5rem', fontSize: '0.65rem' }}>
                        <div style={{ marginBottom: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Summary:
                          </span>
                          <span style={{ color: colors.textPrimary }}>
                            {job.diagnostic_report?.summary?.likely_cause || 'N/A'}
                          </span>
                        </div>
                        <div style={{ marginBottom: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Backend reachable:
                          </span>
                          <span style={{ color: colors.textPrimary }}>
                            {String(
                              job.diagnostic_report?.summary?.backend_reachable
                            )}
                          </span>
                        </div>
                        <div style={{ marginBottom: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Database registered:
                          </span>
                          <span style={{ color: colors.textPrimary }}>
                            {String(
                              job.diagnostic_report?.summary?.database_registered
                            )}
                          </span>
                        </div>
                        <div style={{ marginBottom: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Database enabled:
                          </span>
                          <span style={{ color: colors.textPrimary }}>
                            {String(
                              job.diagnostic_report?.summary?.database_enabled
                            )}
                          </span>
                        </div>
                        <div style={{ marginBottom: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Job age:
                          </span>
                          <span style={{ color: colors.textPrimary }}>
                            {Math.round(
                              job.diagnostic_report?.checks?.job_record?.age_seconds ||
                                0
                            )}s
                          </span>
                        </div>
                        <div style={{ marginBottom: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Completed phases:
                          </span>
                          <span style={{ color: colors.textPrimary }}>
                            {job.diagnostic_report?.checks?.job_record?.completed_phases
                              ?.join(', ') || 'none'}
                          </span>
                        </div>
                        <div style={{ marginTop: '0.25rem' }}>
                          <span style={{ fontWeight: '600', color: colors.textMuted }}>
                            Recent errors:
                          </span>
                          {job.diagnostic_report?.checks?.recent_errors?.entries?.length > 0 ? (
                            <ul
                              style={{
                                margin: '0.25rem 0',
                                paddingLeft: '1rem',
                                fontSize: '0.6rem',
                                color: colors.textMuted,
                              }}
                            >
                              {job.diagnostic_report.checks.recent_errors.entries.map(
                                (e: any, i: number) => (
                                  <li key={i}>
                                    {e?.error || e?.status || JSON.stringify(e).slice(0, 100)}
                                  </li>
                                )
                              )}
                            </ul>
                          ) : (
                            <span style={{ fontSize: '0.6rem', color: colors.textMuted }}>
                              No recent errors
                            </span>
                          )}
                        </div>
                      </div>
                    )}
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

export default JobHistoryControl;
