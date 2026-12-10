export interface Feature {
  id: string;
  name: string;
  description: string;
  icon: string;
  route: string;
}

export interface Role {
  id: string;
  name: string;
  features: string[];
  permissions: string[];
}

// ─── Agent Types ───────────────────────────────────────────────────────

export interface AgentInfo {
  agent_id: string;
  agent_type: string;
  agent_role: string;
  deploy_env: string;
  host: string;
  port: number;
  version: string;
  status: string;
  capabilities: string[];
  metadata: Record<string, any>;
  registered_at?: number;
  last_heartbeat?: number;
  machine_id?: string;
  short_name?: string;
}

export interface GameBuildInfo {
  build_number: number;
  game_version: string;
  environment: string;
  release_version?: string;
  release_date?: string;
  release_status?: string;
  is_newer_than_latest: boolean;
  is_hotfix: boolean;
  discovered_by: string;
  discovered_at: number;
  last_seen: number;
  agent_count: number;
}

export interface ExtractionPhaseStatus {
  id: number;
  phase_name: string;
  section_file?: string;
  records_count: number;
  status: string;
  started_at?: number;
  completed_at?: number;
  details?: any;
}

export interface DatabaseTableInfo {
  name: string;
  row_count: number;
}

export interface DatabaseTableColumn {
  name: string;
  type: string;
}

export interface DatabaseTableRowsResponse {
  build_number: number;
  database_name: string;
  table_name: string;
  columns: DatabaseTableColumn[];
  rows: Record<string, any>[];
  total_count: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ExtractionDatabaseInfo {
  build_number: number;
  database_path: string;
  database_name: string;
  environment: string;
  release_version: string;
  release_date?: string;
  release_status?: string;
  extracted_by: string;
  extracted_at: number;
  loaded_at?: number;
  record_counts: Record<string, number>;
  file_size_bytes?: number;
  phase_status?: ExtractionPhaseStatus[];
  database_tag?: string;
  job_id?: string;
  enabled?: boolean;
}

export interface ExtractionJobRequest {
  environment: string;
  build_number?: number;
  force?: boolean;
  pause_at_transition?: boolean;
  // Phase configuration: which phases to run. Order is enforced: phase_0_dcb -> phase_1_metadata -> phase_2_content.
  // If not specified, defaults to phase_0_dcb + phase_1_metadata.
  phase_config?: {
    phase_0_dcb?: boolean;
    phase_1_metadata?: boolean;
    phase_2_content?: boolean;
  };
  // Restart mode: if True, skip phases already completed in a previous run of this job
  resume_from_completed?: boolean;
  // Content filter: cherry-pick which content files Phase 2 should parse.
  // Keys: path_patterns, record_types, item_type_ids, subtype_ids, sub_phases
  content_filter?: {
    path_patterns?: string[];
    record_types?: string[];
    item_type_ids?: number[];
    subtype_ids?: number[];
    sub_phases?: Array<{
      name: string;
      enabled?: boolean;
      path_patterns?: string[];
      record_types?: string[];
      item_type_ids?: number[];
      subtype_ids?: number[];
    }>;
  };
}

export interface ExtractionJobInfo {
  job_id: string;
  agent_id: string;
  agent_type: string;
  environment: string;
  build_number?: number;
  status: string; // pending | running | completed | failed | cancelled
  requested_by: string;
  requested_at: number;
  started_at?: number;
  completed_at?: number;
  error_message?: string;
  progress?: number;
  current_phase?: string;
  files_processed?: number;
  total_files?: number;
  databases_created: string[];
  record_counts: Record<string, number>;
  phase_status?: ExtractionPhaseStatus[];
  phase_config?: {
    phase_0_dcb?: boolean;
    phase_1_metadata?: boolean;
    phase_2_content?: boolean;
  };
  completed_phases?: string[];
  content_filter?: {
    path_patterns?: string[];
    record_types?: string[];
    item_type_ids?: number[];
    subtype_ids?: number[];
    sub_phases?: Array<{
      name: string;
      enabled?: boolean;
      path_patterns?: string[];
      record_types?: string[];
      item_type_ids?: number[];
      subtype_ids?: number[];
    }>;
  };
  validate_correct?: Record<string, boolean>;
  database_exists?: boolean;
  diagnostic_report?: any;
}

export interface ExtractionJobList {
  jobs: ExtractionJobInfo[];
  total: number;
}

// ─── API Base URL ──────────────────────────────────────────────────────

const API_BASE = (typeof import.meta !== 'undefined' && (import.meta as any).env?.VITE_API_BASE) || 'http://127.0.0.1:8000/api';

// ─── API Client ────────────────────────────────────────────────────────

export const api = {
  async getFeatures(): Promise<any[]> {
    const res = await fetch(`${API_BASE}/features`);
    if (!res.ok) throw new Error('Failed to fetch features');
    return res.json();
  },

  async getRoles(): Promise<any> {
    const res = await fetch(`${API_BASE}/roles`);
    if (!res.ok) throw new Error('Failed to fetch roles');
    return res.json();
  },

  async getStatus(): Promise<any> {
    const res = await fetch(`${API_BASE}/status`);
    if (!res.ok) throw new Error('Failed to fetch status');
    return res.json();
  },

  // ── Agents ──────────────────────────────────────────────────────────

  async listAgents(): Promise<{ agents: AgentInfo[]; total: number }> {
    const res = await fetch(`${API_BASE}/agents/list`);
    if (!res.ok) throw new Error('Failed to fetch agents');
    return res.json();
  },

  async getAgent(agentId: string): Promise<AgentInfo> {
    const res = await fetch(`${API_BASE}/agents/${agentId}`);
    if (!res.ok) throw new Error('Failed to fetch agent');
    return res.json();
  },

  async listBuilds(): Promise<{ builds: GameBuildInfo[]; total: number }> {
    const res = await fetch(`${API_BASE}/agents/builds`);
    if (!res.ok) throw new Error('Failed to fetch builds');
    return res.json();
  },

  // ── Extraction Control ──────────────────────────────────────────────

  async requestExtraction(
    agentId: string,
    payload: ExtractionJobRequest,
  ): Promise<{ job_id: string; status: string; message: string; database_exists?: boolean; validate_correct?: Record<string, boolean>; phase_config?: any; completed_phases?: string[] }> {
    const res = await fetch(`${API_BASE}/agents/${agentId}/extract`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error('Failed to request extraction');
    return res.json();
  },

  async listExtractionJobs(): Promise<ExtractionJobList> {
    const res = await fetch(`${API_BASE}/agents/jobs`);
    if (!res.ok) throw new Error('Failed to fetch extraction jobs');
    return res.json();
  },

  async getExtractionJob(jobId: string): Promise<ExtractionJobInfo> {
    const res = await fetch(`${API_BASE}/agents/jobs/${jobId}`);
    if (!res.ok) throw new Error('Failed to fetch extraction job');
    return res.json();
  },

  async updateExtractionJobStatus(
    jobId: string,
    payload: any,
  ): Promise<any> {
    const res = await fetch(`${API_BASE}/agents/jobs/${jobId}/status`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error('Failed to update extraction job');
    return res.json();
  },

  async deleteExtractionJob(jobId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/agents/jobs/${jobId}`, {
      method: 'DELETE',
    });
    if (!res.ok) throw new Error('Failed to delete extraction job');
    return res.json();
  },

  // ── Database Management ─────────────────────────────────────────────

  async listDatabases(buildNumber: number, environment?: string): Promise<ExtractionDatabaseInfo[]> {
    const url = environment
      ? `${API_BASE}/agents/builds/${buildNumber}/databases?environment=${environment}`
      : `${API_BASE}/agents/builds/${buildNumber}/databases`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch databases');
    const data = await res.json();
    return data.databases || [];
  },

  async listAllDatabases(): Promise<ExtractionDatabaseInfo[]> {
    const res = await fetch(`${API_BASE}/agents/databases`);
    if (!res.ok) throw new Error('Failed to fetch databases');
    const data = await res.json();
    return data.databases || [];
  },

  async getDatabasePhaseStatus(buildNumber: number, databaseName: string): Promise<{ build_number: number; database_name: string; database_path: string; phase_status: ExtractionPhaseStatus[]; total_entries: number }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/phase-status`);
    if (!res.ok) throw new Error('Failed to fetch database phase status');
    return res.json();
  },

  async getDatabaseTables(buildNumber: number, databaseName: string): Promise<{ build_number: number; database_name: string; tables: DatabaseTableInfo[]; total_tables: number }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/tables`);
    if (!res.ok) throw new Error('Failed to fetch database tables');
    return res.json();
  },

  async getDatabaseTableRows(
    buildNumber: number,
    databaseName: string,
    tableName: string,
    page?: number,
    pageSize?: number,
  ): Promise<DatabaseTableRowsResponse> {
    const params = new URLSearchParams();
    if (page) params.set('page', String(page));
    if (pageSize) params.set('page_size', String(pageSize));
    const query = params.toString() ? `?${params.toString()}` : '';
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/tables/${encodeURIComponent(tableName)}/rows${query}`);
    if (!res.ok) throw new Error('Failed to fetch database table rows');
    return res.json();
  },

  async deleteDatabase(buildNumber: number, databaseName: string): Promise<{ message: string }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}`, {
      method: 'DELETE',
    });
    if (!res.ok) throw new Error('Failed to delete database');
    return res.json();
  },

  async purgeDatabases(): Promise<{ message: string; raw_entries_deleted: number; parsed_content_deleted: number; oam_records_deleted: number; jobs_deleted: number; databases_deleted: number }> {
    const res = await fetch(`${API_BASE}/agents/database/purge-all`, {
      method: 'POST',
    });
    if (!res.ok) throw new Error('Failed to purge databases');
    return res.json();
  },

  async backupDatabase(buildNumber: number, databaseName: string): Promise<{ status: string; build_number: number; database_name: string; database_tag: string; job_id: string; backup_file: string; file_size_bytes: number; raw_entries: number; parsed_content: number; oam_records: number; message: string }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/backup`, {
      method: 'POST',
    });
    if (!res.ok) throw new Error('Failed to backup database');
    return res.json();
  },

  async restoreDatabase(buildNumber: number, databaseName: string, backupFile: string): Promise<{ status: string; build_number: number; database_name: string; database_tag: string; job_id: string; raw_entries: number; parsed_content: number; oam_records: number; message: string }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/restore`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ backup_file: backupFile }),
    });
    if (!res.ok) throw new Error('Failed to restore database');
    return res.json();
  },

  async compareDatabases(
    buildNumberA: number,
    databaseNameA: string,
    buildNumberB: number,
    databaseNameB: string,
  ): Promise<{
    database_a: { build_number: number; database_name: string; job_id: string };
    database_b: { build_number: number; database_name: string; job_id: string };
    tables: Record<string, {
      count_a: number;
      count_b: number;
      count_diff: number;
      only_in_a: number;
      only_in_b: number;
      common: number;
    }>;
  }> {
    const params = new URLSearchParams({
      build_number_a: String(buildNumberA),
      database_name_a: databaseNameA,
      build_number_b: String(buildNumberB),
      database_name_b: databaseNameB,
    });
    const res = await fetch(`${API_BASE}/agents/databases/compare?${params}`);
    if (!res.ok) throw new Error('Failed to compare databases');
    return res.json();
  },


  async loadDatabase(buildNumber: number, databaseName: string): Promise<{ message: string; database_path: string }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/load`, {
      method: 'POST',
    });
    if (!res.ok) throw new Error('Failed to load database');
    return res.json();
  },


  async closeDatabase(buildNumber: number, databaseName: string): Promise<{ message: string }> {
    const res = await fetch(`${API_BASE}/agents/builds/${buildNumber}/databases/${databaseName}/close`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error('Failed to close database');
    return res.json();
  },
  // ── System Reset ──────────────────────────────────────────────────

  async resetSystem(): Promise<{ status: string; message: string; agents_cleared: number; builds_cleared: number; databases_cleared: number; jobs_cleared: number; guids_cleared: number; sources_cleared: number; locks_cleared: number; timestamp: number }> {
    const res = await fetch(`${API_BASE}/agents/system/reset`, {
      method: 'DELETE',
    });
    if (!res.ok) throw new Error('Failed to reset system');
    return res.json();
  },

  // ── Agent Configuration ─────────────────────────────────────────────

  async getAgentConfig(agentId: string): Promise<{
    agent_id: string;
    pause_at_transition: boolean;
    pause_requested: boolean;
    auto_extract: Record<string, any>;
    game_root_path?: string;
    db_username?: string;
    db_password?: string;
    db_schema?: string;
  }> {
    const res = await fetch(`${API_BASE}/agents/${agentId}/config`);
    if (!res.ok) throw new Error('Failed to fetch agent config');
    return res.json();
  },

  async updateAgentConfig(
    agentId: string,
    payload: {
      pause_at_transition?: boolean;
      pause_requested?: boolean;
      auto_extract?: Record<string, any>;
      game_root_path?: string;
    },
  ): Promise<{ status: string; agent_id: string; config: any; message: string }> {
    const res = await fetch(`${API_BASE}/agents/${agentId}/config`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error('Failed to update agent config');
    return res.json();
  },

  async resumeAgent(agentId: string): Promise<{ status: string; agent_id: string; message: string }> {
    const res = await fetch(`${API_BASE}/agents/${agentId}/resume`, {
      method: 'POST',
    });
    if (!res.ok) throw new Error('Failed to resume agent');
    return res.json();
  },

  // ── System Logging ────────────────────────────────────────────────

  async getLogSummary(): Promise<{ operations: { total: number; by_status: Record<string, number>; by_operation: Record<string, number> }; errors: { total: number; by_status: Record<string, number>; by_operation: Record<string, number> }; system: { total: number; by_status: Record<string, number>; by_operation: Record<string, number> } }> {
    const res = await fetch(`${API_BASE}/agents/logs/summary`);
    if (!res.ok) throw new Error('Failed to fetch log summary');
    return res.json();
  },

  async queryExtractionLogs(params: {
    log_type?: string;
    agent_id?: string;
    operation?: string;
    status?: string;
    limit?: number;
  }): Promise<{ status: string; total: number; entries: any[] }> {
    const res = await fetch(`${API_BASE}/agents/logs/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) throw new Error('Failed to query extraction logs');
    return res.json();
  },
};

// ─── Named re-exports for direct imports ───────────────────────────────

export const listAgents = api.listAgents;
export const listBuilds = api.listBuilds;
export const requestExtraction = api.requestExtraction;
export const listExtractionJobs = api.listExtractionJobs;
export const getExtractionJob = api.getExtractionJob;
export const updateExtractionJobStatus = api.updateExtractionJobStatus;
export const deleteExtractionJob = api.deleteExtractionJob;
export const getAgent = api.getAgent;
export const listDatabases = api.listDatabases;
export const listAllDatabases = api.listAllDatabases;
export const getDatabasePhaseStatus = api.getDatabasePhaseStatus;
export const getDatabaseTables = api.getDatabaseTables;
export const getDatabaseTableRows = api.getDatabaseTableRows;
export const deleteDatabase = api.deleteDatabase;
export const purgeDatabases = api.purgeDatabases;
export const backupDatabase = api.backupDatabase;
export const restoreDatabase = api.restoreDatabase;
export const compareDatabases = api.compareDatabases;
export const loadDatabase = api.loadDatabase;
export const resetSystem = api.resetSystem;
export const closeDatabase = api.closeDatabase;
export const getLogSummary = api.getLogSummary;
export const queryExtractionLogs = api.queryExtractionLogs;
export const getAgentConfig = api.getAgentConfig;
export const updateAgentConfig = api.updateAgentConfig;
export const resumeAgent = api.resumeAgent;
