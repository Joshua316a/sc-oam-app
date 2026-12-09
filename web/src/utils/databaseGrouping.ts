import { ExtractionDatabaseInfo } from '../api';

/**
 * Grouping key type for databases grouped by release + environment
 */
export type ReleaseEnvGroupKey = {
  release_version: string;
  environment: string;
};

/**
 * Result of grouping databases by release + environment.
 * Within each group, databases are sorted by extracted_at descending
 * so the most recent is first (and should be the enabled one).
 */
export interface ReleaseEnvGroup {
  key: ReleaseEnvGroupKey;
  label: string;
  databases: ExtractionDatabaseInfo[];
  enabledDb: ExtractionDatabaseInfo | null;
  disabledDbs: ExtractionDatabaseInfo[];
}

/**
 * Result of grouping all enabled databases (irrespective of release/env).
 */
export interface EnabledGroup {
  label: string;
  databases: ExtractionDatabaseInfo[];
}

/**
 * Groups all databases by release_version + environment.
 * Within each group, sorts by extracted_at descending so the most
 * recent database is first. The backend should already have marked
 * only the most recent as enabled=true, but we also derive it here
 * for safety in case of data inconsistency.
 */
export function groupDatabasesByReleaseEnv(
  databases: ExtractionDatabaseInfo[],
): ReleaseEnvGroup[] {
  const groupMap = new Map<string, ExtractionDatabaseInfo[]>();

  databases.forEach((db) => {
    const key = `${db.release_version || 'unknown'}|||${db.environment || 'unknown'}`;
    if (!groupMap.has(key)) {
      groupMap.set(key, []);
    }
    groupMap.get(key)!.push(db);
  })

  const groups: ReleaseEnvGroup[] = Array.from(groupMap.entries()).map(
    ([keyStr, dbs]) => {
      const [release_version, environment] = keyStr.split('|||');
      // Sort by extracted_at descending (most recent first)
      const sorted = [...dbs].sort(
        (a, b) => (b.extracted_at || 0) - (a.extracted_at || 0),
      );
      const enabledDb = sorted.find((db) => db.enabled) || sorted[0] || null;
      const disabledDbs = sorted.filter((db) => !db.enabled);

      return {
        key: { release_version, environment },
        label: `${release_version} • ${environment}`,
        databases: sorted,
        enabledDb,
        disabledDbs,
      };
    },
  );

  // Sort groups by release_version descending, then environment ascending
  groups.sort((a, b) => {
    if (a.key.release_version !== b.key.release_version) {
      return b.key.release_version.localeCompare(a.key.release_version);
    }
    return a.key.environment.localeCompare(b.key.environment);
  });

  return groups;
}

/**
 * Returns all databases that have enabled=true, sorted by extracted_at descending.
 * This is the "Enabled irrespective of Release & Environment" group.
 */
export function getEnabledDatabases(
  databases: ExtractionDatabaseInfo[],
): ExtractionDatabaseInfo[] {
  return [...databases]
    .filter((db) => db.enabled)
    .sort((a, b) => (b.extracted_at || 0) - (a.extracted_at || 0));
}

/**
 * Filters databases by release_version, environment, or both.
 * Empty/undefined filter values match everything.
 */
export function filterDatabases(
  databases: ExtractionDatabaseInfo[],
  filters: {
    release_version?: string | null;
    environment?: string | null;
  },
): ExtractionDatabaseInfo[] {
  return databases.filter((db) => {
    if (filters.release_version && db.release_version !== filters.release_version) {
      return false;
    }
    if (filters.environment && db.environment !== filters.environment) {
      return false;
    }
    return true;
  });
}

/**
 * Returns unique release versions from databases, sorted descending.
 */
export function getUniqueReleaseVersions(
  databases: ExtractionDatabaseInfo[],
): string[] {
  return Array.from(
    new Set(databases.map((db) => db.release_version || 'unknown')),
  ).sort((a, b) => b.localeCompare(a));
}

/**
 * Returns unique environments from databases, sorted ascending.
 */
export function getUniqueEnvironments(
  databases: ExtractionDatabaseInfo[],
): string[] {
  return Array.from(
    new Set(databases.map((db) => db.environment || 'unknown')),
  ).sort();
}

/**
 * Returns unique agents from databases, sorted alphabetically.
 */
export function getUniqueAgents(
  databases: ExtractionDatabaseInfo[],
): string[] {
  return Array.from(
    new Set(databases.map((db) => db.extracted_by || 'unknown')),
  ).sort();
}

/**
 * Groups extraction jobs (pending/running) by agent for the Create Database page.
 * Only includes jobs that are "in process" (pending or running).
 */
export function extractJobsByAgent(
  jobs: any[],
  agents: any[],
): {
  agent_id: string;
  agent_name: string;
  jobs: any[];
}[] {
  const agentMap = new Map<string, { agent_id: string; agent_name: string; jobs: any[] }>();

  jobs
    .filter((job) => job.status === 'pending' || job.status === 'running')
    .forEach((job) => {
      const agentId = job.agent_id;
      if (!agentMap.has(agentId)) {
        const agent = agents.find((a) => a.agent_id === agentId);
        agentMap.set(agentId, {
          agent_id: agentId,
          agent_name: agent
            ? `${agent.short_name ?? agent.agent_id} • ${agent.host} (${agent.deploy_env})`
            : agentId,
          jobs: [],
        });
      }
      agentMap.get(agentId)!.jobs.push(job);
    });

  return Array.from(agentMap.values());
}

/**
 * Formats a database tag for display.
 */
export function formatDatabaseTag(db: ExtractionDatabaseInfo): string {
  return db.database_tag || `${db.release_version}-${db.environment}-${db.build_number}`;
}

/**
 * Returns a human-readable label for a database's enabled state.
 */
export function getEnabledLabel(db: ExtractionDatabaseInfo): string {
  if (db.enabled) return 'Enabled';
  if (db.loaded_at) return 'Open (Disabled)';
  return 'Disabled';
}

/**
 * Returns a color for the enabled badge.
 */
export function getEnabledColor(enabled: boolean, themeColors: Record<string, string>): string {
  return enabled ? themeColors.success : themeColors.textMuted;
}
