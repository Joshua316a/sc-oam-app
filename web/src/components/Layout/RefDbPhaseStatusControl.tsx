import React, { useState, useEffect } from 'react';
import {
  ExtractionDatabaseInfo,
  ExtractionPhaseStatus,
  listAllDatabases,
  getDatabasePhaseStatus,
} from '../../api';
import { getThemeColors } from '../../theme';

interface RefDbPhaseStatusControlProps {
  isDarkTheme?: boolean;
}

export function RefDbPhaseStatusControl({ isDarkTheme = true }: RefDbPhaseStatusControlProps): JSX.Element {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const SUCCESS_COLOR = colors.success;
  const ERROR_COLOR = colors.error;
  const PENDING_COLOR = colors.pending;
  const TEXT_PRIMARY = colors.textPrimary;
  const TEXT_MUTED = colors.textMuted;

  const [databases, setDatabases] = useState<ExtractionDatabaseInfo[]>([]);
  const [phaseStatusMap, setPhaseStatusMap] = useState<Record<string, ExtractionPhaseStatus[]>>({});
  const [phaseStatusLoading, setPhaseStatusLoading] = useState<Record<string, boolean>>({});
  const [selectedDb, setSelectedDb] = useState<string>('');

  useEffect(() => {
    loadDatabases();
  }, []);

  useEffect(() => {
    if (databases.length > 0 && !selectedDb) {
      setSelectedDb(databases[0].database_name);
    }
  }, [databases]);

  const loadDatabases = async () => {
    try {
      const result = await listAllDatabases();
      // Handle both {databases: [...]} and [...] response formats
      const dbs = Array.isArray(result) ? result : (result.databases || []);
      setDatabases(dbs);
      if (dbs.length > 0) {
        setSelectedDb(dbs[0].database_name);
      }
    } catch (err) {
      console.error('Failed to load databases:', err);
    }
  };

  const handleViewPhaseStatus = async (db: ExtractionDatabaseInfo) => {
    setSelectedDb(db.database_name);
    setPhaseStatusLoading((prev) => ({ ...prev, [db.database_name]: true }));
    try {
      const result = await getDatabasePhaseStatus(db.build_number, db.database_name);
      setPhaseStatusMap((prev) => ({ ...prev, [db.database_name]: result.phase_status || [] }));
    } catch (err) {
      console.error('Failed to load phase status:', err);
      setPhaseStatusMap((prev) => ({ ...prev, [db.database_name]: [] }));
    } finally {
      setPhaseStatusLoading((prev) => ({ ...prev, [db.database_name]: false }));
    }
  };

  const phaseStatus = phaseStatusMap[selectedDb] || [];
  const phaseLoading = phaseStatusLoading[selectedDb] || false;
  const selectedDbInfo = databases.find((db) => db.database_name === selectedDb);

  return (
    <div style={{ padding: '1rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
        <div style={{ fontSize: '0.7rem', color: TEXT_MUTED }}>
          Extraction Phase Status Log
        </div>
      </div>

      {databases.length === 0 && (
        <div style={{ color: TEXT_MUTED, fontStyle: 'italic', padding: '1rem' }}>
          No databases available.
        </div>
      )}

      {databases.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          {databases.map((db) => {
            const dbPhaseStatus = phaseStatusMap[db.database_name] || [];
            const isSelected = selectedDb === db.database_name;
            const totalRecords = db.record_counts?.raw || 0;
            const totalParsed = db.record_counts?.parsed_content || db.record_counts?.parsed || 0;
            const totalOAM = db.record_counts?.oam_records || db.record_counts?.oam || 0;
            const totalRecordCount = totalRecords + totalParsed + totalOAM;
            const jobId = db.job_id || '—';

            return (
              <div
                key={db.database_name}
                style={{
                  background: colors.bg,
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.5rem',
                  marginBottom: '0.5rem',
                  overflow: 'hidden',
                  fontSize: '0.7rem',
                }}
              >
                {/* Database header */}
                <div
                  style={{
                    padding: '0.6rem 0.75rem',
                    background: colors.panelBorder,
                    color: colors.bg,
                    cursor: 'pointer',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                  onClick={() => handleViewPhaseStatus(db)}
                >
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.125rem' }}>
                    <div style={{ fontSize: '0.7rem', color: colors.textPrimary, fontWeight: '600' }}>
                      {db.database_name}
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      {db.environment} • Build {db.build_number}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span
                      style={{
                        fontSize: '0.6rem',
                        padding: '0.1rem 0.4rem',
                        borderRadius: '0.2rem',
                        background: db.loaded_at ? colors.success + '22' : colors.error + '22',
                        color: db.loaded_at ? colors.success : colors.error,
                        fontWeight: '600',
                      }}
                    >
                      {db.loaded_at ? 'Active' : 'Closed'}
                    </span>
                  </div>
                </div>

                {/* Database details */}
                <div style={{ padding: '0.5rem 0.75rem', background: colors.bg, borderBottom: '1px solid #2a2a3a' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.5rem', marginBottom: '0.5rem' }}>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Tag</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY }}>{db.database_tag || '—'}</div>
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Job ID</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY, fontFamily: 'monospace' }}>
                        {jobId}
                      </div>
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Tag</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY }}>{db.database_tag || '—'}</div>
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Job ID</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY, fontFamily: 'monospace' }}>{jobId}</div>
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Extracted At</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY }}>
                        {db.extracted_at ? new Date(db.extracted_at * 1000).toLocaleString() : '—'}
                      </div>
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Game Agent</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY, fontFamily: 'monospace' }}>
                        {db.extracted_by || '—'}
                      </div>
                    </div>
                    <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                      <div style={{ fontSize: '0.6rem', color: TEXT_MUTED, marginBottom: '0.125rem' }}>Total Records</div>
                      <div style={{ fontSize: '0.65rem', color: TEXT_PRIMARY }}>{totalRecordCount.toLocaleString()}</div>
                    </div>
                  </div>
                  <div style={{ fontSize: '0.65rem', color: TEXT_MUTED, marginTop: '0.5rem' }}>
                    {db.record_counts ? (
                      <>
                        <span style={{ color: colors.textMuted }}>Parsed: </span>
                        <span style={{ color: TEXT_PRIMARY }}>{totalParsed.toLocaleString()}</span>
                        {' | '}
                        <span style={{ color: colors.textMuted }}>OAM: </span>
                        <span style={{ color: TEXT_PRIMARY }}>{totalOAM.toLocaleString()}</span>
                      </>
                    ) : null}
                  </div>
                </div>

                {/* Phase status section */}
                <div style={{ padding: '0.5rem 0.75rem', background: colors.bg }}>
                  <div style={{ fontSize: '0.65rem', color: TEXT_MUTED, marginBottom: '0.375rem' }}>
                    Extraction Phases ({dbPhaseStatus.length})
                  </div>

                  {phaseLoading && db.database_name === selectedDb && (
                    <div style={{ color: TEXT_MUTED, fontSize: '0.7rem', padding: '1rem' }}>
                      Loading phase status…
                    </div>
                  )}

                  {!phaseLoading && dbPhaseStatus.length === 0 && db.database_name === selectedDb && (
                    <div style={{ color: TEXT_MUTED, fontStyle: 'italic', padding: '1rem' }}>
                      No phase status entries found.
                    </div>
                  )}

                  {!phaseLoading && dbPhaseStatus.length > 0 && db.database_name === selectedDb && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.375rem' }}>
                      {dbPhaseStatus.map((phase) => {
                        const isError = phase.status === 'error';
                        const phaseColor = isCompleted ? colors.success : isError ? colors.error : colors.pending;
                        const duration = phase.started_at && phase.completed_at
                          ? Math.round((phase.completed_at - phase.started_at) * 10) / 10 + 's'
                          : '—';
                        const phaseIndex = dbPhaseStatus.indexOf(phase) + 1;
                        const startTime = phase.started_at ? new Date(phase.started_at * 1000).toLocaleString() : '—';
                        const endTime = phase.completed_at ? new Date(phase.completed_at * 1000).toLocaleString() : '—';

                        return (
                          <div
                            key={phase.id || `${db.database_name}-${phase.phase_name}`}
                            style={{
                              background: colors.panel,
                              border: '1px solid #2a2a3a',
                              borderRadius: '0.375rem',
                              padding: '0.5rem 0.75rem',
                              marginBottom: '0.25rem',
                            }}
                          >
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.375rem' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <span
                                  style={{
                                    fontSize: '0.6rem',
                                    color: TEXT_MUTED,
                                  }}
                                >
                                  #{phaseIndex}
                                </span>
                                <span
                                  style={{
                                    fontSize: '0.65rem',
                                    fontWeight: '600',
                                    color: TEXT_PRIMARY,
                                  }}
                                >
                                  {phase.phase_name}
                                </span>
                                <span
                                  style={{
                                    fontSize: '0.6rem',
                                    padding: '0.05rem 0.3rem',
                                    borderRadius: '0.2rem',
                                    background: phaseColor + '22',
                                    color: phaseColor,
                                    fontWeight: '600',
                                  }}
                                >
                                  {phase.status}
                                </span>
                              </div>
                              <div style={{ fontSize: '0.6rem', color: TEXT_MUTED }}>
                                {startTime} → {endTime}
                              </div>
                              <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                                {duration}
                              </div>
                            </div>
                            <div style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
                              {phase.records_count ? `Records: ${phase.records_count.toLocaleString()}` : 'Records: —'}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
