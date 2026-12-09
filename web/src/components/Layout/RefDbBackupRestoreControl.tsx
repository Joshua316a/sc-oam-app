import React, { useState, useEffect } from 'react';
import {
  ExtractionDatabaseInfo,
  listAllDatabases,
  backupDatabase,
  restoreDatabase,
  deleteDatabase,
  purgeDatabases,
} from '../../api';
import { getThemeColors } from '../../theme';
import {
  filterDatabases,
  getUniqueReleaseVersions,
  getUniqueEnvironments,
  getEnabledColor,
  getEnabledLabel,
  formatDatabaseTag,
} from '../../utils/databaseGrouping';

interface RefDbBackupRestoreControlProps {
  isDarkTheme?: boolean;
}

export function RefDbBackupRestoreControl({ isDarkTheme = true }: RefDbBackupRestoreControlProps): JSX.Element {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const DANGER_COLOR = colors.error;
  const ACCENT_ORANGE = colors.accent;
  const TEXT_PRIMARY = colors.textPrimary;
  const TEXT_MUTED = colors.textMuted;

  const [allDatabases, setAllDatabases] = useState<ExtractionDatabaseInfo[]>([]);
  const [purgeConfirmOpen, setPurgeConfirmOpen] = useState(false);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [dbToDelete, setDbToDelete] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [backupFile, setBackupFile] = useState<string>('');
  const [restoreFile, setRestoreFile] = useState<string>('');
  const [selectedForRestore, setSelectedForRestore] = useState<{ buildNumber: number; databaseName: string } | null>(null);
  const [backupLoading, setBackupLoading] = useState<Record<string, boolean>>({});
  const [restoreLoading, setRestoreLoading] = useState<Record<string, boolean>>({});
  const [requestMessage, setRequestMessage] = useState<string>('');
  const [requestError, setRequestError] = useState<string>('');
  const [isResetting, setIsResetting] = useState(false);
  const [viewMode, setViewMode] = useState<'flat' | 'by-release' | 'by-environment' | 'enabled-only'>('flat');
  const [releaseFilter, setReleaseFilter] = useState<string>('');
  const [environmentFilter, setEnvironmentFilter] = useState<string>('');

  useEffect(() => {
    loadDatabases();
  }, []);

  const loadDatabases = async () => {
    try {
      const result = await listAllDatabases();
      // Handle both {databases: [...]} and [...] response formats
      const dbs = Array.isArray(result) ? result : [];
      setAllDatabases(dbs);
    } catch (err) {
      console.error('Failed to load databases:', err);
    }
  };

  // Apply filters
  const filteredDatabases: ExtractionDatabaseInfo[] = (allDatabases as ExtractionDatabaseInfo[]).filter((db) => {
    if (releaseFilter && db.release_version !== releaseFilter) {
      return false;
    }
    if (environmentFilter && db.environment !== environmentFilter) {
      return false;
    }
    return true;
  });

  // Get grouped data for display
  const releaseVersions = getUniqueReleaseVersions(filteredDatabases);
  const environments = getUniqueEnvironments(filteredDatabases);
  const enabledDatabases = filteredDatabases.filter((db) => db.enabled);

  const dbKey = (db: ExtractionDatabaseInfo | { buildNumber: number; databaseName: string }) => {
    const bn = 'build_number' in db ? db.build_number : db.buildNumber;
    const dn = 'database_name' in db ? db.database_name : db.databaseName;
    return `${bn}-${dn}`;
  };

  const isOpen = (db: ExtractionDatabaseInfo): boolean => Boolean(db.loaded_at);

  const handleBackup = async (buildNumber: number, databaseName: string) => {
    setBackupLoading((prev) => ({ ...prev, [`${buildNumber}-${databaseName}`]: true }));
    try {
      const result = await backupDatabase(buildNumber, databaseName);
      setRequestMessage(result.message);
      loadDatabases();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to backup database');
    } finally {
      setBackupLoading((prev) => ({ ...prev, [`${buildNumber}-${databaseName}`]: false }));
    }
  };

  const handleRestore = async (buildNumber: number, databaseName: string, backupFile: string) => {
    setRestoreLoading((prev) => ({ ...prev, [`${buildNumber}-${databaseName}`]: true }));
    try {
      const result = await restoreDatabase(buildNumber, databaseName, backupFile);
      setRequestMessage(result.message);
      loadDatabases();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to restore database');
    } finally {
      setRestoreLoading((prev) => ({ ...prev, [`${buildNumber}-${databaseName}`]: false }));
    }
  };

  const handleDelete = async (buildNumber: number, databaseName: string) => {
    try {
      await deleteDatabase(buildNumber, databaseName);
      setRequestMessage(`Database '${databaseName}' deleted`);
      loadDatabases();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to delete database');
    }
  };

  const handlePurge = async () => {
    setIsResetting(true);
    try {
      const result = await purgeDatabases();
      setRequestMessage(result.message);
      loadDatabases();
    } catch (err: any) {
      setRequestError(err.message || 'Failed to purge databases');
    } finally {
      setIsResetting(false);
    }
  };

  const renderDatabaseCard = (db: ExtractionDatabaseInfo) => {
    const open = isOpen(db);
    const counts = db.record_counts || {};
    const rawCount = counts.raw || 0;
    const parsedCount = counts.parsed_content || counts.parsed || 0;
    const oamCount = counts.oam_records || counts.oam || 0;
    const key = dbKey(db);
    const enabled = db.enabled;

    return (
      <div
        key={key}
        style={{
          background: colors.bg,
          border: open
            ? '2px solid #ff6b2c'
            : enabled
            ? '2px solid #4caf50'
            : '1px solid #2a2a3a',
          borderRadius: '0.5rem',
          padding: '0.6rem 0.75rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '0.5rem',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.125rem', flex: 1, minWidth: '200px' }}>
          <span style={{ color: TEXT_PRIMARY, fontWeight: '600' }}>
            {db.database_name}
          </span>
          <span style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
            {db.release_version} • Build {db.build_number} • {db.environment}
          </span>
          <span style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
            Tag: {db.database_tag || '—'}
          </span>
          <span
            style={{
              display: 'inline-block',
              padding: '0.1rem 0.4rem',
              borderRadius: '0.2rem',
              fontSize: '0.6rem',
              fontWeight: '600',
              background: getEnabledColor(!!enabled, colors) + '22',
              color: getEnabledColor(!!enabled, colors),
              border: `1px solid ${getEnabledColor(!!enabled, colors)}55`,
              marginTop: '0.25rem',
            }}
          >
            {getEnabledLabel(db)}
          </span>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.125rem', alignItems: 'flex-end', minWidth: '150px' }}>
          <span style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
            Open: {open ? 'Yes' : 'No'}
          </span>
          <span style={{ fontSize: '0.65rem', color: TEXT_MUTED }}>
            Raw: {rawCount} • Parsed: {parsedCount} • OAM: {oamCount}
          </span>
        </div>
        <div style={{ display: 'flex', gap: '0.3rem', flexWrap: 'wrap' }}>
          <button
            onClick={() => handleBackup(db.build_number, db.database_name)}
            disabled={backupLoading[key] || !enabled}
            style={{
              background: backupLoading[key] || !enabled ? colors.bg : ACCENT_ORANGE,
              color: backupLoading[key] || !enabled ? '#4a4a5a' : colors.bg,
              border: 'none',
              borderRadius: '0.25rem',
              padding: '0.35rem 0.6rem',
              fontSize: '0.65rem',
              fontWeight: '600',
              cursor: backupLoading[key] || !enabled ? 'not-allowed' : 'pointer',
            }}
          >
            {backupLoading[key] ? 'Backing up…' : 'Backup'}
          </button>
          <button
            onClick={() => {
              setBackupFile('');
              setRestoreFile((db as any).sqlite_cache_path || '');
              setSelectedForRestore({ buildNumber: db.build_number, databaseName: db.database_name });
            }}
            disabled={restoreLoading[key] || !enabled}
            style={{
              background: restoreLoading[key] || !enabled ? colors.bg : ACCENT_ORANGE,
              color: restoreLoading[key] || !enabled ? '#4a4a5a' : colors.bg,
              border: 'none',
              borderRadius: '0.25rem',
              padding: '0.35rem 0.6rem',
              fontSize: '0.65rem',
              fontWeight: '600',
              cursor: restoreLoading[key] || !enabled ? 'not-allowed' : 'pointer',
            }}
          >
            {restoreLoading[key] ? 'Restoring…' : 'Restore'}
          </button>
          <button
            onClick={() => {
              setDbToDelete({ buildNumber: db.build_number, databaseName: db.database_name });
              setDeleteConfirmOpen(true);
            }}
            style={{
              background: DANGER_COLOR,
              color: '#ffffff',
              border: 'none',
              borderRadius: '0.25rem',
              padding: '0.35rem 0.6rem',
              fontSize: '0.65rem',
              fontWeight: '600',
              cursor: 'pointer',
            }}
          >
            Delete
          </button>
        </div>
      </div>
    );
  };

  // Group databases by release for "by-release" view
  const releaseGroups = releaseVersions.map((rv) => ({
    release_version: rv,
    databases: filteredDatabases.filter((db) => (db.release_version || 'unknown') === rv),
  }));

  // Group databases by environment for "by-environment" view
  const environmentGroups = environments.map((env) => ({
    environment: env,
    databases: filteredDatabases.filter((db) => (db.environment || 'unknown') === env),
  }));

  return (
    <div style={{ padding: '1rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
        <div style={{ fontSize: '0.85rem', color: TEXT_MUTED }}>
          Backup &amp; Restore
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <select
            value={viewMode}
            onChange={(e) => setViewMode(e.target.value as any)}
            style={{
              padding: '0.3rem',
              background: colors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.25rem',
              color: TEXT_PRIMARY,
              fontSize: '0.7rem',
            }}
          >
            <option value="flat">Flat List (All)</option>
            <option value="by-release">Group by Release</option>
            <option value="by-environment">Group by Environment</option>
            <option value="enabled-only">Enabled Only</option>
          </select>
          <button
            onClick={() => {
              setBackupFile('');
              setRestoreFile('');
              setSelectedForRestore(null);
              setPurgeConfirmOpen(true);
            }}
            style={{
              background: DANGER_COLOR,
              color: '#ffffff',
              border: 'none',
              borderRadius: '0.375rem',
              padding: '0.5rem 1rem',
              fontSize: '0.75rem',
              fontWeight: '600',
              cursor: 'pointer',
            }}
          >
            🗑️ Purge All
          </button>
        </div>
      </div>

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

      {/* Filter controls (shown in flat and enabled-only modes) */}
      {(viewMode === 'flat' || viewMode === 'enabled-only') && (
        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
          <select
            value={releaseFilter}
            onChange={(e) => setReleaseFilter(e.target.value)}
            style={{
              padding: '0.3rem',
              background: colors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.25rem',
              color: TEXT_PRIMARY,
              fontSize: '0.7rem',
            }}
          >
            <option value="">All Releases</option>
            {releaseVersions.map((rv) => (
              <option key={rv} value={rv}>
                {rv}
              </option>
            ))}
          </select>
          <select
            value={environmentFilter}
            onChange={(e) => setEnvironmentFilter(e.target.value)}
            style={{
              padding: '0.3rem',
              background: colors.bg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.25rem',
              color: TEXT_PRIMARY,
              fontSize: '0.7rem',
            }}
          >
            <option value="">All Environments</option>
            {environments.map((env) => (
              <option key={env} value={env}>
                {env}
              </option>
            ))}
          </select>
        </div>
      )}

      {filteredDatabases.length === 0 ? (
        <div style={{ color: TEXT_MUTED, fontStyle: 'italic', padding: '1rem' }}>
          No reference databases available.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          {viewMode === 'enabled-only' && (
            <div style={{ marginBottom: '0.5rem' }}>
              <span style={{ fontSize: '0.7rem', fontWeight: '600', color: TEXT_MUTED }}>
                Enabled Databases ({enabledDatabases.length})
              </span>
            </div>
          )}
          {viewMode === 'by-release' ? (
            releaseGroups.map((group) => (
              <div key={group.release_version} style={{ marginBottom: '0.75rem' }}>
                <div
                  style={{
                    background: colors.panel,
                    color: TEXT_PRIMARY,
                    padding: '0.4rem 0.6rem',
                    borderRadius: '0.375rem',
                    fontSize: '0.7rem',
                    fontWeight: '600',
                    marginBottom: '0.3rem',
                  }}
                >
                  {group.release_version} ({group.databases.length})
                </div>
                {group.databases.map((db) => renderDatabaseCard(db))}
              </div>
            ))
          ) : viewMode === 'by-environment' ? (
            environmentGroups.map((group) => (
              <div key={group.environment} style={{ marginBottom: '0.75rem' }}>
                <div
                  style={{
                    background: colors.panel,
                    color: TEXT_PRIMARY,
                    padding: '0.4rem 0.6rem',
                    borderRadius: '0.375rem',
                    fontSize: '0.7rem',
                    fontWeight: '600',
                    marginBottom: '0.3rem',
                  }}
                >
                  {group.environment} ({group.databases.length})
                </div>
                {group.databases.map((db) => renderDatabaseCard(db))}
              </div>
            ))
          ) : (
            filteredDatabases.map((db) => renderDatabaseCard(db))
          )}
        </div>
      )}

      {selectedForRestore && (
        <div style={{ marginTop: '1rem', padding: '0.75rem', background: colors.bg, border: '1px solid #2a2a3a', borderRadius: '0.5rem' }}>
          <div style={{ fontSize: '0.7rem', color: TEXT_MUTED, marginBottom: '0.5rem' }}>
            Restore from SQLite file for <span style={{ color: TEXT_PRIMARY }}>{selectedForRestore.databaseName}</span>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', marginBottom: '0.5rem' }}>
            <input
              type="text"
              value={restoreFile}
              onChange={(e) => setRestoreFile(e.target.value)}
              placeholder="Path to SQLite backup file"
              style={{
                flex: 1,
                padding: '0.4rem',
                background: '#0a0a0f',
                border: '1px solid #2a2a3a',
                borderRadius: '0.25rem',
                color: TEXT_PRIMARY,
                fontSize: '0.7rem',
              }}
            />
            <button
              onClick={() => {
                if (!restoreFile || !selectedForRestore) return;
                handleRestore(selectedForRestore.buildNumber, selectedForRestore.databaseName, restoreFile);
              }}
              disabled={!restoreFile || restoreLoading[dbKey(selectedForRestore)]}
              style={{
                background: !restoreFile || restoreLoading[dbKey(selectedForRestore)] ? colors.bg : ACCENT_ORANGE,
                color: !restoreFile || restoreLoading[dbKey(selectedForRestore)] ? '#4a4a5a' : colors.bg,
                border: 'none',
                borderRadius: '0.25rem',
                padding: '0.4rem 0.8rem',
                fontSize: '0.65rem',
                fontWeight: '600',
                cursor: !restoreFile || restoreLoading[dbKey(selectedForRestore)] ? 'not-allowed' : 'pointer',
              }}
            >
              {restoreLoading[dbKey(selectedForRestore)] ? 'Restoring…' : 'Restore'}
            </button>
          </div>
        </div>
      )}

      {purgeConfirmOpen && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.7)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          zIndex: 1000,
        }}>
          <div style={{
            background: colors.bg,
            border: '1px solid #2a2a3a',
            borderRadius: '0.5rem',
            padding: '1.5rem',
            minWidth: '400px',
          }}>
            <div style={{ fontSize: '0.85rem', color: TEXT_PRIMARY, fontWeight: '600', marginBottom: '0.75rem' }}>
              ⚠️ Purge All Reference Databases
            </div>
            <div style={{ fontSize: '0.7rem', color: TEXT_MUTED, marginBottom: '1rem', lineHeight: '1.4' }}>
              This will delete ALL reference databases from PostgreSQL and clear all extraction job history.
              This action cannot be undone.
            </div>
            <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end' }}>
              <button
                onClick={() => setPurgeConfirmOpen(false)}
                style={{
                  background: colors.panelBorder,
                  color: TEXT_PRIMARY,
                  border: '1px solid #3a3a4a',
                  borderRadius: '0.25rem',
                  padding: '0.4rem 0.8rem',
                  fontSize: '0.7rem',
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  setPurgeConfirmOpen(false);
                  handlePurge();
                }}
                disabled={isResetting}
                style={{
                  background: DANGER_COLOR,
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '0.25rem',
                  padding: '0.4rem 0.8rem',
                  fontSize: '0.7rem',
                  fontWeight: '600',
                  cursor: isResetting ? 'not-allowed' : 'pointer',
                }}
              >
                {isResetting ? 'Purging…' : 'Purge All'}
              </button>
            </div>
          </div>
        </div>
      )}

      {deleteConfirmOpen && dbToDelete && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.7)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          zIndex: 1000,
        }}>
          <div style={{
            background: colors.bg,
            border: '1px solid #2a2a3a',
            borderRadius: '0.5rem',
            padding: '1.5rem',
            minWidth: '400px',
          }}>
            <div style={{ fontSize: '0.85rem', color: TEXT_PRIMARY, fontWeight: '600', marginBottom: '0.75rem' }}>
              ⚠️ Delete Database
            </div>
            <div style={{ fontSize: '0.7rem', color: TEXT_MUTED, marginBottom: '1rem', lineHeight: '1.4' }}>
              Delete database '<span style={{ color: TEXT_PRIMARY }}>{dbToDelete.databaseName}</span>'?
              This action cannot be undone.
            </div>
            <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end' }}>
              <button
                onClick={() => { setDeleteConfirmOpen(false); setDbToDelete(null); }}
                style={{
                  background: colors.panelBorder,
                  color: TEXT_PRIMARY,
                  border: '1px solid #3a3a4a',
                  borderRadius: '0.25rem',
                  padding: '0.4rem 0.8rem',
                  fontSize: '0.7rem',
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  setDeleteConfirmOpen(false);
                  handleDelete(dbToDelete.buildNumber, dbToDelete.databaseName);
                  setDbToDelete(null);
                }}
                style={{
                  background: DANGER_COLOR,
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '0.25rem',
                  padding: '0.4rem 0.8rem',
                  fontSize: '0.7rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
