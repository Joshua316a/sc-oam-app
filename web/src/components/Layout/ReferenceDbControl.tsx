import React, { useState, useEffect } from 'react';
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

export function ReferenceDbControl({ isDarkTheme = true }: ReferenceDbControlProps) {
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

  const navigate = useNavigate();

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
      localStorage.setItem('oam_opened_database', JSON.stringify({ databaseName: dbName, buildNumber }));
      window.dispatchEvent(new CustomEvent('oam_opened_database_changed', { detail: { databaseName: dbName, buildNumber } }));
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
      localStorage.removeItem('oam_opened_database');
      window.dispatchEvent(new CustomEvent('oam_opened_database_changed', { detail: null }));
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

  const fetchDbTables = async (buildNumber: number, databaseName: string) => {
    setDbTablesLoading(true);
    try {
      const result = await getDatabaseTables(buildNumber, databaseName);
      setDbTables(result.tables || []);
      setDbTablesDb(db);
    } catch (err) {
      console.error('Failed to load database tables:', err);
    } finally {
      setDbTablesLoading(false);
    }
  };

  const fetchDbTableRows = async (buildNumber: number, databaseName: string, tableName: string, page: number = 1) => {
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


  return (
    <>
      <div style={{
        position: 'absolute',
        top: '64px',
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
        <div style={{ width: '100%' }}>
          {requestMessage && (
            <div
              style={{
                background: '#4caf5022',
                border: '1px solid #4caf5055',
                color: colors.success,
                padding: '0.75rem 1rem',
                borderRadius: '0.5rem',
                marginBottom: '1rem',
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
                color: colors.error,
                padding: '0.75rem 1rem',
                borderRadius: '0.5rem',
                marginBottom: '1rem',
                fontSize: '0.875rem',
              }}
            >
              ❌ {requestError}
            </div>
          )}
          {/* Landing Page Cards - Full width grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '0.5rem', marginTop: '1rem' }}>
            <div
              style={{ background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', padding: '1rem', display: 'flex', flexDirection: 'column', cursor: 'pointer' }}
              onClick={() => navigate('/refdb/create')}
            >
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>🗄️</div>
              <div style={{ fontSize: '0.7rem', fontWeight: '600', color: colors.textPrimary }}>Create Database</div>
              <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>Extract and register a new reference database</div>
              <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginTop: 'auto' }}>Click to open →</div>
            </div>
            <div
              style={{ background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', padding: '1rem', display: 'flex', flexDirection: 'column', cursor: 'pointer' }}
              onClick={() => navigate('/refdb/manage')}
            >
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>📂</div>
              <div style={{ fontSize: '0.7rem', fontWeight: '600', color: colors.textPrimary }}>Manage Database</div>
              <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>Open, close, enable/disable existing databases</div>
              <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginTop: 'auto' }}>Click to open →</div>
            </div>
            <div
              style={{ background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', padding: '1rem', display: 'flex', flexDirection: 'column', cursor: 'pointer' }}
              onClick={() => navigate('/refdb/backup-restore')}
            >
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>💾</div>
              <div style={{ fontSize: '0.7rem', fontWeight: '600', color: colors.textPrimary }}>Backup & Restore</div>
              <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>Backup to SQLite file, restore from backup</div>
              <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginTop: 'auto' }}>Click to open →</div>
            </div>
            <div
              style={{ background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', padding: '1rem', display: 'flex', flexDirection: 'column', cursor: 'pointer' }}
              onClick={() => navigate('/refdb/table-viewer')}
            >
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>🔍</div>
              <div style={{ fontSize: '0.7rem', fontWeight: '600', color: colors.textPrimary }}>Table Viewer</div>
              <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>Browse table content of open database</div>
              <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginTop: 'auto' }}>Click to open →</div>
            </div>
            <div
              style={{ background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', padding: '1rem', display: 'flex', flexDirection: 'column', cursor: 'pointer' }}
              onClick={() => navigate('/refdb/log-viewer')}
            >
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>📋</div>
              <div style={{ fontSize: '0.7rem', fontWeight: '600', color: colors.textPrimary }}>Log Viewer</div>
              <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>View extraction job logs</div>
              <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginTop: 'auto' }}>Click to open →</div>
            </div>
            <div
              style={{ background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', padding: '1rem', display: 'flex', flexDirection: 'column', cursor: 'pointer' }}
              onClick={() => navigate('/refdb/phase-status')}
            >
              <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>📊</div>
              <div style={{ fontSize: '0.7rem', fontWeight: '600', color: colors.textPrimary }}>Phase Status</div>
              <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>View extraction phase status per database</div>
              <div style={{ fontSize: '0.65rem', color: colors.textMuted, marginTop: 'auto' }}>Click to open →</div>
            </div>
          </div>

          <div style={{ marginTop: '2rem', padding: '1rem', background: colors.panel, border: '1px solid #2a2a3a', borderRadius: '0.5rem' }}>
            <div style={{ fontSize: '0.7rem', color: colors.textMuted, fontWeight: '600', marginBottom: '0.25rem' }}>
              About Reference DB
            </div>
            <div style={{ fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.4' }}>
              The Reference DB Control manages extracted Star Citizen databases built from .p4k archives.
              Each database is tagged with release_version-environment-build_number for grouping and lookup.
              <br /><br />
              <strong>Create Database</strong> - Extract and register a new reference database<br />
              <strong>Manage Database</strong> - Open, close, enable/disable existing databases<br />
              <strong>Backup & Restore</strong> - Backup to SQLite file, restore from backup<br />
              <strong>Table Viewer</strong> - Browse table content of open database<br />
              <strong>Log Viewer</strong> - View extraction job logs<br />
              <strong>Phase Status</strong> - View extraction phase status per database
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
