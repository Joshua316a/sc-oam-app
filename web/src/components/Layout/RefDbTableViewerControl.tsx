import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import {
  AgentInfo,
  GameBuildInfo,
  ExtractionDatabaseInfo,
  ExtractionJobInfo,
  ExtractionPhaseStatus,
  DatabaseTableInfo,
  DatabaseTableColumn,
  listAgents,
  listBuilds,
  listExtractionJobs,
  listAllDatabases,
  requestExtraction,
  loadDatabase,
  deleteDatabase,
  backupDatabase,
  restoreDatabase,
  purgeDatabases,
  closeDatabase,
  getAgentConfig,
  updateAgentConfig,
  deleteExtractionJob,
  getDatabasePhaseStatus,
  getDatabaseTables,
  getDatabaseTableRows,
  queryExtractionLogs,
  resetSystem,
} from '../../api';
import { getThemeColors } from '../../theme';

interface ReferenceDbControlProps {
  isDarkTheme?: boolean;
}

export function RefDbTableViewerControl({ isDarkTheme = true }: ReferenceDbControlProps) {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const PANEL_BG = colors.bg;
  const PANEL_BORDER = colors.accent;
  const TEXT_PRIMARY = colors.textPrimary;
  const TEXT_MUTED = colors.textMuted;
  const SUCCESS_COLOR = colors.success;
  const ERROR_COLOR = colors.error;
  const PENDING_COLOR = colors.pending;
  const ACCENT_ORANGE = colors.accent;

  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [builds, setBuilds] = useState<GameBuildInfo[]>([]);
  const [jobs, setJobs] = useState<ExtractionJobInfo[]>([]);
  const [databases, setDatabases] = useState<ExtractionDatabaseInfo[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<string>('');
  const [selectedEnvironment, setSelectedEnvironment] = useState<string>('');
  const [selectedBuild, setSelectedBuild] = useState<number | null>(null);
  const [selectedBuildRelease, setSelectedBuildRelease] = useState<string>('');
  const [isRequesting, setIsRequesting] = useState(false);
  const [requestMessage, setRequestMessage] = useState<string>('');
  const [requestError, setRequestError] = useState<string>('');
  const [autoExtractEnabled, setAutoExtractEnabled] = useState<Record<string, boolean>>({});
  const [loadingDb, setLoadingDb] = useState<{ env: string; dbName: string } | null>(null);
  const [openedDatabase, setOpenedDatabase] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [deletingDatabase, setDeletingDatabase] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [databaseAvailability, setDatabaseAvailability] = useState<Record<string, boolean>>({});
  const [agentConfig, setAgentConfig] = useState<{ pause_at_transition: boolean; pause_requested: boolean; auto_extract: Record<string, any>; game_root_path?: string } | null>(null);
  const [configLoading, setConfigLoading] = useState(false);
  const [pauseEnabled, setPauseEnabled] = useState(false);
  const [phaseStatus, setPhaseStatus] = useState<ExtractionPhaseStatus[]>([]);
  const [phaseStatusLoading, setPhaseStatusLoading] = useState(false);
  const [phaseStatusDb, setPhaseStatusDb] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  // ── Table Viewer State ──────────────────────────────────────────────
  const [dbTables, setDbTables] = useState<DatabaseTableInfo[]>([]);
  const [dbTablesLoading, setDbTablesLoading] = useState(false);
  const [dbTablesDb, setDbTablesDb] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [dbTableRows, setDbTableRows] = useState<any[]>([]);
  const [dbTableColumns, setDbTableColumns] = useState<DatabaseTableColumn[]>([]);
  const [dbTableLoading, setDbTableLoading] = useState(false);
  const [dbTablePage, setDbTablePage] = useState(1);
  const [dbTableTotalPages, setDbTableTotalPages] = useState(0);
  const [dbTableTotalCount, setDbTableTotalCount] = useState(0);
  const [dbTableSearch, setDbTableSearch] = useState('');
  const [dbTableName, setDbTableName] = useState<string>('');


  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [agentRes, buildRes, jobRes, dbRes] = await Promise.all([
        listAgents(),
        listBuilds(),
        listExtractionJobs(),
        listAllDatabases(),
      ]);
      setAgents(agentRes.agents);
      setBuilds(buildRes.builds);
      setJobs(jobRes.jobs);

      const openDb = dbRes?.find((d: any) => d.loaded_at || d.enabled);
      if (openDb) {
        setOpenedDatabase({ buildNumber: openDb.build_number, databaseName: openDb.database_name });
      } else if (openedDatabase) {
        setOpenedDatabase(null);
      }
    } catch (err) {
      console.error('Failed to load data:', err);
    }
  };

  const fetchAgentConfig = async (agentId: string) => {
    setConfigLoading(true);
    try {
      const cfg = await getAgentConfig(agentId);
      setAgentConfig(cfg);
    } catch (err) {
      console.error('Failed to fetch agent config:', err);
      setAgentConfig(null);
    } finally {
      setConfigLoading(false);
    }
  };

  const handleTogglePause = async () => {
    if (!selectedAgent || !agentConfig) return;
    const newVal = !agentConfig.pause_at_transition;
    try {
      await updateAgentConfig(selectedAgent, { pause_at_transition: newVal, pause_requested: false });
      setAgentConfig((prev) => prev ? {
        ...prev,
        pause_at_transition: newVal,
        pause_requested: false,
      } : { pause_at_transition: newVal, pause_requested: false, auto_extract: {}, game_root_path: undefined });
      setRequestMessage(`Pause at phase transition ${newVal ? 'enabled' : 'disabled'}.`);
    } catch (err: any) {
      setRequestError(err.message || 'Failed to update pause setting');
    }
  };

  const handleExtractNow = async (env: string, buildNumber: number | null) => {
    if (!selectedAgent || !env) return;
    setIsRequesting(true);
    setRequestMessage('');
    setRequestError('');
    const payload = {
      environment: env,
      build_number: buildNumber || undefined,
      force: false,
    };
    try {
      const result = await requestExtraction(selectedAgent, payload);
      setRequestMessage(result.message || 'Extraction requested');
      setSelectedBuild(null);
    } catch (err: any) {
      setRequestError(err.message || 'Failed to request extraction');
    } finally {
      setIsRequesting(false);
    }
  };

  const handleLoadDatabase = async (env: string, buildNumber: number | null, dbName: string) => {
    if (!env || !buildNumber) return;
    setLoadingDb({ env, dbName });
    try {
      await loadDatabase(buildNumber, dbName);
      setOpenedDatabase({ buildNumber, databaseName: dbName });
      setRequestMessage(`Database '${dbName}' loaded`);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to load database');
    } finally {
      setLoadingDb(false);
    }
  };

  const handleDeleteDatabase = async (env: string, buildNumber: number | null, dbName: string) => {
    if (!env || !buildNumber) return;
    setLoadingDb({ env, dbName });
    try {
      await deleteDatabase(buildNumber, dbName);
      setRequestMessage(`Database '${dbName}' deleted`);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to delete database');
    } finally {
      setLoadingDb(false);
    }
  };

  const handleBackupDatabase = async (buildNumber: number, databaseName: string) => {
    setLoadingDb({ env: '', dbName: databaseName });
    try {
      const result = await backupDatabase(buildNumber, databaseName);
      setRequestMessage(result.message);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to backup database');
    } finally {
      setLoadingDb(false);
    }
  };

  const handleRestoreDatabase = async (buildNumber: number, databaseName: string, backupFile: string) => {
    setLoadingDb({ env: '', dbName: databaseName });
    try {
      const result = await restoreDatabase(buildNumber, databaseName, backupFile);
      setRequestMessage(result.message);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to restore database');
    } finally {
      setLoadingDb(false);
    }
  };

  const handleDeleteDatabaseFromUI = async (buildNumber: number, databaseName: string) => {
    setLoadingDb({ env: '', dbName: databaseName });
    try {
      await deleteDatabase(buildNumber, dbName);
      setRequestMessage(`Database '${dbName}' deleted`);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to delete database');
    } finally {
      setLoadingDb(false);
    }
  };

  const handlePurgeDatabases = async () => {
    setIsResetting(true);
    try {
      const result = await purgeDatabases();
      setRequestMessage(result.message);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to purge databases');
    } finally {
      setIsResetting(false);
    }
  };

  const handleCloseDatabase = async () => {
    if (!openedDatabase) {
      setRequestError('No database is currently opened.');
      return;
    }
    try {
      await closeDatabase(openedDatabase.buildNumber, openedDatabase.databaseName);
      setOpenedDatabase(null);
      setRequestMessage(`Database '${openedDatabase.databaseName}' closed.`);
      await loadData();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to close database');
    }
  };

  const handleToggleDatabaseAvailability = async (dbName: string, currentlyEnabled: boolean) => {
    const newEnabled = !currentlyEnabled;
    setDatabaseAvailability((prev) => ({ ...prev, [dbName]: newEnabled }));
    setRequestMessage(`Database '${dbName}' is now ${newEnabled ? 'enabled (available)' : 'disabled (not available)'}.`);
  };

  const fetchPhaseStatus = async (buildNumber: number, databaseName: string) => {
    setPhaseStatusLoading(true);
    try {
      const result = await getDatabasePhaseStatus(buildNumber, databaseName);
      setPhaseStatus(result.phase_status || []);
      setPhaseStatusDb({ buildNumber, databaseName });
    } catch (err) {
      console.error('Failed to load phase status:', err);
      setPhaseStatus([]);
    } finally {
      setPhaseStatusLoading(false);
    }
  };

  const fetchDbTables = useCallback(async (buildNumber: number, databaseName: string) => {
    setDbTablesLoading(true);
    try {
      const result = await getDatabaseTables(buildNumber, databaseName);
      setDbTables(result.tables || []);
      setDbTablesDb({ buildNumber, databaseName });
    } catch (err) {
      console.error('Failed to load database tables:', err);
    } finally {
      setDbTablesLoading(false);
    }
  }, [getDatabaseTables, setDbTables, setDbTablesDb, setDbTablesLoading]);

  const fetchDbTableRows = useCallback(async (buildNumber: number, databaseName: string, tableName: string, page: number = 1) => {
    setDbTableLoading(true);
    try {
      const result = await getDatabaseTableRows(buildNumber, databaseName, tableName, page);
      setDbTableName(tableName);
      setDbTableRows(result.rows || []);
      setDbTableColumns(result.columns || []);
      setDbTablePage(result.page || 1);
      setDbTableTotalPages(result.total_pages || 0);
      setDbTableTotalCount(result.total_count || 0);
    } catch (err) {
      console.error('Failed to load table rows:', err);
    } finally {
      setDbTableLoading(false);
    }
  }, [getDatabaseTableRows, setDbTableName, setDbTableRows, setDbTableColumns, setDbTablePage, setDbTableTotalPages, setDbTableTotalCount, setDbTableLoading]);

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

  return (
    <div style={{
      position: 'absolute',
      top: '48px',
      left: '3%',
      right: '3%',
      bottom: '48px',
      overflowY: 'auto',
      overflowX: 'hidden',
      backgroundColor: colors.bg,
      color: colors.textPrimary,
      display: 'flex',
      flexDirection: 'column',
    }}
    >
      <DatabaseBrowserControl
        openedDatabase={openedDatabase}
        dbTables={dbTables}
        dbTablesLoading={dbTablesLoading}
        dbTablesDb={dbTablesDb}
        dbTableRows={dbTableRows}
        dbTableColumns={dbTableColumns}
        dbTableLoading={dbTableLoading}
        dbTablePage={dbTablePage}
        dbTableTotalPages={dbTableTotalPages}
        dbTableTotalCount={dbTableTotalCount}
        dbTableSearch={dbTableSearch}
        fetchDbTables={fetchDbTables}
        fetchDbTableRows={fetchDbTableRows}
        setDbTables={setDbTables}
        setDbTablesDb={setDbTablesDb}
        setDbTableRows={setDbTableRows}
        setDbTableColumns={setDbTableColumns}
        setDbTableName={setDbTableName}
        setDbTablePage={setDbTablePage}
        setDbTableTotalPages={setDbTableTotalPages}
        setDbTableTotalCount={setDbTableTotalCount}
        setDbTableSearch={setDbTableSearch}
        colors={colors}
      />
    </div>
  );
}

interface DatabaseBrowserControlProps {
  openedDatabase: { buildNumber: number; databaseName: string } | null;
  dbTables: DatabaseTableInfo[];
  dbTablesLoading: boolean;
  dbTablesDb: { buildNumber: number; databaseName: string } | null;
  dbTableRows: any[];
  dbTableColumns: DatabaseTableColumn[];
  dbTableLoading: boolean;
  dbTablePage: number;
  dbTableTotalPages: number;
  dbTableTotalCount: number;
  dbTableSearch: string;
  colors: ReturnType<typeof getThemeColors>;
  fetchDbTables: (buildNumber: number, databaseName: string) => Promise<void>;
  fetchDbTableRows: (buildNumber: number, databaseName: string, tableName: string, page: number) => Promise<void>;
  setDbTables: (tables: DatabaseTableInfo[]) => void;
  setDbTablesDb: (db: { buildNumber: number; databaseName: string } | null) => void;
  setDbTableRows: (rows: any[]) => void;
  setDbTableColumns: (columns: DatabaseTableColumn[]) => void;
  setDbTableName: (name: string) => void;
  setDbTablePage: (page: number) => void;
  setDbTableTotalPages: (pages: number) => void;
  setDbTableTotalCount: (count: number) => void;
  setDbTableSearch: (search: string) => void;
  colors: ReturnType<typeof getThemeColors>,
}

function DatabaseBrowserControl({
  openedDatabase,
  dbTables,
  dbTablesLoading,
  dbTablesDb,
  dbTableRows,
  dbTableColumns,
  dbTableLoading,
  dbTablePage,
  dbTableTotalPages,
  dbTableTotalCount,
  dbTableSearch,
  fetchDbTables,
  fetchDbTableRows,
  setDbTables,
  setDbTablesDb,
  setDbTableRows,
  setDbTableColumns,
  setDbTableName,
  setDbTablePage,
  setDbTableTotalPages,
  setDbTableTotalCount,
  setDbTableSearch,
  colors,
}: DatabaseBrowserControlProps) {
  const navigate = useNavigate();
  const [selectedTable, setSelectedTable] = useState<string>('');

  useEffect(() => {
    if (openedDatabase) {
      setDbTablesDb({ buildNumber: openedDatabase.buildNumber, databaseName: openedDatabase.databaseName });
      fetchDbTables(openedDatabase.buildNumber, openedDatabase.databaseName);
      setSelectedTable('');
      setDbTableRows([]);
      setDbTableColumns([]);
      setDbTablePage(1);
      setDbTableSearch('');
    }
  }, [openedDatabase, fetchDbTables]);

  const handleSelectTable = async (table: DatabaseTableInfo) => {
    setSelectedTable(table.name);
    setDbTableSearch('');
    if (dbTablesDb) {
      await fetchDbTableRows(dbTablesDb.buildNumber, dbTablesDb.databaseName, table.name, 1);
    }
  };

  const handlePrevPage = async () => {
    if (dbTablePage > 1 && dbTablesDb && selectedTable) {
      await fetchDbTableRows(dbTablesDb.buildNumber, dbTablesDb.databaseName, selectedTable, dbTablePage - 1);
    }
  };

  const handleNextPage = async () => {
    if (dbTablePage < dbTableTotalPages && dbTablesDb && selectedTable) {
      await fetchDbTableRows(dbTablesDb.buildNumber, dbTablesDb.databaseName, selectedTable, dbTablePage + 1);
    }
  };

  const formatCellValue = (val: any): string => {
    if (val === null || val === undefined) return '<null>';
    if (typeof val === 'string') {
      return val.length > 100 ? val.substring(0, 100) + '...' : val;
    }
    return String(val);
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
        <div style={{ fontSize: '0.7rem', color: colors.textMuted }}>
          Database Table Browser (Read-Only)
        </div>
        <button
          onClick={() => navigate('/refdb/manage')}
          style={{
            background: colors.panel,
            border: '1px solid #3a3a4a',
            borderRadius: '0.375rem',
            padding: '0.4rem 0.8rem',
            color: colors.textPrimary,
            cursor: 'pointer',
            fontSize: '0.75rem',
          }}
        >
          Select Database
        </button>
      </div>

      {!openedDatabase && (
        <div style={{ color: colors.textMuted, fontStyle: 'italic', padding: '1rem' }}>
          Select a database from the "Database Management" view to browse its tables.
        </div>
      )}

      {openedDatabase && dbTablesDb && (
        <>
          <div
            style={{
              background: colors.panel,
              border: '1px solid #2a2a3a',
              borderRadius: '0.5rem',
              padding: '0.75rem',
              marginBottom: '1rem',
            }}
          >
            <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginBottom: '0.25rem' }}>
              Database: {openedDatabase.databaseName} (Build {openedDatabase.buildNumber})
            </div>
            <div style={{ fontSize: '0.65rem', color: colors.textMuted }}>
              {dbTables.length} tables available
            </div>
          </div>

          {dbTablesLoading && (
            <div style={{ color: colors.textMuted, fontSize: '0.7rem', padding: '0.5rem 0' }}>
              Loading tables...
            </div>
          )}

          {!dbTablesLoading && dbTables.length === 0 && (
            <div style={{ color: colors.textMuted, fontStyle: 'italic', padding: '1rem' }}>
              No tables found in this database.
            </div>
          )}

          {!dbTablesLoading && dbTables.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginBottom: '1rem' }}>
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                <div style={{ fontSize: '0.65rem', color: colors.textMuted, minWidth: '120px' }}>
                  Select Table
                </div>
                <select
                  value={selectedTable}
                  onChange={(e) => {
                    const name = e.target.value;
                    setSelectedTable(name);
                    if (dbTablesDb && name) {
                      fetchDbTableRows(dbTablesDb.buildNumber, dbTablesDb.databaseName, name, 1);
                      setDbTableSearch('');
                    }
                  }}
                  style={{
                    flex: 1,
                    padding: '0.4rem 0.6rem',
                    background: colors.panel,
                    border: '1px solid #2a2a3a',
                    borderRadius: '0.375rem',
                    color: colors.textPrimary,
                    fontSize: '0.75rem',
                    fontFamily: 'monospace',
                  }}
                >
                  <option value="">— Select a table —</option>
                  {dbTables.map((table) => (
                    <option key={table.name} value={table.name}>
                      {table.name} ({table.row_count.toLocaleString()} rows)
                    </option>
                  ))}
                </select>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                <div style={{ fontSize: '0.65rem', color: colors.textMuted, minWidth: '120px' }}>
                  Search Content
                </div>
                <input
                  type="text"
                  value={dbTableSearch}
                  onChange={(e) => setDbTableSearch(e.target.value)}
                  placeholder="Filter rows…"
                  disabled={!selectedTable}
                  style={{
                    flex: 1,
                    padding: '0.4rem 0.6rem',
                    background: colors.panel,
                    border: '1px solid #2a2a3a',
                    borderRadius: '0.375rem',
                    color: colors.textPrimary,
                    fontSize: '0.75rem',
                    fontFamily: 'monospace',
                  }}
                />
              </div>
            </div>
          )}

          {selectedTable && (
            <div
              style={{
                background: colors.panel,
                border: '1px solid #2a2a3a',
                borderRadius: '0.5rem',
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  background: colors.bg,
                  borderBottom: '1px solid #2a2a3a',
                  padding: '0.5rem 0.75rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div style={{ fontSize: '0.65rem', fontWeight: '600', color: colors.textPrimary, fontFamily: 'monospace' }}>
                  {selectedTable}
                </div>
                <div style={{ fontSize: '0.6rem', color: colors.textMuted }}>
                  Page {dbTablePage} of {dbTableTotalPages} • {dbTableTotalCount.toLocaleString()} total rows
                </div>
              </div>

              {dbTableLoading && (
                <div style={{ color: colors.textMuted, fontSize: '0.7rem', padding: '1rem' }}>
                  Loading rows...
                </div>
              )}

              {!dbTableLoading && dbTableRows.length === 0 && (
                <div style={{ color: colors.textMuted, fontStyle: 'italic', padding: '1rem' }}>
                  {dbTableSearch
                    ? `No rows match search "${dbTableSearch}".`
                    : `No rows found in table '${selectedTable}'.`}
                </div>
              )}

              {!dbTableLoading && dbTableRows.length > 0 && (
                <div style={{ overflowX: 'auto', overflowY: 'auto', maxHeight: '400px' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.65rem' }}>
                    <thead>
                      <tr style={{ background: colors.panel, borderBottom: '1px solid #2a2a3a', position: 'sticky', top: 0, zIndex: 10 }}>
                        {dbTableColumns.map((col) => (
                          <th
                            key={col.name}
                            style={{
                              padding: '0.4rem 0.5rem',
                              color: colors.textMuted,
                              fontWeight: '600',
                              textAlign: 'left',
                              fontFamily: 'monospace',
                              fontSize: '0.65rem',
                              borderRight: '1px solid #2a2a3a',
                              whiteSpace: 'nowrap',
                            }}
                          >
                            {col.name}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {dbTableRows
                        .filter((row) => {
                          if (!dbTableSearch) return true;
                          const search = dbTableSearch.toLowerCase();
                          return dbTableColumns.some((col) => {
                            const val = row[col.name];
                            return val !== null && val !== undefined && String(val).toLowerCase().includes(search);
                          });
                        })
                        .map((row, rowIdx) => (
                          <tr
                            key={rowIdx}
                            style={{
                              borderBottom: '1px solid #1a1a2a',
                              background: rowIdx % 2 === 0 ? 'transparent' : '#12121a',
                            }}
                          >
                            {dbTableColumns.map((col) => (
                              <td
                                key={col.name}
                                style={{
                                  padding: '0.35rem 0.5rem',
                                  color: colors.textPrimary,
                                  fontFamily: 'monospace',
                                  fontSize: '0.65rem',
                                  borderRight: '1px solid #2a2a3a',
                                  maxWidth: '300px',
                                  overflow: 'hidden',
                                  textOverflow: 'ellipsis',
                                  whiteSpace: 'nowrap',
                                }}
                                title={formatCellValue(row[col.name])}
                              >
                                {formatCellValue(row[col.name])}
                              </td>
                            ))}
                          </tr>
                        ))}
                  </tbody>
                </table>
              </div>
              )}
            </div>
          )}
          
          {selectedTable && (
            <div style={{ marginTop: '1rem', display: 'flex', justifyContent: 'center', gap: '0.5rem' }}>
              <button
                onClick={handlePrevPage}
                disabled={dbTablePage <= 1 || !selectedTable}
                style={{
                  background: colors.panel,
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  padding: '0.4rem 0.8rem',
                  color: colors.textPrimary,
                  cursor: dbTablePage <= 1 || !selectedTable ? 'not-allowed' : 'pointer',
                  opacity: dbTablePage <= 1 || !selectedTable ? '0.5' : '1',
                  fontSize: '0.75rem',
                }}
              >
                ← Previous
              </button>
              <button
                onClick={handleNextPage}
                disabled={dbTablePage >= dbTableTotalPages || !selectedTable}
                style={{
                  background: colors.panel,
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  padding: '0.4rem 0.8rem',
                  color: colors.textPrimary,
                  cursor: dbTablePage >= dbTableTotalPages || !selectedTable ? 'not-allowed' : 'pointer',
                  opacity: dbTablePage >= dbTableTotalPages || !selectedTable ? '0.5' : '1',
                  fontSize: '0.75rem',
                }}
              >
                Next →
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
