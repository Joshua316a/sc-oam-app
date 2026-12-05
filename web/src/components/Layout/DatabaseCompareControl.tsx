import React, { useState, useEffect } from 'react';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import {
  listAllDatabases,
  compareDatabases,
  ExtractionDatabaseInfo,
} from '../../api';

// Theme colors
const PANEL_BG = '#0a0a0f';
const PANEL_BORDER = '#2a2a3a';
const TEXT_PRIMARY = '#e0e0e8';
const TEXT_MUTED = '#7a7a8a';
const SUCCESS_COLOR = '#4caf50';
const ERROR_COLOR = '#dc2626';
const WARNING_COLOR = '#ff9800';
const ACCENT_TEAL = '#009688';
const DANGER_COLOR = '#dc2626';

interface TableDiffRow {
  name: string;
  count_a: number;
  count_b: number;
  count_diff: number;
  only_in_a: number;
  only_in_b: number;
  common: number;
  status: 'identical' | 'added' | 'removed' | 'changed';
}

export function DatabaseCompareControl({ isDarkTheme = true }: { isDarkTheme?: boolean }) {
  const [databases, setDatabases] = useState<ExtractionDatabaseInfo[]>([]);
  const [databaseA, setDatabaseA] = useState<ExtractionDatabaseInfo | null>(null);
  const [databaseB, setDatabaseB] = useState<ExtractionDatabaseInfo | null>(null);
  const [comparison, setComparison] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [comparing, setComparing] = useState(false);

  useEffect(() => {
    loadDatabases();
  }, []);

  const loadDatabases = async () => {
    try {
      const result = await listAllDatabases();
      setDatabases(result.databases || []);
      // Auto-select first two databases if available
      if (result.databases && result.databases.length >= 2) {
        setDatabaseA(result.databases[0]);
        setDatabaseB(result.databases[1]);
        runComparison();
      }
    } catch (err) {
      setError(`Failed to load databases: ${err.message}`);
      console.error('Load databases error:', err);
    }
  };

  const runComparison = async () => {
    if (!databaseA || !databaseB) return;
    setComparing(true);
    setError(null);
    try {
      const result = await compareDatabases(
        databaseA.build_number,
        databaseA.database_name,
        databaseB.build_number,
        databaseB.database_name,
      );
      setComparison(result);
    } catch (err) {
      setError(`Comparison failed: ${err.message}`);
      console.error('Compare databases error:', err);
    } finally {
      setComparing(false);
    }
  };

  const handleDatabaseAChange = (db: ExtractionDatabaseInfo | null) => {
    setDatabaseA(db);
    if (db && databaseB && db.build_number === databaseB.build_number && db.database_name === databaseB.database_name) {
      setDatabaseB(null);
    }
    runComparison();
  };

  const handleDatabaseBChange = (db: ExtractionDatabaseInfo | null) => {
    setDatabaseB(db);
    if (db && databaseA && db.build_number === databaseA.build_number && db.database_name === databaseA.database_name) {
      setDatabaseA(null);
    }
    runComparison();
  };

  const tableStatus = (row: any): string => {
    if (row.only_in_a > 0 && row.only_in_b > 0) return 'changed';
    if (row.only_in_a > 0) return 'removed';
    if (row.only_in_b > 0) return 'added';
    return 'identical';
  };

  const statusColor = (status: string): string => {
    switch (status) {
      case 'identical': return SUCCESS_COLOR;
      case 'added': return ACCENT_TEAL;
      case 'removed': return DANGER_COLOR;
      case 'changed': return WARNING_COLOR;
      default: return TEXT_MUTED;
    }
  };

  if (!databases || databases.length === 0) {
    return (
      <CollapsibleGroupBox title="Database Comparison" icon="📊" width="95%" isDarkTheme={isDarkTheme}>
        <div style={{ padding: '1rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>
          No databases available. Extract a database first from the Control Pane.
        </div>
      </CollapsibleGroupBox>
    );
  }

  return (
    <CollapsibleGroupBox title="Database Comparison" icon="📊" width="95%" isDarkTheme={isDarkTheme}>
      <div style={{ padding: '1rem' }}>
        {/* Database Selection */}
        <div style={{
          display: 'flex',
          gap: '1rem',
          marginBottom: '1rem',
          flexWrap: 'wrap',
        }}>
          <div style={{ flex: 1, minWidth: '250px' }}>
            <div style={{ fontSize: '0.7rem', color: TEXT_MUTED, marginBottom: '0.25rem' }}>
              Database A (baseline)
            </div>
            <select
              value={databaseA?.database_name || ''}
              onChange={(e) => {
                const db = databases.find(d => d.database_name === e.target.value);
                handleDatabaseAChange(db || null);
              }}
              style={{
                width: '100%',
                padding: '0.4rem',
                background: '#1a1a2a',
                border: `1px solid ${PANEL_BORDER}`,
                borderRadius: '0.375rem',
                color: TEXT_PRIMARY,
                fontSize: '0.75rem',
              }}
            >
              <option value="">Select database...</option>
              {databases.map(db => (
                <option key={`${db.build_number}-${db.database_name}`} value={db.database_name}>
                  {db.database_name} (Build {db.build_number})
                </option>
              ))}
            </select>
          </div>
          <div style={{ flex: 1, minWidth: '250px' }}>
            <div style={{ fontSize: '0.7rem', color: TEXT_MUTED, marginBottom: '0.25rem' }}>
              Database B (comparison)
            </div>
            <select
              value={databaseB?.database_name || ''}
              onChange={(e) => {
                const db = databases.find(d => d.database_name === e.target.value);
                handleDatabaseBChange(db || null);
              }}
              style={{
                width: '100%',
                padding: '0.4rem',
                background: '#1a1a2a',
                border: `1px solid ${PANEL_BORDER}`,
                borderRadius: '0.375rem',
                color: TEXT_PRIMARY,
                fontSize: '0.75rem',
              }}
            >
              <option value="">Select database...</option>
              {databases.map(db => (
                <option key={`${db.build_number}-${db.database_name}`} value={db.database_name}>
                  {db.database_name} (Build {db.build_number})
                </option>
              ))}
            </select>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button
              onClick={runComparison}
              disabled={comparing || !databaseA || !databaseB}
              style={{
                background: comparing ? '#1a1a2a' : ACCENT_TEAL,
                color: isDarkTheme ? '#0a0a0f' : '#ffffff',
                border: 'none',
                borderRadius: '0.375rem',
                padding: '0.5rem 1rem',
                fontSize: '0.75rem',
                fontWeight: '600',
                cursor: comparing ? 'not-allowed' : 'pointer',
                marginTop: '1.75rem',
              }}
            >
              {comparing ? 'Comparing...' : 'Compare Databases'}
            </button>
          </div>
        </div>

        {error && (
          <div style={{
            background: '#3a1a1a',
            border: `1px solid ${DANGER_COLOR}`,
            borderRadius: '0.375rem',
            padding: '0.75rem',
            marginBottom: '1rem',
            color: '#ff5f5f',
            fontSize: '0.7rem',
          }}>
            <div style={{ fontWeight: '600', marginBottom: '0.25rem' }}>Comparison Error</div>
            <div>{error}</div>
          </div>
        )}

        {!comparison && (
          <div style={{ color: TEXT_MUTED, fontStyle: 'italic', padding: '1rem' }}>
            Select two databases to compare their table contents.
          </div>
        )}

        {comparison && (
          <>
            <div style={{
              display: 'flex',
              gap: '1rem',
              marginBottom: '1rem',
              fontSize: '0.7rem',
              color: TEXT_MUTED,
            }}>
              <div style={{ flex: 1 }}>
                <strong>Database A:</strong> {comparison.database_a.database_name} (Build {comparison.database_a.build_number})
              </div>
              <div style={{ flex: 1 }}>
                <strong>Database B:</strong> {comparison.database_b.database_name} (Build {comparison.database_b.build_number})
              </div>
            </div>

            <div style={{
              background: '#1a1a2a',
              border: `1px solid ${PANEL_BORDER}`,
              borderRadius: '0.375rem',
              overflow: 'auto',
              maxHeight: '600px',
            }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.7rem' }}>
                <thead>
                  <tr style={{ background: '#12121a', borderBottom: '1px solid #2a2a3a' }}>
                    <th style={{ padding: '0.5rem', textAlign: 'left', color: TEXT_MUTED }}>Table</th>
                    <th style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>Count A</th>
                    <th style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>Count B</th>
                    <th style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>Diff</th>
                    <th style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>Only A</th>
                    <th style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>Only B</th>
                    <th style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>Common</th>
                    <th style={{ padding: '0.5rem', textAlign: 'left', color: TEXT_MUTED }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(comparison.tables || {}).map(([tableName, stats]: [string, any]) => {
                    const status = tableStatus(stats);
                    return (
                      <tr
                        key={tableName}
                        style={{
                          borderBottom: '1px solid #1a1a2a',
                          background: status === 'identical' ? 'transparent' : '#12121a',
                        }}
                      >
                        <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontFamily: 'monospace' }}>
                          {tableName}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_PRIMARY }}>
                          {stats.count_a?.toLocaleString() || '0'}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_PRIMARY }}>
                          {stats.count_b?.toLocaleString() || '0'}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_PRIMARY }}>
                          {stats.count_diff?.toLocaleString() || '0'}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'right', color: DANGER_COLOR }}>
                          {stats.only_in_a?.toLocaleString() || '0'}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'right', color: ACCENT_TEAL }}>
                          {stats.only_in_b?.toLocaleString() || '0'}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'right', color: TEXT_MUTED }}>
                          {stats.common?.toLocaleString() || '0'}
                        </td>
                        <td style={{ padding: '0.5rem', textAlign: 'left' }}>
                          <span style={{
                            display: 'inline-block',
                            padding: '0.1rem 0.4rem',
                            borderRadius: '0.2rem',
                            background: statusColor(status) + '22',
                            color: statusColor(status),
                            fontSize: '0.65rem',
                            border: `1px solid ${statusColor(status)}55`,
                          }}>
                            {status}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {Object.entries(comparison.tables || {}).some(([_, stats]: [string, any]) => {
              const s = tableStatus(stats);
              return s !== 'identical';
            }) && (
              <div style={{ marginTop: '1rem', padding: '0.75rem', background: '#1a1a2a', borderRadius: '0.375rem', border: `1px solid ${PANEL_BORDER}` }}>
                <div style={{ fontSize: '0.7rem', color: TEXT_MUTED, marginBottom: '0.5rem' }}>
                  Legend:
                </div>
                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                    <span style={{ display: 'inline-block', width: '0.5rem', height: '0.5rem', background: SUCCESS_COLOR, borderRadius: '0.125rem' }} />
                    Identical
                  </span>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                    <span style={{ display: 'inline-block', width: '0.5rem', height: '0.5rem', background: ACCENT_TEAL, borderRadius: '0.125rem' }} />
                    Added in B
                  </span>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                    <span style={{ display: 'inline-block', width: '0.5rem', height: '0.5rem', background: DANGER_COLOR, borderRadius: '0.125rem' }} />
                    Removed in B
                  </span>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                    <span style={{ display: 'inline-block', width: '0.5rem', height: '0.5rem', background: WARNING_COLOR, borderRadius: '0.125rem' }} />
                    Changed
                  </span>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </CollapsibleGroupBox>
  );
}
