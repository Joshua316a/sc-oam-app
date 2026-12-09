import React, { useState, useEffect, useRef } from 'react';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import {
  AgentInfo,
  ExtractionDatabaseInfo,
  GameBuildInfo,
  listAllDatabases,
  listAgents,
  listBuilds,
  loadDatabase,
  closeDatabase,
  deleteDatabase,
} from '../../api';
import { getThemeColors } from '../../theme';
import {
  filterDatabases,
  getUniqueReleaseVersions,
  getUniqueEnvironments,
  getEnabledDatabases,
  getEnabledColor,
  getEnabledLabel,
} from '../../utils/databaseGrouping';

interface RefDbManageControlProps {
  isDarkTheme?: boolean;
}

export function RefDbManageControl({ isDarkTheme = true }: RefDbManageControlProps): JSX.Element {
  const themeColors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const accentOrange = themeColors.accent;
  const successColor = themeColors.success;
  const textPrimary = themeColors.textPrimary;
  const textMuted = themeColors.textMuted;
  const errorColor = themeColors.error;

  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [builds, setBuilds] = useState<GameBuildInfo[]>([]);
  const [allDatabases, setAllDatabases] = useState<ExtractionDatabaseInfo[]>([]);
  const [databases, setDatabases] = useState<ExtractionDatabaseInfo[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<string>('');
  const [selectedEnvironment, setSelectedEnvironment] = useState<string>('');
  const [selectedBuild, setSelectedBuild] = useState<number | null>(null);
  const [pauseEnabled, setPauseEnabled] = useState(false);
  const [openedDatabase, setOpenedDatabase] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [deletingDatabase, setDeletingDatabase] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [databaseAvailability, setDatabaseAvailability] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(false);
  const [requestMessage, setRequestMessage] = useState<string>('');
  const [requestError, setRequestError] = useState<string>('');
  const [releaseFilter, setReleaseFilter] = useState<string>('');
  const [environmentFilter, setEnvironmentFilter] = useState<string>('');

  useEffect(() => {
    loadAllData();
  }, []);

  const prevOpenedDb = useRef(openedDatabase);
  useEffect(() => {
    if (prevOpenedDb.current !== null && openedDatabase === null) {
      loadAllData();
    }
    prevOpenedDb.current = openedDatabase;
  }, [openedDatabase]);

  const loadAllData = async () => {
    try {
      const [agentRes, buildRes, dbRes] = await Promise.all([
        listAgents(),
        listBuilds(),
        listAllDatabases(),
      ]);
      setAgents(agentRes.agents);
      setBuilds(buildRes.builds);
      const dbs = Array.isArray(dbRes) ? dbRes : [];
      setAllDatabases(dbs);
      refreshFilteredDatabases(dbs);

      const openDb = dbs.find((d: any) => d.loaded_at);
      if (openDb) {
        setOpenedDatabase({ buildNumber: openDb.build_number, databaseName: openDb.database_name });
      } else {
        setOpenedDatabase(null);
      }
    } catch (err) {
      console.error('Failed to load data:', err);
    }
  };

  const gameAgents = agents.filter((a) => a.agent_type === 'gameagnt');

  const agentById = (id: string) => agents.find((a) => a.agent_id === id);

  const environmentsForAgent = (agentId: string): string[] => {
    const agent = agentById(agentId);
    if (!agent) return [];
    return (
      agent.capabilities
        .filter((c: string) => c.startsWith('game-env:'))
        .map((c: string) => c.replace('game-env:', ''))
    ) || [];
  };

  const buildsForEnvironment = (environment: string): GameBuildInfo[] => {
    return builds.filter((b) => b.environment === environment);
  };

  const isDatabaseOpen = (db: ExtractionDatabaseInfo): boolean => {
    if (!openedDatabase) return false;
    return openedDatabase.buildNumber === db.build_number && openedDatabase.databaseName === db.database_name;
  };

  // Filter to enabled databases only, then apply release/environment filters
  const refreshFilteredDatabases = (dbs: ExtractionDatabaseInfo[]) => {
    const enabled = dbs.filter((db) => db.enabled);
    const filtered = filterDatabases(enabled, {
      release_version: releaseFilter || undefined,
      environment: environmentFilter || undefined,
    });
    setDatabases(filtered);
  };

  useEffect(() => {
    refreshFilteredDatabases(allDatabases);
  }, [allDatabases, releaseFilter, environmentFilter]);

  const handleOpenDatabase = async (dbName: string, buildNumber: number | null, environment: string) => {
    if (!buildNumber || !environment) return;
    setLoading(true);
    try {
      await loadDatabase(buildNumber, dbName);
      setOpenedDatabase({ buildNumber, databaseName: dbName });
      localStorage.setItem('oam_opened_database', JSON.stringify({ databaseName: dbName, buildNumber }));
      window.dispatchEvent(new CustomEvent('oam_opened_database_changed', { detail: { databaseName: dbName, buildNumber } }));
      setRequestMessage(`Database '${dbName}' loaded`);
      loadAllData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to load database');
    } finally {
      setLoading(false);
    }
  };

  const handleCloseDatabase = async () => {
    if (!openedDatabase) {
      setRequestError('No database is currently opened.');
      return;
    }
    setLoading(true);
    try {
      await closeDatabase(openedDatabase.buildNumber, openedDatabase.databaseName);
      setOpenedDatabase(null);
      localStorage.removeItem('oam_opened_database');
      window.dispatchEvent(new CustomEvent('oam_opened_database_changed', { detail: null }));
      setRequestMessage(`Database '${openedDatabase.databaseName}' closed.`);
      loadAllData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to close database');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteDatabase = async (env: string, buildNumber: number | null, dbName: string) => {
    if (!env || !buildNumber) return;
    setLoading(true);
    try {
      await deleteDatabase(buildNumber, dbName);
      setRequestMessage(`Database '${dbName}' deleted`);
      loadAllData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to delete database');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleDatabaseAvailability = async (dbName: string, currentlyEnabled: boolean) => {
    const newEnabled = !currentlyEnabled;
    setDatabaseAvailability((prev) => ({ ...prev, [dbName]: newEnabled }));
    setRequestMessage(
      `Database '${dbName}' is now ${newEnabled ? 'enabled (available)' : 'disabled (not available)'}.`
    );
  };

  // Derive unique filter options from ALL databases
  const uniqueReleaseVersions = getUniqueReleaseVersions(allDatabases);
  const uniqueEnvironments = getUniqueEnvironments(allDatabases);

  const handleTogglePause = async () => {
    setRequestMessage('Pause toggle requires agent selection in Create Database');
  };

  return (
    <CollapsibleGroupBox title="Manage Database" icon="📂" width="95%">
      <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'flex-end', marginBottom: '0.5rem' }}>
        {/* Release Filter */}
        <div style={{ minWidth: '140px' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Release Filter
          </div>
          <select
            value={releaseFilter}
            onChange={(e) => setReleaseFilter(e.target.value)}
            style={{
              width: '100%',
              padding: '0.4rem',
              background: themeColors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.375rem',
              color: textPrimary,
              fontSize: '0.8rem',
            }}
          >
            <option value="">All Releases</option>
            {uniqueReleaseVersions.map((rv) => (
              <option key={rv} value={rv}>
                {rv}
              </option>
            ))}
          </select>
        </div>
        {/* Environment Filter */}
        <div style={{ minWidth: '140px' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Environment Filter
          </div>
          <select
            value={environmentFilter}
            onChange={(e) => setEnvironmentFilter(e.target.value)}
            style={{
              width: '100%',
              padding: '0.4rem',
              background: themeColors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.375rem',
              color: textPrimary,
              fontSize: '0.8rem',
            }}
          >
            <option value="">All Environments</option>
            {uniqueEnvironments.map((env) => (
              <option key={env} value={env}>
                {env}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading && (
        <div style={{ color: textMuted, fontSize: '0.7rem', padding: '0.5rem 0' }}>
          Loading…
        </div>
        )}

      {databases.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.5rem' }}>
          {databases.map((db) => {
            const release = db.release_version || 'unknown';
            const isEnabled = db.enabled;
            const isOpen = isDatabaseOpen(db);
            return (
              <div
                key={db.database_name}
                style={{
                  background: themeColors.bg,
                  border: isOpen ? '2px solid #ff6b2c' : isEnabled ? '2px solid #4caf50' : '1px solid #2a2a3a',
                  borderRadius: '0.5rem',
                  padding: '0.6rem',
                  marginBottom: '0.3rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem', flex: 1, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '0.7rem', color: textPrimary, fontWeight: '600' }}>{release}</span>
                  {isOpen && (
                    <span
                      style={{
                        display: 'inline-block',
                        padding: '0.1rem 0.4rem',
                        borderRadius: '0.25rem',
                        fontSize: '0.6rem',
                        fontWeight: '600',
                        background: accentOrange + '22',
                        color: accentOrange,
                        border: '1px solid ' + accentOrange + '55',
                        textTransform: 'uppercase',
                        letterSpacing: '0.05em',
                      }}
                    >
                      Active
                    </span>
                  )}
                  {isEnabled && !isOpen && (
                    <span
                      style={{
                        display: 'inline-block',
                        padding: '0.1rem 0.4rem',
                        borderRadius: '0.25rem',
                        fontSize: '0.6rem',
                        fontWeight: '600',
                        background: successColor + '22',
                        color: successColor,
                        border: '1px solid ' + successColor + '55',
                        textTransform: 'uppercase',
                        letterSpacing: '0.05em',
                      }}
                    >
                      Enabled
                    </span>
                  )}
                  <span style={{ fontSize: '0.65rem', color: textMuted }}>{db.environment}</span>
                  <span style={{ fontSize: '0.65rem', color: textMuted }}>{db.build_number}</span>
                  <span style={{ fontSize: '0.6rem', color: textMuted }}>{db.extracted_at || '—'}</span>
                </div>
                <div style={{ display: 'flex', gap: '0.2rem', flexWrap: 'wrap' }}>
                  {deletingDatabase?.databaseName === db.database_name && deletingDatabase?.buildNumber === db.build_number ? (
                    <button
                      disabled={true}
                      style={{
                        background: themeColors.panelBorder,
                        color: '#4a4a5a',
                        border: '1px solid #3a3a4a',
                        borderRadius: '0.25rem',
                        padding: '0.2rem 0.4rem',
                        fontSize: '0.65rem',
                        cursor: 'not-allowed',
                      }}
                    >
                      Deleting…
                    </button>
                  ) : (
                    <>
                      {isOpen ? (
                        <button
                          onClick={() => handleCloseDatabase()}
                          disabled={loading}
                          style={{
                            background: loading ? themeColors.bg : errorColor,
                            color: loading ? '#4a4a5a' : '#ffffff',
                            border: 'none',
                            borderRadius: '0.25rem',
                            padding: '0.2rem 0.4rem',
                            fontSize: '0.65rem',
                            fontWeight: '600',
                            cursor: loading ? 'not-allowed' : 'pointer',
                          }}
                        >
                          Close
                        </button>
                      ) : (
                        <button
                          onClick={() => handleOpenDatabase(db.database_name, db.build_number, db.environment)}
                          disabled={loading}
                          style={{
                            background: loading ? themeColors.bg : accentOrange,
                            color: loading ? '#4a4a5a' : themeColors.bg,
                            border: 'none',
                            borderRadius: '0.25rem',
                            padding: '0.2rem 0.4rem',
                            fontSize: '0.65rem',
                            fontWeight: '600',
                            cursor: loading ? 'not-allowed' : 'pointer',
                          }}
                        >
                          Open
                        </button>
                      )}
                      <button
                        onClick={() => setDeletingDatabase({ buildNumber: db.build_number, databaseName: db.database_name })}
                        disabled={loading}
                        style={{
                          background: loading ? themeColors.bg : errorColor,
                          color: loading ? '#4a4a5a' : '#ffffff',
                          border: 'none',
                          borderRadius: '0.25rem',
                          padding: '0.2rem 0.4rem',
                          fontSize: '0.65rem',
                          cursor: loading ? 'not-allowed' : 'pointer',
                        }}
                      >
                        Delete
                      </button>
                    </>
                  )}
                  {deletingDatabase?.databaseName === db.database_name && deletingDatabase?.buildNumber === db.build_number && (
                    <div style={{ display: 'flex', gap: '0.2rem', marginTop: '0.2rem' }}>
                      <button
                        onClick={() => {
                          setDeletingDatabase(null);
                          handleDeleteDatabase('', db.build_number, db.database_name);
                        }}
                        disabled={loading}
                        style={{
                          background: loading ? themeColors.bg : errorColor,
                          color: loading ? '#4a4a5a' : '#ffffff',
                          border: 'none',
                          borderRadius: '0.25rem',
                          padding: '0.2rem 0.4rem',
                          fontSize: '0.6rem',
                          cursor: loading ? 'not-allowed' : 'pointer',
                        }}
                      >
                        Confirm Delete
                      </button>
                      <button
                        onClick={() => setDeletingDatabase(null)}
                        disabled={loading}
                        style={{
                          background: loading ? themeColors.bg : themeColors.panelBorder,
                          color: loading ? '#4a4a5a' : textPrimary,
                          border: '1px solid #3a3a4a',
                          borderRadius: '0.25rem',
                          padding: '0.2rem 0.4rem',
                          fontSize: '0.6rem',
                          cursor: loading ? 'not-allowed' : 'pointer',
                        }}
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
      {databases.length === 0 && !loading && (
        <div style={{ color: textMuted, fontStyle: 'italic', padding: '1rem' }}>
          No enabled databases available.
        </div>
      )}

      <div style={{ marginTop: '1rem', padding: '1rem 0', borderTop: '1px solid #2a2a3a' }}>
        <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.5rem' }}>
          Manage database availability for Open:
        </div>
        {databases.length === 0 ? (
          <div style={{ color: textMuted, fontStyle: 'italic', padding: '1rem' }}>
            No databases available to configure.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {databases.map((db) => {
              const isEnabled = databaseAvailability[db.database_name] !== false;
              return (
                <div
                  key={db.database_name}
                  style={{
                    background: themeColors.bg,
                    border: '1px solid #2a2a3a',
                    borderRadius: '0.5rem',
                    padding: '0.6rem 0.75rem',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.125rem', flex: 1 }}>
                    <span style={{ color: textPrimary, fontWeight: '600' }}>
                      {db.database_name}
                    </span>
                    <span style={{ fontSize: '0.65rem', color: textMuted }}>
                      {db.environment} • Build {db.build_number}
                    </span>
                  </div>
                  <button
                    onClick={() => handleToggleDatabaseAvailability(db.database_name, isEnabled)}
                    style={{
                      background: isEnabled ? themeColors.panelBorder : themeColors.bg,
                      border: `1px solid ${themeColors.panelBorder}`,
                      borderRadius: '0.375rem',
                      padding: '0.3rem 0.6rem',
                      color: isEnabled ? errorColor : successColor,
                      cursor: 'pointer',
                      fontSize: '0.7rem',
                      fontWeight: '600',
                    }}
                  >
                    {isEnabled ? 'Disable' : 'Enable'}
                  </button>
                  <span style={{ fontSize: '0.65rem', color: textMuted }}>
                    {isEnabled ? 'Available' : 'Disabled'}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {requestMessage && (
        <div
          style={{
            background: '#4caf5022',
            border: '1px solid #4caf5055',
            color: successColor,
            padding: '0.75rem 1rem',
            borderRadius: '0.5rem',
            marginTop: '0.5rem',
            fontSize: '0.875rem',
          }}
        >
          ✅ {requestMessage}
        </div>
      )}
      {requestError && (
        <div
          style={{
            background: '#f4433622',
            border: '1px solid #f4433655',
            color: errorColor,
            padding: '0.75rem 1rem',
            borderRadius: '0.5rem',
            marginTop: '0.5rem',
            fontSize: '0.875rem',
          }}
        >
          ❌ {requestError}
        </div>
      )}
    </CollapsibleGroupBox>
  );
}
