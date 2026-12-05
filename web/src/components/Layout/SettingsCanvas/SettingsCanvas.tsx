import { useState, useCallback, useEffect } from 'react';
import { CollapsibleGroupBox } from '../../CollapsibleGroupBox/CollapsibleGroupBox';

// Theme colors
const PANEL_BG = '#12121a';
const PANEL_BORDER = '#2a2a3a';
const PANEL_BORDER_ACTIVE = '#ff6b2c';
const TEXT_PRIMARY = '#e0e0e8';
const TEXT_MUTED = '#7a7a8a';
const ACCENT_ORANGE = '#ff6b2c';
const NAVY = '#0a0a0f';
const GREEN = '#2ecc71';
const RED = '#e74c3c';

// Auth tier types
type AuthTier = 'user' | 'admin' | 'rsi';

// Tab definition - 2-tier hierarchy
interface Tab {
  id: string;
  label: string;
  icon: string;
  adminOnly?: boolean;
}

// Top-level container tabs (Tier 1)
const TOP_LEVEL_TABS: Tab[] = [
  { id: 'general', label: 'General', icon: '⚙️' },
  { id: 'core-agent', label: 'Core Agent', icon: '🖥️', adminOnly: true },
  { id: 'game-agent', label: 'Game Agent', icon: '🎮', adminOnly: true },
  { id: 'fleet-agent', label: 'Fleet Agent', icon: '🚢', adminOnly: true },
  { id: 'warehouse-agent', label: 'Warehouse Agent', icon: '📦', adminOnly: true },
  { id: 'trading-agent', label: 'Trading Agent', icon: '💱', adminOnly: true },
  { id: 'organisation-agent', label: 'Organisation Agent', icon: '👥', adminOnly: true },
  { id: 'rsi-agent', label: 'RSI Agent', icon: '🔐', adminOnly: true },
  { id: 'financial-agent', label: 'Financial Agent', icon: '💰', adminOnly: true },
  { id: 'agents', label: 'Agents', icon: '🤖', adminOnly: true },
];

// Second-level function tabs within each top-level tab
const SUB_TABS: Record<string, Tab[]> = {
  general: [
    { id: 'general-settings', label: 'General Settings', icon: '⚙️' },
    { id: 'user-preferences', label: 'User Preferences', icon: '👤' },
    { id: 'auth-settings', label: 'Authentication Settings', icon: '🛡️' },
    { id: 'ocr-settings', label: 'OCR Settings', icon: '🔍' },
    { id: 'reference-db', label: 'Reference DB Content', icon: '🗄️' },
    { id: 'reporting-settings', label: 'Reporting Settings', icon: '📊' },
    { id: 'kb-settings', label: 'Knowledge Base Settings', icon: '📚' },
    { id: 'deployment-settings', label: 'Deployment Settings', icon: '🚀' },
    { id: 'build-versions', label: 'Build Versions', icon: '🏗️' },
  ],
  'core-agent': [
    { id: 'core-api', label: 'API Settings', icon: '🔌' },
    { id: 'core-debug', label: 'Debug Settings', icon: '🔧' },
    { id: 'network-services', label: 'Network Services', icon: '🌐' },
  ],
  'game-agent': [
    { id: 'game-data', label: 'Game Data Path', icon: '📂' },
    { id: 'game-extraction', label: 'Extraction Settings', icon: '⛏️' },
  ],
  'fleet-agent': [
    { id: 'fleet-settings', label: 'Fleet Management', icon: '🚢' },
    { id: 'fleet-loadout', label: 'Loadout Tracking', icon: '📋' },
  ],
  'warehouse-agent': [
    { id: 'warehouse-inventory', label: 'Inventory Settings', icon: '📦' },
    { id: 'warehouse-ownership', label: 'Ownership Tracking', icon: '🏷️' },
  ],
  'trading-agent': [
    { id: 'trading-market', label: 'Market Settings', icon: '📈' },
    { id: 'trading-player', label: 'Player Trading', icon: '🤝' },
  ],
  'organisation-agent': [
    { id: 'org-membership', label: 'Membership', icon: '👥' },
    { id: 'org-roles', label: 'Role System', icon: '🎭' },
  ],
  'rsi-agent': [
    { id: 'rsi-settings', label: 'RSI Settings', icon: '🔐' },
    { id: 'rsi-admin', label: 'Admin Account', icon: '👤' },
  ],
  'financial-agent': [
    { id: 'financial-price', label: 'Price Feed', icon: '💲' },
    { id: 'financial-banking', label: 'Banking Settings', icon: '🏦' },
  ],
  'agents': [
    { id: 'agent-config', label: 'Agent Configuration', icon: '🔧' },
  ],
};

// Network Service type
interface NetworkService {
  id: string;
  name: string;
  type: string;
  host: string;
  port: string;
  enabled: boolean;
  connected: boolean;
  local: boolean;
  isCore?: boolean;
  linkedAgentId?: string;   // Links to a discovered agent for live status
}

// Agent Endpoint Matrix — environment → agent type → connection details
// This is the source of truth for known agent connection details per environment.
// Users pick Environment + Agent Type instead of manually entering host:port.
interface AgentEndpoint {
  name: string;
  host: string;
  port: string;
  description: string;
}

interface AgentEndpointMatrix {
  [environment: string]: {
    [agentType: string]: AgentEndpoint;
  };
}

const AGENT_ENDPOINT_MATRIX: AgentEndpointMatrix = {
  dev: {
    core: { name: 'Core Backend', host: 'localhost', port: '8000', description: 'Primary OAMv2 backend' },
    core_db: { name: 'Core Database', host: 'localhost', port: '5432', description: 'Core PostgreSQL/SQLite database' },
    core_frontend: { name: 'Core Frontend', host: 'localhost', port: '3000', description: 'React web UI' },
    gameagnt: { name: 'Game Extraction Agent', host: 'localhost', port: '8000', description: 'Remote PC with game client' },
    web: { name: 'Web UI Agent', host: 'localhost', port: '3000', description: 'Frontend web interface' },
  },
  qa: {
    core: { name: 'Core Backend', host: 'localhost', port: '8000', description: 'Primary OAMv2 backend (QA)' },
    core_db: { name: 'Core Database', host: 'localhost', port: '5432', description: 'Core PostgreSQL database (QA)' },
    core_frontend: { name: 'Core Frontend', host: 'localhost', port: '3000', description: 'React web UI (QA)' },
    gameagnt: { name: 'Game Extraction Agent', host: 'localhost', port: '8000', description: 'Remote PC with game client (QA)' },
    web: { name: 'Web UI Agent', host: 'localhost', port: '3000', description: 'Frontend web interface (QA)' },
    monitoring: { name: 'Monitoring Agent', host: 'localhost', port: '8000', description: 'Example monitoring agent' },
  },
  prod: {
    core: { name: 'Core Backend', host: 'localhost', port: '8000', description: 'Primary OAMv2 backend (Prod)' },
    core_db: { name: 'Core Database', host: 'localhost', port: '5432', description: 'Core PostgreSQL database (Prod)' },
    core_frontend: { name: 'Core Frontend', host: 'localhost', port: '3000', description: 'React web UI (Prod)' },
  },
};

// Discovered Agent type (from /api/agents)
interface DiscoveredAgent {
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
  registered_at: number;
  last_heartbeat: number;
}

// Build Version Info — tracks registered game builds
interface BuildVersionInfo {
  build_number: number;
  game_version: string;
  environment: string;
  release_version: string;
  release_date?: string;
  is_hotfix: boolean;
  discovered_by: string;
  discovered_at: number;
  last_seen: number;
  last_heartbeat?: number;
  agent_count: number;
}

// Agent Configuration — per-agent settings stored in backend
interface AgentConfig {
  agent_id: string;
  game_root_path?: string;
  [key: string]: any;
}

// Third-party tool account type
interface ThirdPartyToolAccount {
  id: string;
  name: string;
  toolType: 'uex' | 'community' | 'pricing' | 'other';
  username: string;
  password: string;
  apiKey: string;
  apiEndpoint: string;
  enabled: boolean;
}

// User permission type
interface UserPermission {
  userId: string;
  userName: string;
  authTier: AuthTier;
  permissions: {
    settingsTabAccess: string[];
    settingsTabEdit: string[];
    featureAccess: string[];
    agentManagement: string[];
    dataAccess: string[];
  };
}

// Authentication settings type
interface AuthSettings {
  googleClientId: string;
  googleClientSecret: string;
  googleRedirectUri: string;
  adminOsUsername: string;
  adminOsPassword: string;
  adminSessionTimeout: string;
  rsiGoogleOAuthEnabled: boolean;
  rsiUsernamePasswordEnabled: boolean;
  rsiApiRateLimit: string;
  tokenVaultEnabled: boolean;
  thirdPartyToolAccounts: ThirdPartyToolAccount[];
}

// General settings type
interface GeneralSettings {
  siteName: string;
  defaultLanguage: string;
  itemsPerPage: string;
  dateFormat: string;
  enableNotifications: boolean;
  autoLogout: boolean;
  autoLogoutMinutes: string;
  theme: 'dark' | 'light';
}

// Core Agent settings type
interface CoreAgentSettings {
  apiBaseUrl: string;
  apiPort: string;
  debugMode: boolean;
  corsOrigins: string;
  secretKey: string;
}

// Game Agent settings type
interface GameAgentSettings {
  gameDataPath: string;
  p4kDcbPath: string;
  extractionCooldown: string;
  databaseUrl: string;
  extractionMode: string;
  dcbRecordVersion: string;
}

// Fleet Agent settings type
interface FleetAgentSettings {
  databaseUrl: string;
  shipDataSource: string;
  loadoutTracking: boolean;
}

// Warehouse Agent settings type
interface WarehouseAgentSettings {
  databaseUrl: string;
  ownershipTracking: boolean;
  qualityDefault: string;
}

// Classification settings type
interface ClassificationSettings {
  ilgMapping: string;
  categoryConfig: string;
  unclassifiedBucket: boolean;
  sizeTierFiltering: boolean;
  gradeTierFiltering: boolean;
  manufacturerTracking: boolean;
  tagTracking: boolean;
}

// Trading Agent settings type
interface TradingAgentSettings {
  databaseUrl: string;
  marketDataSource: string;
  playerTrading: boolean;
  uexApiKey: string;
  uexApiEndpoint: string;
}

// Organisation Agent settings type
interface OrganisationAgentSettings {
  databaseUrl: string;
  rsiIntegration: boolean;
  roleSystem: boolean;
}

// RSI Agent settings type
interface RsiAgentSettings {
  databaseUrl: string;
  rsiApiIntegration: boolean;
  orgCombined: boolean;
}

// Financial Agent settings type
interface FinancialAgentSettings {
  databaseUrl: string;
  priceFeed: string;
  bankingEnabled: boolean;
  uexPricingSource: string;
}

// OCR / Reference DB settings type
interface OcrReferenceDbSettings {
  ocrConfidence: string;
  iconMatchingPhash: string;
  dbMigration: boolean;
  dbSeeding: boolean;
  contentVerification: boolean;
}

// Reporting settings type
interface ReportingSettings {
  reportScheduling: boolean;
  exportFormats: string[];
  analyticsTracking: boolean;
}

// Knowledge Base settings type
interface KnowledgeBaseSettings {
  kbSources: string;
  recipeManagement: boolean;
  guideUrls: string;
}

// Deployment settings type
interface DeploymentSettings {
  profileSelection: 'dev' | 'qa' | 'prod';
  portOffsets: string;
  containerNaming: string;
}

// User Preferences settings type
interface UserPreferencesSettings {
  theme: 'dark' | 'light';
  savedStates: boolean;
  notificationPreferences: boolean;
}

// All settings combined
interface AllSettings {
  general: GeneralSettings;
  coreAgent: CoreAgentSettings;
  gameAgent: GameAgentSettings;
  fleetAgent: FleetAgentSettings;
  warehouseAgent: WarehouseAgentSettings;
  classification: ClassificationSettings;
  tradingAgent: TradingAgentSettings;
  organisationAgent: OrganisationAgentSettings;
  rsiAgent: RsiAgentSettings;
  financialAgent: FinancialAgentSettings;
  ocrReferenceDb: OcrReferenceDbSettings;
  authentication: AuthSettings;
  reporting: ReportingSettings;
  knowledgeBase: KnowledgeBaseSettings;
  deployment: DeploymentSettings;
  userPreferences: UserPreferencesSettings;
  networkServices: NetworkService[];
}

// ---- Helper Styles (defined first to avoid hoisting) ----

const inputStyle = (disabled: boolean) => ({
  width: '100%',
  padding: '0.5rem',
  background: disabled ? '#0a0a0f' : '#0a0a0f',
  border: '1px solid #2a2a3a',
  borderRadius: '0.375rem',
  color: disabled ? TEXT_MUTED : TEXT_PRIMARY,
  fontSize: '0.875rem',
});

const selectStyle = (disabled: boolean) => ({
  width: '100%',
  padding: '0.5rem',
  background: '#0a0a0f',
  border: '1px solid #2a2a3a',
  borderRadius: '0.375rem',
  color: TEXT_PRIMARY,
  fontSize: '0.875rem',
});

const buttonStyle = (primary: boolean, disabled: boolean) => ({
  background: primary ? ACCENT_ORANGE : 'transparent',
  color: primary ? NAVY : TEXT_PRIMARY,
  border: primary ? 'none' : `1px solid ${PANEL_BORDER}`,
  borderRadius: '0.375rem',
  padding: '0.75rem',
  fontSize: '0.875rem',
  fontWeight: primary ? '600' : '500',
  cursor: disabled ? 'not-allowed' : 'pointer',
  opacity: disabled ? 0.5 : 1,
});

// Mask sensitive values for non-admin users
const maskValue = (value: string, isAdmin: boolean): string => {
  if (isAdmin) return value;
  if (!value) return '';
  return '•'.repeat(Math.min(value.length, 8));
};

// ---- Individual Tab Renders (defined before renderTabContent to avoid hoisting) ----

const renderGeneralTab = (s: GeneralSettings, canEdit: boolean) => (
  <>
    <CollapsibleGroupBox title="Application Settings" icon="🏢" width="95%">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Site Name
          </label>
          <input
            type="text"
            value={s.siteName}
            onChange={(e) => console.log('siteName changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Default Language
          </label>
          <select
            value={s.defaultLanguage}
            onChange={(e) => console.log('language changed')}
            disabled={!canEdit}
            style={selectStyle(!canEdit)}
          >
            <option value="English">English</option>
            <option value="German">German</option>
            <option value="French">French</option>
            <option value="Spanish">Spanish</option>
          </select>
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Items Per Page
          </label>
          <input
            type="number"
            value={s.itemsPerPage}
            onChange={(e) => console.log('itemsPerPage changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Date Format
          </label>
          <select
            value={s.dateFormat}
            onChange={(e) => console.log('dateFormat changed')}
            disabled={!canEdit}
            style={selectStyle(!canEdit)}
          >
            <option value="YYYY-MM-DD">YYYY-MM-DD</option>
            <option value="MM/DD/YYYY">MM/DD/YYYY</option>
            <option value="DD/MM/YYYY">DD/MM/YYYY</option>
          </select>
        </div>
      </div>
    </CollapsibleGroupBox>

    <CollapsibleGroupBox title="Display & Behavior" icon="🖥️" width="95%">
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <input
            type="checkbox"
            checked={s.enableNotifications}
            onChange={(e) => console.log('notifications changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
          <label style={{ margin: 0, color: TEXT_PRIMARY, cursor: !canEdit ? 'not-allowed' : 'pointer' }}>
            Enable System Notifications
          </label>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <input
            type="checkbox"
            checked={s.autoLogout}
            onChange={(e) => console.log('autoLogout changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
          <label style={{ margin: 0, color: TEXT_PRIMARY, cursor: !canEdit ? 'not-allowed' : 'pointer' }}>
            Enable Auto-Logout
          </label>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <label style={{ margin: 0, color: TEXT_MUTED, fontSize: '0.875rem', minWidth: '120px' }}>
            Auto-Logout After (minutes)
          </label>
          <input
            type="number"
            value={s.autoLogoutMinutes}
            onChange={(e) => console.log('autoLogoutMinutes changed')}
            disabled={!s.autoLogout || !canEdit}
            style={inputStyle(!s.autoLogout || !canEdit)}
          />
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <label style={{ margin: 0, color: TEXT_MUTED, fontSize: '0.875rem', minWidth: '120px' }}>
            Theme
          </label>
          <select
            value={s.theme}
            onChange={(e) => console.log('theme changed')}
            disabled={!canEdit}
            style={selectStyle(!canEdit)}
          >
            <option value="dark">Dark</option>
            <option value="light">Light</option>
          </select>
        </div>
      </div>
    </CollapsibleGroupBox>
  </>
);

const renderCoreAgentTab = (s: CoreAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Core Agent Configuration" icon="🖥️" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          API Base URL
        </label>
        <input
          type="text"
          value={s.apiBaseUrl}
          onChange={(e) => console.log('apiBaseUrl changed')}
          placeholder="http://localhost:8000/api"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          API Port
        </label>
        <input
          type="number"
          value={s.apiPort}
          onChange={(e) => console.log('apiPort changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          CORS Origins
        </label>
        <input
          type="text"
          value={s.corsOrigins}
          onChange={(e) => console.log('corsOrigins changed')}
          placeholder="http://localhost:3000"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Secret Key
        </label>
        <input
          type="password"
          value={maskValue(s.secretKey, canEdit)}
          onChange={(e) => console.log('secretKey changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Debug Mode
        </label>
        <input
          type="checkbox"
          checked={s.debugMode}
          onChange={(e) => console.log('debugMode changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderGameAgentTab = (s: GameAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Game Agent Configuration" icon="🎮" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Game Data Path
        </label>
        <input
          type="text"
          value={s.gameDataPath}
          onChange={(e) => console.log('gameDataPath changed')}
          placeholder="/Games/Star Citizen"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          P4K/DCB Path
        </label>
        <input
          type="text"
          value={s.p4kDcbPath}
          onChange={(e) => console.log('p4kDcbPath changed')}
          placeholder="Path to game data files"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Extraction Cooldown (seconds)
        </label>
        <input
          type="number"
          value={s.extractionCooldown}
          onChange={(e) => console.log('extractionCooldown changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Extraction Mode (0-3)
        </label>
        <select
          value={s.extractionMode}
          onChange={(e) => console.log('extractionMode changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="0">0 - Default</option>
          <option value="1">1 - Minimal Data</option>
          <option value="2">2 - Skip</option>
          <option value="3">3 - Custom</option>
        </select>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          DCB Record Version
        </label>
        <select
          value={s.dcbRecordVersion}
          onChange={(e) => console.log('dcbRecordVersion changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="v5">v5</option>
          <option value="v6">v6</option>
          <option value="v8">v8</option>
        </select>
      </div>
      <div style={{ color: TEXT_MUTED, fontSize: '0.75rem', fontStyle: 'italic', marginTop: '0.5rem' }}>
        Agent-internal: Parser detection (svarog vs scdatatools), handle tag semantics, ZSTD decompressor,
        and tool paths are handled automatically by the Game Agent.
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderFleetAgentTab = (s: FleetAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Fleet Agent Configuration" icon="🚢" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Ship Data Source
        </label>
        <select
          value={s.shipDataSource}
          onChange={(e) => console.log('shipDataSource changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="">Select Data Source</option>
          <option value="game-agent">Game Agent</option>
          <option value="manual">Manual Entry</option>
          <option value="uex">UEX Import</option>
        </select>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Loadout Tracking
        </label>
        <input
          type="checkbox"
          checked={s.loadoutTracking}
          onChange={(e) => console.log('loadoutTracking changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderWarehouseAgentTab = (s: WarehouseAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Warehouse Agent Configuration" icon="📦" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Ownership Tracking
        </label>
        <input
          type="checkbox"
          checked={s.ownershipTracking}
          onChange={(e) => console.log('ownershipTracking changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Default Quality
        </label>
        <input
          type="number"
          value={s.qualityDefault}
          onChange={(e) => console.log('qualityDefault changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderClassificationTab = (s: ClassificationSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Classification Configuration" icon="🏷️" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          ILG Mapping
        </label>
        <input
          type="text"
          value={s.ilgMapping}
          onChange={(e) => console.log('ilgMapping changed')}
          placeholder="Item Type → Light Group mappings"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Category Config
        </label>
        <input
          type="text"
          value={s.categoryConfig}
          onChange={(e) => console.log('categoryConfig changed')}
          placeholder="Category configuration"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Unclassified Bucket
        </label>
        <input
          type="checkbox"
          checked={s.unclassifiedBucket}
          onChange={(e) => console.log('unclassifiedBucket changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Size Tier Filtering
        </label>
        <input
          type="checkbox"
          checked={s.sizeTierFiltering}
          onChange={(e) => console.log('sizeTierFiltering changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Grade Tier Filtering
        </label>
        <input
          type="checkbox"
          checked={s.gradeTierFiltering}
          onChange={(e) => console.log('gradeTierFiltering changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Manufacturer Tracking
        </label>
        <input
          type="checkbox"
          checked={s.manufacturerTracking}
          onChange={(e) => console.log('manufacturerTracking changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Tag Tracking
        </label>
        <input
          type="checkbox"
          checked={s.tagTracking}
          onChange={(e) => console.log('tagTracking changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderTradingAgentTab = (s: TradingAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Trading Agent Configuration" icon="💱" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Market Data Source
        </label>
        <select
          value={s.marketDataSource}
          onChange={(e) => console.log('marketDataSource changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="">Select Source</option>
          <option value="uex">UEX</option>
          <option value="game-data">Game Data</option>
          <option value="manual">Manual</option>
        </select>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Player Trading
        </label>
        <input
          type="checkbox"
          checked={s.playerTrading}
          onChange={(e) => console.log('playerTrading changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          UEX API Key
        </label>
        <input
          type="password"
          value={maskValue(s.uexApiKey, canEdit)}
          onChange={(e) => console.log('uexApiKey changed')}
          placeholder="UEX API Key"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          UEX API Endpoint
        </label>
        <input
          type="text"
          value={s.uexApiEndpoint}
          onChange={(e) => console.log('uexApiEndpoint changed')}
          placeholder="https://uex.example.com/api"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderOrganisationAgentTab = (s: OrganisationAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Organisation Agent Configuration" icon="👥" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          RSI Integration
        </label>
        <input
          type="checkbox"
          checked={s.rsiIntegration}
          onChange={(e) => console.log('rsiIntegration changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Role System
        </label>
        <input
          type="checkbox"
          checked={s.roleSystem}
          onChange={(e) => console.log('roleSystem changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderRsiAgentTab = (s: RsiAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="RSI Agent Configuration" icon="🔐" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          RSI API Integration
        </label>
        <input
          type="checkbox"
          checked={s.rsiApiIntegration}
          onChange={(e) => console.log('rsiApiIntegration changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Organisation Combined
        </label>
        <input
          type="checkbox"
          checked={s.orgCombined}
          onChange={(e) => console.log('orgCombined changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderFinancialAgentTab = (s: FinancialAgentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Financial Agent Configuration" icon="💰" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Database URL
        </label>
        <input
          type="text"
          value={s.databaseUrl}
          onChange={(e) => console.log('databaseUrl changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Price Feed
        </label>
        <select
          value={s.priceFeed}
          onChange={(e) => console.log('priceFeed changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="">Select Feed</option>
          <option value="uex">UEX</option>
          <option value="game-data">Game Data</option>
          <option value="manual">Manual</option>
        </select>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Banking
        </label>
        <input
          type="checkbox"
          checked={s.bankingEnabled}
          onChange={(e) => console.log('bankingEnabled changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          UEX Pricing Source
        </label>
        <input
          type="text"
          value={s.uexPricingSource}
          onChange={(e) => console.log('uexPricingSource changed')}
          placeholder="UEX pricing data source URL"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderOcrReferenceDbTab = (s: OcrReferenceDbSettings, canEdit: boolean) => (
  <>
    <CollapsibleGroupBox title="OCR Configuration" icon="🔍" width="95%">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            OCR Confidence Threshold
          </label>
          <input
            type="number"
            value={s.ocrConfidence}
            onChange={(e) => console.log('ocrConfidence changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Icon Matching pHash
          </label>
          <input
            type="number"
            value={s.iconMatchingPhash}
            onChange={(e) => console.log('iconMatchingPhash changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
      </div>
    </CollapsibleGroupBox>

    <CollapsibleGroupBox title="Reference DB Content" icon="🗄️" width="95%">
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <input
            type="checkbox"
            checked={s.dbMigration}
            onChange={(e) => console.log('dbMigration changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
          <label style={{ margin: 0, color: TEXT_PRIMARY, cursor: !canEdit ? 'not-allowed' : 'pointer' }}>
            Enable DB Migration
          </label>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <input
            type="checkbox"
            checked={s.dbSeeding}
            onChange={(e) => console.log('dbSeeding changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
          <label style={{ margin: 0, color: TEXT_PRIMARY, cursor: !canEdit ? 'not-allowed' : 'pointer' }}>
            Enable DB Seeding
          </label>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <input
            type="checkbox"
            checked={s.contentVerification}
            onChange={(e) => console.log('contentVerification changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
          <label style={{ margin: 0, color: TEXT_PRIMARY, cursor: !canEdit ? 'not-allowed' : 'pointer' }}>
            Enable Content Verification
          </label>
        </div>
      </div>
    </CollapsibleGroupBox>
  </>
);

const renderAuthenticationTab = (s: AuthSettings, canEdit: boolean, isAdmin: boolean) => (
  <>
    <CollapsibleGroupBox title="Google OAuth Configuration" icon="🔑" width="95%">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1rem' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Client ID
          </label>
          <input
            type="text"
            value={s.googleClientId}
            onChange={(e) => console.log('googleClientId changed')}
            placeholder="Enter OAuth Client ID"
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Client Secret
          </label>
          <input
            type="password"
            value={maskValue(s.googleClientSecret, canEdit)}
            onChange={(e) => console.log('googleClientSecret changed')}
            placeholder="Enter OAuth Client Secret"
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Redirect URI
          </label>
          <input
            type="text"
            value={s.googleRedirectUri}
            onChange={(e) => console.log('googleRedirectUri changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
      </div>
    </CollapsibleGroupBox>

    <CollapsibleGroupBox title="Admin OS Account" icon="👤" width="95%">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1rem' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Username
          </label>
          <input
            type="text"
            value={s.adminOsUsername}
            onChange={(e) => console.log('adminOsUsername changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Password
          </label>
          <input
            type="password"
            value={maskValue(s.adminOsPassword, canEdit)}
            onChange={(e) => console.log('adminOsPassword changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Session Timeout (minutes)
          </label>
          <input
            type="number"
            value={s.adminSessionTimeout}
            onChange={(e) => console.log('adminSessionTimeout changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
      </div>
    </CollapsibleGroupBox>

    <CollapsibleGroupBox title="RSI Configuration" icon="🔐" width="95%">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1rem' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Google OAuth
          </label>
          <input
            type="checkbox"
            checked={s.rsiGoogleOAuthEnabled}
            onChange={(e) => console.log('rsiGoogleOAuthEnabled changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            Username/Password
          </label>
          <input
            type="checkbox"
            checked={s.rsiUsernamePasswordEnabled}
            onChange={(e) => console.log('rsiUsernamePasswordEnabled changed')}
            disabled={!canEdit}
            style={{ accentColor: ACCENT_ORANGE }}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
            API Rate Limit
          </label>
          <input
            type="number"
            value={s.rsiApiRateLimit}
            onChange={(e) => console.log('rsiApiRateLimit changed')}
            disabled={!canEdit}
            style={inputStyle(!canEdit)}
          />
        </div>
      </div>
    </CollapsibleGroupBox>

    <CollapsibleGroupBox title="Third-Party Tool Accounts" icon="🔗" width="95%">
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <label style={{ margin: 0, color: TEXT_PRIMARY, fontSize: '0.875rem' }}>
            Configure third-party tool credentials (e.g., UEX for pricing data)
          </label>
        </div>
        <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.5rem' }}>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ textAlign: 'left' }}>
                  <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Name</th>
                  <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Tool Type</th>
                  <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Username</th>
                  <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>API Endpoint</th>
                  <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Enabled</th>
                  <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {s.thirdPartyToolAccounts.map((account) => (
                  <tr key={account.id} style={{ borderBottom: '1px solid #2a2a3a' }}>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem' }}>
                      {account.name}
                    </td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>
                      {account.toolType}
                    </td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>
                      {account.username}
                    </td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>
                      {account.apiEndpoint}
                    </td>
                    <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                      <input
                        type="checkbox"
                        checked={account.enabled}
                        onChange={() => console.log('toggle account')}
                        disabled={!canEdit}
                      />
                    </td>
                    <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                      {!canEdit ? null : (
                        <button
                          onClick={() => console.log('remove account')}
                          style={{
                            background: 'transparent',
                            border: '1px solid #e74c3c',
                            color: RED,
                            borderRadius: '0.375rem',
                            padding: '0.2rem 0.5rem',
                            fontSize: '0.7rem',
                            cursor: 'pointer',
                          }}
                        >
                          ✕
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div style={{ marginTop: '0.5rem' }}>
          {canEdit ? (
            <button
              onClick={() => console.log('add third party tool')}
              style={{
                background: 'transparent',
                border: '1px solid #ff6b2c',
                color: ACCENT_ORANGE,
                borderRadius: '0.375rem',
                padding: '0.5rem 1rem',
                fontSize: '0.875rem',
                cursor: 'pointer',
              }}
            >
              + Add Third-Party Tool Account
            </button>
          ) : null}
        </div>
      </div>
    </CollapsibleGroupBox>

    <CollapsibleGroupBox title="User Permission Management" icon="👥" width="95%">
      <div style={{ color: TEXT_MUTED, fontSize: '0.875rem', marginBottom: '0.5rem' }}>
        Configure which settings tabs and features each user can access.
      </div>
      <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.5rem' }}>
        <div style={{ color: TEXT_MUTED, fontSize: '0.75rem', marginBottom: '0.5rem' }}>
          Current User: Admin (admin)
        </div>
        <div style={{ color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Permission management UI would allow admin to assign per-user tab access,
          feature access, agent management rights, and data set access.
        </div>
      </div>
    </CollapsibleGroupBox>
  </>
);

const renderReportingTab = (s: ReportingSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Reporting Configuration" icon="📊" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Report Scheduling
        </label>
        <input
          type="checkbox"
          checked={s.reportScheduling}
          onChange={(e) => console.log('reportScheduling changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Export Formats
        </label>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          {['csv', 'json', 'pdf'].map((fmt) => (
            <div key={fmt} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <input
                type="checkbox"
                checked={s.exportFormats.includes(fmt)}
                onChange={(e) => console.log('exportFormat changed')}
                disabled={!canEdit}
              />
              <label style={{ margin: 0, color: TEXT_PRIMARY, fontSize: '0.875rem' }}>{fmt.toUpperCase()}</label>
            </div>
          ))}
        </div>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Analytics Tracking
        </label>
        <input
          type="checkbox"
          checked={s.analyticsTracking}
          onChange={(e) => console.log('analyticsTracking changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderKnowledgeBaseTab = (s: KnowledgeBaseSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Knowledge Base Configuration" icon="📚" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Knowledge Base Sources
        </label>
        <input
          type="text"
          value={s.kbSources}
          onChange={(e) => console.log('kbSources changed')}
          placeholder="KB source URLs"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Recipe Management
        </label>
        <input
          type="checkbox"
          checked={s.recipeManagement}
          onChange={(e) => console.log('recipeManagement changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Guide URLs
        </label>
        <input
          type="text"
          value={s.guideUrls}
          onChange={(e) => console.log('guideUrls changed')}
          placeholder="Guide documentation URLs"
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderDeploymentTab = (s: DeploymentSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="Deployment Configuration" icon="🚀" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Profile Selection
        </label>
        <select
          value={s.profileSelection}
          onChange={(e) => console.log('profileSelection changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="dev">Development</option>
          <option value="qa">QA</option>
          <option value="prod">Production</option>
        </select>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Port Offsets
        </label>
        <input
          type="text"
          value={s.portOffsets}
          onChange={(e) => console.log('portOffsets changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Container Naming
        </label>
        <input
          type="text"
          value={s.containerNaming}
          onChange={(e) => console.log('containerNaming changed')}
          disabled={!canEdit}
          style={inputStyle(!canEdit)}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

const renderUserPreferencesTab = (s: UserPreferencesSettings, canEdit: boolean) => (
  <CollapsibleGroupBox title="User Preferences" icon="👤" width="95%">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Theme
        </label>
        <select
          value={s.theme}
          onChange={(e) => console.log('theme changed')}
          disabled={!canEdit}
          style={selectStyle(!canEdit)}
        >
          <option value="dark">Dark</option>
          <option value="light">Light</option>
        </select>
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Saved States
        </label>
        <input
          type="checkbox"
          checked={s.savedStates}
          onChange={(e) => console.log('savedStates changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
      <div>
        <label style={{ display: 'block', marginBottom: '0.25rem', color: TEXT_MUTED, fontSize: '0.75rem' }}>
          Notification Preferences
        </label>
        <input
          type="checkbox"
          checked={s.notificationPreferences}
          onChange={(e) => console.log('notificationPreferences changed')}
          disabled={!canEdit}
          style={{ accentColor: ACCENT_ORANGE }}
        />
      </div>
    </div>
  </CollapsibleGroupBox>
);

// ---- Network Services Tab ----

const NetworkServicesTab = ({
  services,
  canEdit,
  setDirty,
  discoveredAgents,
  apiBase,
}: {
  services: NetworkService[];
  canEdit: boolean;
  setDirty: (value: boolean) => void;
  discoveredAgents: DiscoveredAgent[];
  apiBase: string;
}) => {
  const [serviceList, setServiceList] = useState<NetworkService[]>(services);
  const [newService, setNewService] = useState<Partial<NetworkService>>({});

  // Matrix-based add form state
  const [selectedEnv, setSelectedEnv] = useState<string>('');
  const [selectedAgentType, setSelectedAgentType] = useState<string>('');

  const matrixEndpoints = selectedEnv && selectedAgentType
    ? AGENT_ENDPOINT_MATRIX[selectedEnv]?.[selectedAgentType]
    : null;

  const envOptions = Object.keys(AGENT_ENDPOINT_MATRIX);
  const agentTypeOptions = selectedEnv
    ? Object.keys(AGENT_ENDPOINT_MATRIX[selectedEnv] || {})
    : [];

  // Build a map of discovered agents by ID for live status lookup
  const agentStatusById = new Map(
    discoveredAgents.map((a) => [a.agent_id, a])
  );

  // ── Auto-add discovered agents to Network Services ──
  // When the Core backend discovers agents via broadcast autodiscovery,
  // automatically add them as network services so they appear in the
  // Network Services list with live heartbeat tracking.
  useEffect(() => {
    const alreadyLinked = new Set(
      serviceList
        .filter((s) => s.linkedAgentId)
        .map((s) => s.linkedAgentId)
    );

    const newServices = discoveredAgents
      .filter((agent) => !alreadyLinked.has(agent.agent_id))
      .map((agent) => ({
        id: `svc-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        name: agent.metadata.description || `${agent.agent_type}-${agent.agent_role}`,
        type: agent.agent_type,
        host: agent.host,
        port: agent.port.toString(),
        enabled: true,
        connected: agent.status === 'running',
        local: agent.host === 'localhost',
        isCore: false,
        linkedAgentId: agent.agent_id,
      }));

    if (newServices.length > 0) {
      setServiceList((prev) => [...prev, ...newServices]);
      setDirty(true);
    }
  }, [discoveredAgents, serviceList.length]);

  const addService = () => {
    if (!newService.name || !newService.host || !newService.port || !newService.type) return;
    const svc: NetworkService = {
      id: `svc-${Date.now()}`,
      name: newService.name,
      type: newService.type,
      host: newService.host,
      port: newService.port,
      enabled: newService.enabled ?? true,
      connected: false,
      local: false,
      isCore: false,
      linkedAgentId: newService.linkedAgentId,
    };
    setServiceList([...serviceList, svc]);
    setNewService({});
    setSelectedEnv('');
    setSelectedAgentType('');
    setDirty(true);
  };

  const addFromMatrix = () => {
    if (!matrixEndpoints) return;
    const svc: NetworkService = {
      id: `svc-${Date.now()}`,
      name: matrixEndpoints.name,
      type: selectedAgentType,
      host: matrixEndpoints.host,
      port: matrixEndpoints.port,
      enabled: true,
      connected: false,
      local: matrixEndpoints.host === 'localhost',
      isCore: false,
    };
    setServiceList([...serviceList, svc]);
    setSelectedEnv('');
    setSelectedAgentType('');
    setDirty(true);
  };

  const addFromDiscoveredAgent = (agent: DiscoveredAgent) => {
    const svc: NetworkService = {
      id: `svc-${Date.now()}`,
      name: agent.metadata.description || `${agent.agent_type}-${agent.agent_role}`,
      type: agent.agent_type,
      host: agent.host,
      port: agent.port.toString(),
      enabled: true,
      connected: agent.status === 'running',
      local: agent.host === 'localhost',
      isCore: false,
      linkedAgentId: agent.agent_id,
    };
    setServiceList([...serviceList, svc]);
    setDirty(true);
  };

  const removeService = (id: string) => {
    setServiceList(serviceList.filter((s) => s.id !== id));
    setDirty(true);
  };

  const toggleEnabled = (id: string) => {
    setServiceList(serviceList.map((s) => (s.id === id ? { ...s, enabled: !s.enabled } : s)));
    setDirty(true);
  };

  const testConnection = (service: NetworkService) => {
    console.log(`Testing connection to ${service.name} at ${service.host}:${service.port}`);
    setServiceList(serviceList.map((s) =>
      s.id === service.id ? { ...s, connected: true } : s
    ));
    setTimeout(() => {
      setServiceList(serviceList.map((s) =>
        s.id === service.id ? { ...s, connected: false } : s
      ));
    }, 3000);
  };

  const toggleConnection = (service: NetworkService) => {
    console.log(`Toggling connection to ${service.name} at ${service.host}:${service.port}`);
    setServiceList(serviceList.map((s) =>
      s.id === service.id ? { ...s, connected: !s.connected } : s
    ));
  };

  // Get live status for a service (from linked agent heartbeat if available)
  const getServiceStatus = (service: NetworkService) => {
    if (service.linkedAgentId) {
      const agent = agentStatusById.get(service.linkedAgentId);
      if (agent) {
        return {
          status: agent.status === 'stale' ? 'stale' : agent.status,
          lastHeartbeat: agent.last_heartbeat,
          agentType: agent.agent_type,
          agentRole: agent.agent_role,
        };
      }
    }
    return {
      status: service.connected ? 'connected' : 'disconnected',
      lastHeartbeat: null,
      agentType: null,
      agentRole: null,
    };
  };

  const statusColor = (status: string) => {
    switch (status) {
      case 'running':
      case 'connected': return GREEN;
      case 'stale': return '#f39c12';
      case 'disconnected':
      case 'stopping':
      case 'stopped': return RED;
      default: return TEXT_MUTED;
    }
  };

  return (
    <CollapsibleGroupBox title="Network Services" icon="🌐" width="95%">
      {/* Matrix-Based Add Service (Environment + Agent Type) */}
      {canEdit && (
        <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.75rem', marginBottom: '1rem' }}>
          <div style={{ color: TEXT_MUTED, fontSize: '0.75rem', marginBottom: '0.5rem' }}>Add from Agent Matrix</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: '0.5rem' }}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
              <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Environment</label>
              <select
                value={selectedEnv}
                onChange={(e) => {
                  setSelectedEnv(e.target.value);
                  setSelectedAgentType('');
                }}
                style={{
                  width: '100%',
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                }}
              >
                <option value="">Select environment</option>
                {envOptions.map((env) => (
                  <option key={env} value={env}>{env.toUpperCase()}</option>
                ))}
              </select>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
              <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Agent Type</label>
              <select
                value={selectedAgentType}
                onChange={(e) => setSelectedAgentType(e.target.value)}
                disabled={!selectedEnv}
                style={{
                  width: '100%',
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                }}
              >
                <option value="">Select agent type</option>
                {agentTypeOptions.map((type) => (
                  <option key={type} value={type}>{type}</option>
                ))}
              </select>
            </div>
            {matrixEndpoints && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Resolved Endpoint</label>
                <div style={{ color: TEXT_PRIMARY, fontSize: '0.8rem', fontFamily: 'monospace' }}>
                  {matrixEndpoints.host}:{matrixEndpoints.port}
                </div>
                <div style={{ color: TEXT_MUTED, fontSize: '0.7rem' }}>
                  {matrixEndpoints.description}
                </div>
              </div>
            )}
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: '0.5rem' }}>
              <button
                onClick={addFromMatrix}
                disabled={!canEdit || !matrixEndpoints}
                style={{
                  background: ACCENT_ORANGE,
                  color: NAVY,
                  border: 'none',
                  borderRadius: '0.375rem',
                  padding: '0.4rem 0.75rem',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  cursor: !matrixEndpoints ? 'not-allowed' : 'pointer',
                  opacity: !matrixEndpoints ? 0.5 : 1,
                }}
              >
                Add from Matrix
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Manual Add Service Form */}
      {canEdit && (
        <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.75rem', marginBottom: '1rem' }}>
          <div style={{ color: TEXT_MUTED, fontSize: '0.75rem', marginBottom: '0.5rem' }}>Add Network Service (Manual)</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(100px, 1fr))', gap: '0.5rem' }}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
              <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Name</label>
              <input
                type="text"
                value={newService.name || ''}
                onChange={(e) => setNewService({ ...newService, name: e.target.value })}
                placeholder="Service name"
                style={{
                  width: '100%',
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                }}
              />
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
              <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Type</label>
              <input
                type="text"
                value={newService.type || ''}
                onChange={(e) => setNewService({ ...newService, type: e.target.value })}
                placeholder="e.g., database"
                style={{
                  width: '100%',
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                }}
              />
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
              <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Host (IP or hostname)</label>
              <input
                type="text"
                value={newService.host || ''}
                onChange={(e) => setNewService({ ...newService, host: e.target.value })}
                placeholder="localhost"
                style={{
                  width: '100%',
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                }}
              />
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
              <label style={{ fontSize: '0.75rem', color: TEXT_MUTED }}>Port</label>
              <input
                type="text"
                value={newService.port || ''}
                onChange={(e) => setNewService({ ...newService, port: e.target.value })}
                placeholder="8000"
                style={{
                  width: '100%',
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                }}
              />
            </div>
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: '0.5rem' }}>
              <button
                onClick={addService}
                disabled={!canEdit || !newService.name || !newService.host || !newService.port || !newService.type}
                style={{
                  background: ACCENT_ORANGE,
                  color: NAVY,
                  border: 'none',
                  borderRadius: '0.375rem',
                  padding: '0.4rem 0.75rem',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                Add Service
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Add from Discovered Agents (Autodiscovery) */}
      {canEdit && discoveredAgents.length > 0 && (
        <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.75rem', marginBottom: '1rem' }}>
          <div style={{ color: TEXT_MUTED, fontSize: '0.75rem', marginBottom: '0.5rem' }}>Add from Discovered Agents</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
            {discoveredAgents.map((agent) => {
              const alreadyLinked = serviceList.some((s) => s.linkedAgentId === agent.agent_id);
              return (
                <button
                  key={agent.agent_id}
                  onClick={() => addFromDiscoveredAgent(agent)}
                  disabled={alreadyLinked}
                  style={{
                    background: alreadyLinked ? TEXT_MUTED : ACCENT_ORANGE,
                    color: NAVY,
                    border: '1px solid #ff6b2c',
                    borderRadius: '0.375rem',
                    padding: '0.4rem 0.6rem',
                    fontSize: '0.75rem',
                    cursor: alreadyLinked ? 'not-allowed' : 'pointer',
                    opacity: alreadyLinked ? 0.5 : 1,
                    whiteSpace: 'nowrap',
                  }}
                >
                  {agent.agent_type} ({agent.deploy_env}){' '}
                  {agent.status === 'stale' ? '⚠' : '✓'}
                </button>
              );
            })}
          </div>
          <div style={{ color: TEXT_MUTED, fontSize: '0.7rem', marginTop: '0.25rem' }}>
            ⚠ = stale (no recent heartbeat). Click to add as a network service with live status tracking.
          </div>
        </div>
      )}

      {/* Services Table */}
      <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.5rem' }}>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ textAlign: 'left' }}>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Name</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Type</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Host:Port</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Status</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Enabled</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Agent Link</th>
                {canEdit && <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Actions</th>}
              </tr>
            </thead>
            <tbody>
              {serviceList.map((service) => {
                const svcStatus = getServiceStatus(service);
                const linkedAgent = service.linkedAgentId ? agentStatusById.get(service.linkedAgentId) : null;
                return (
                  <tr key={service.id} style={{ borderBottom: '1px solid #2a2a3a' }}>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem' }}>{service.name}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{service.type}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center', fontFamily: 'monospace' }}>{service.host}:{service.port}</td>
                    <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                      <span style={{ color: statusColor(svcStatus.status), fontSize: '0.75rem', fontWeight: '600' }}>
                        {svcStatus.status.charAt(0).toUpperCase() + svcStatus.status.slice(1)}
                      </span>
                    </td>
                    <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                      <input
                        type="checkbox"
                        checked={service.enabled}
                        onChange={() => toggleEnabled(service.id)}
                        disabled={!canEdit || service.isCore}
                        style={{ accentColor: ACCENT_ORANGE }}
                      />
                    </td>
                    <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                      {linkedAgent ? (
                        <span style={{ color: GREEN, fontSize: '0.7rem' }}>
                          {linkedAgent.agent_type}/{linkedAgent.deploy_env}
                        </span>
                      ) : (
                        <span style={{ color: TEXT_MUTED, fontSize: '0.7rem' }}>{service.isCore ? 'core' : '—'}</span>
                      )}
                    </td>
                    {canEdit && (
                      <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                        <button
                          onClick={() => testConnection(service)}
                          disabled={service.isCore}
                          style={{
                            background: 'transparent',
                            color: service.isCore ? TEXT_MUTED : ACCENT_ORANGE,
                            border: '1px solid #ff6b2c',
                            borderRadius: '0.375rem',
                            padding: '0.2rem 0.5rem',
                            fontSize: '0.7rem',
                            cursor: service.isCore ? 'not-allowed' : 'pointer',
                          }}
                        >
                          Test
                        </button>
                        <button
                          onClick={() => removeService(service.id)}
                          disabled={service.isCore}
                          style={{
                            background: 'transparent',
                            color: service.isCore ? TEXT_MUTED : RED,
                            border: '1px solid #e74c3c',
                            borderRadius: '0.375rem',
                            padding: '0.2rem 0.5rem',
                            fontSize: '0.7rem',
                            cursor: service.isCore ? 'not-allowed' : 'pointer',
                            marginLeft: '0.25rem',
                          }}
                        >
                          Remove
                        </button>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </CollapsibleGroupBox>
  );
};

// ---- Build Versions Tab ----

const renderBuildVersionsTab = (
  builds: BuildVersionInfo[],
  loading: boolean,
  error: string | null,
  API_BASE: string,
) => {
  if (loading) {
    return (
      <CollapsibleGroupBox title="Build Versions" icon="🏗️" width="95%">
        <div style={{ padding: '2rem', textAlign: 'center', color: TEXT_MUTED }}>
          Loading discovered builds…
        </div>
      </CollapsibleGroupBox>
    );
  }

  if (error) {
    return (
      <CollapsibleGroupBox title="Build Versions" icon="🏗️" width="95%">
        <div style={{ padding: '1rem', color: RED }}>
          {error}
        </div>
      </CollapsibleGroupBox>
    );
  }

  if (builds.length === 0) {
    return (
      <CollapsibleGroupBox title="Build Versions" icon="🏗️" width="95%">
        <div style={{ padding: '1.5rem', textAlign: 'center', color: TEXT_MUTED }}>
          No build versions registered yet. Agents will appear here automatically when they
          register with the Core backend via autodiscovery.
        </div>
      </CollapsibleGroupBox>
    );
  }

  const envColor = (env: string) => {
    switch (env.toUpperCase()) {
      case 'LIVE': return GREEN;
      case 'PTU': return '#f39c12';
      case 'EPTU': return '#9b59b6';
      case 'TECH-PREVIEW': return '#e74c3c';
      default: return TEXT_MUTED;
    }
  };

  return (
    <CollapsibleGroupBox title="Build Versions" icon="🏗️" width="95%">
      {builds.length === 0 && (
        <div style={{ padding: '1.5rem', textAlign: 'center', color: TEXT_MUTED }}>
          No build versions registered yet. Agents will appear here automatically when they
          register with the Core backend via autodiscovery.
        </div>
      )}

      {builds.length > 0 && (
        <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.5rem', overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ textAlign: 'left' }}>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Build #</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Game Version</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Env</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Release</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Hotfix</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Discovered By</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Agent Count</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>{'Last Seen'}</th>
              </tr>
            </thead>
            <tbody>
              {builds.map((build) => {
                return (
                  <tr key={build.build_number} style={{ borderBottom: '1px solid #2a2a3a' }}>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', fontFamily: 'monospace' }}>{build.build_number}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{build.game_version}</td>
                    <td style={{ padding: '0.5rem', color: envColor(build.environment), fontSize: '0.8rem', textAlign: 'center' }}>{build.environment}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{build.release_version || '—'}</td>
                    <td style={{ padding: '0.5rem', color: build.is_hotfix ? '#f39c12' : TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>{build.is_hotfix ? 'Yes' : '—'}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center', fontFamily: 'monospace' }}>{build.discovered_by}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{build.agent_count}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center', fontFamily: 'monospace' }}>
                      {build.last_heartbeat ? new Date(build.last_heartbeat * 1000).toLocaleTimeString() : 'never'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </CollapsibleGroupBox>
  );
};

// ---- Agents Tab ----

const renderAgentsTab = (
  agents: DiscoveredAgent[],
  loading: boolean,
  error: string | null,
  canEdit: boolean,
  API_BASE: string,
  setDiscoveredAgents: (agents: DiscoveredAgent[]) => void,
  setAgentsError: (error: string | null) => void,
) => {
  if (loading) {
    return (
      <CollapsibleGroupBox title="Discovered Agents" icon="🤖" width="95%">
        <div style={{ padding: '2rem', textAlign: 'center', color: TEXT_MUTED }}>
          Loading discovered agents…
        </div>
      </CollapsibleGroupBox>
    );
  }

  if (error) {
    return (
      <CollapsibleGroupBox title="Discovered Agents" icon="🤖" width="95%">
        <div style={{ padding: '1rem', color: RED }}>
          {error}
        </div>
      </CollapsibleGroupBox>
    );
  }

  const statusColor = (status: string) => {
    switch (status) {
      case 'running': return GREEN;
      case 'stale': return '#f39c12';
      case 'stopping':
      case 'stopped': return RED;
      default: return TEXT_MUTED;
    }
  };

  return (
    <CollapsibleGroupBox title="Discovered Agents" icon="🤖" width="95%">
      {agents.length === 0 && (
        <div style={{ padding: '1.5rem', textAlign: 'center', color: TEXT_MUTED }}>
          No agents discovered yet. Agents appear here automatically when they
          register with the Core backend via autodiscovery.
        </div>
      )}

      {agents.length > 0 && (
        <div style={{ background: '#0a0a0f', border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.5rem', overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ textAlign: 'left' }}>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Agent ID</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Type</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Role</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Env</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Host:Port</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Status</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Version</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem' }}>Capabilities</th>
                <th style={{ padding: '0.5rem', color: TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center' }}>Last Heartbeat</th>
              </tr>
            </thead>
            <tbody>
              {agents.map((agent) => {
                const lastBeat = agent.last_heartbeat
                  ? new Date(agent.last_heartbeat * 1000).toLocaleTimeString()
                  : 'never';
                const isStale = agent.status === 'stale';
                return (
                  <tr key={agent.agent_id} style={{ borderBottom: '1px solid #2a2a3a' }}>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', fontFamily: 'monospace' }}>{agent.agent_id}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{agent.agent_type}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{agent.agent_role}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{agent.deploy_env}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center', fontFamily: 'monospace' }}>{agent.host}:{agent.port}</td>
                    <td style={{ padding: '0.5rem', textAlign: 'center' }}>
                      <span style={{ color: statusColor(agent.status), fontSize: '0.75rem', fontWeight: '600' }}>
                        {isStale ? '⚠ Stale' : agent.status.charAt(0).toUpperCase() + agent.status.slice(1)}
                      </span>
                    </td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.8rem', textAlign: 'center' }}>{agent.version}</td>
                    <td style={{ padding: '0.5rem', color: TEXT_PRIMARY, fontSize: '0.75rem', textAlign: 'center' }}>
                      {agent.capabilities.join(', ') || '—'}
                    </td>
                    <td style={{ padding: '0.5rem', color: isStale ? '#f39c12' : TEXT_MUTED, fontSize: '0.7rem', textAlign: 'center', fontFamily: 'monospace' }}>{lastBeat}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <div style={{ marginTop: '1rem', display: 'flex', gap: '0.5rem', justifyContent: 'flex-end' }}>
        <button
          onClick={() => {
            // Refresh agents list
            fetch(`${API_BASE}/agents/list`)
              .then((res) => res.json())
              .then((data) => setDiscoveredAgents(data.agents || []))
              .catch((err) => setAgentsError(err instanceof Error ? err.message : 'Refresh failed'));
          }}
          disabled={loading}
          style={{
            background: ACCENT_ORANGE,
            color: NAVY,
            border: 'none',
            borderRadius: '0.375rem',
            padding: '0.4rem 0.75rem',
            fontSize: '0.875rem',
            fontWeight: '600',
            cursor: loading ? 'not-allowed' : 'pointer',
            opacity: loading ? 0.6 : 1,
          }}
        >
          🔄 Refresh
        </button>
      </div>
    </CollapsibleGroupBox>
  );
};

// ---- Agent Config Tab ----

const renderAgentConfigTab = (
  agents: DiscoveredAgent[],
  loading: boolean,
  error: string | null,
  API_BASE: string,
  agentConfigs: Map<string, AgentConfig>,
  setAgentConfig: (agentId: string, config: any) => void,
) => {
  if (loading) {
    return (
      <CollapsibleGroupBox title="Agent Configuration" icon="🔧" width="95%">
        <div style={{ padding: '2rem', textAlign: 'center', color: TEXT_MUTED }}>
          Loading agent configuration…
        </div>
      </CollapsibleGroupBox>
    );
  }

  if (error) {
    return (
      <CollapsibleGroupBox title="Agent Configuration" icon="🔧" width="95%">
        <div style={{ padding: '1rem', color: RED }}>
          {error}
        </div>
      </CollapsibleGroupBox>
    );
  }

  if (agents.length === 0) {
    return (
      <CollapsibleGroupBox title="Agent Configuration" icon="🔧" width="95%">
        <div style={{ padding: '1.5rem', textAlign: 'center', color: TEXT_MUTED }}>
          No agents discovered yet. Agents will appear here automatically when they
          register with the Core backend via autodiscovery.
        </div>
      </CollapsibleGroupBox>
    );
  }

  return (
    <CollapsibleGroupBox title="Agent Configuration" icon="🔧" width="95%">
      {agents.map((agent) => {
        const cfg = agentConfigs.get(agent.agent_id);
        const currentGameRoot = cfg?.game_root_path || '';
        return (
          <div key={agent.agent_id} style={{ borderBottom: '1px solid #2a2a3a', padding: '0.75rem', background: '#0a0a0f', marginBottom: '0.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
              <span style={{ color: TEXT_PRIMARY, fontWeight: '600', fontSize: '0.875rem', fontFamily: 'monospace' }}>{agent.agent_id}</span>
              <span style={{ color: TEXT_MUTED, fontSize: '0.75rem' }}>{agent.agent_type}/{agent.agent_role} ({agent.deploy_env})</span>
            </div>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <input
                type="text"
                value={cfg?.game_root_path || ''}
                onChange={(e) => setAgentConfig(agent.agent_id, { ...cfg, game_root_path: e.target.value })}
                placeholder="e.g., /home/user/Star Citizen LIVE"
                style={{
                  flex: 1,
                  padding: '0.4rem',
                  background: '#0a0a0f',
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.375rem',
                  color: TEXT_PRIMARY,
                  fontSize: '0.875rem',
                  fontFamily: 'monospace',
                }}
              />
              <button
                onClick={() => setAgentConfig(agent.agent_id, { ...cfg, game_root_path: '' })}
                disabled={!cfg?.game_root_path}
                style={{
                  background: ACCENT_ORANGE,
                  color: NAVY,
                  border: 'none',
                  borderRadius: '0.375rem',
                  padding: '0.4rem 0.6rem',
                  fontSize: '0.75rem',
                  fontWeight: '600',
                  cursor: !cfg?.game_root_path ? 'not-allowed' : 'pointer',
                }}
              >
                Clear
              </button>
            </div>
          </div>
        );
      })}
    </CollapsibleGroupBox>
  );
};

// ---- Render Tab Content (defined AFTER all render*Tab functions) ----

const renderTabContent = (subTab: string, s: AllSettings, canEditFn: (id: string) => boolean, isAdmin: boolean, authTier: AuthTier, setDirty: (value: boolean) => void, discoveredAgents: DiscoveredAgent[], API_BASE: string, setDiscoveredAgents: (agents: DiscoveredAgent[]) => void, setAgentsError: (error: string | null) => void, agentsLoading: boolean, agentsError: string | null, buildVersions: BuildVersionInfo[], buildVersionsLoading: boolean, buildVersionsError: string | null, setAgentConfig: (agentId: string, config: any) => void, agentConfigs: Map<string, AgentConfig>) => {
  switch (subTab) {
    // General sub-tabs
    case 'general-settings':
      return renderGeneralTab(s.general, canEditFn('general'));
    case 'user-preferences':
      return renderUserPreferencesTab(s.userPreferences, canEditFn('user-preferences'));
    case 'auth-settings':
      return renderAuthenticationTab(s.authentication, canEditFn('authentication'), isAdmin);
    case 'ocr-settings':
    case 'reference-db':
      return renderOcrReferenceDbTab(s.ocrReferenceDb, canEditFn('ocr-reference-db'));
    case 'reporting-settings':
      return renderReportingTab(s.reporting, canEditFn('reporting'));
    case 'kb-settings':
      return renderKnowledgeBaseTab(s.knowledgeBase, canEditFn('knowledge-base'));
    case 'deployment-settings':
      return renderDeploymentTab(s.deployment, canEditFn('deployment'));
    case 'build-versions':
      return renderBuildVersionsTab(buildVersions, buildVersionsLoading, buildVersionsError, API_BASE);
    case 'agent-config':
      return renderAgentConfigTab(discoveredAgents, agentsLoading, agentsError, API_BASE, agentConfigs, setAgentConfig);

    // Core Agent sub-tabs
    case 'core-api':
    case 'core-debug':
      return renderCoreAgentTab(s.coreAgent, canEditFn('core-agent'));

    // Game Agent sub-tabs
    case 'game-data':
    case 'game-extraction':
      return renderGameAgentTab(s.gameAgent, canEditFn('game-agent'));

    // Fleet Agent sub-tabs
    case 'fleet-settings':
    case 'fleet-loadout':
      return renderFleetAgentTab(s.fleetAgent, canEditFn('fleet-agent'));

    // Warehouse Agent sub-tabs
    case 'warehouse-inventory':
    case 'warehouse-ownership':
      return renderWarehouseAgentTab(s.warehouseAgent, canEditFn('warehouse-agent'));

    // Trading Agent sub-tabs
    case 'trading-market':
    case 'trading-player':
      return renderTradingAgentTab(s.tradingAgent, canEditFn('trading-agent'));

    // Organisation Agent sub-tabs
    case 'org-membership':
    case 'org-roles':
      return renderOrganisationAgentTab(s.organisationAgent, canEditFn('organisation-agent'));

    // RSI Agent sub-tabs
    case 'rsi-settings':
    case 'rsi-admin':
      return renderRsiAgentTab(s.rsiAgent, canEditFn('rsi-agent'));

    // Financial Agent sub-tabs
    case 'financial-price':
    case 'financial-banking':
      return renderFinancialAgentTab(s.financialAgent, canEditFn('financial-agent'));

    // Top-level fallbacks
    case 'general':
      return renderGeneralTab(s.general, canEditFn('general'));
    case 'core-agent':
      return renderCoreAgentTab(s.coreAgent, canEditFn('core-agent'));
    case 'game-agent':
      return renderGameAgentTab(s.gameAgent, canEditFn('game-agent'));
    case 'fleet-agent':
      return renderFleetAgentTab(s.fleetAgent, canEditFn('fleet-agent'));
    case 'warehouse-agent':
      return renderWarehouseAgentTab(s.warehouseAgent, canEditFn('warehouse-agent'));
    case 'classification':
      return renderClassificationTab(s.classification, canEditFn('classification'));
    case 'trading-agent':
      return renderTradingAgentTab(s.tradingAgent, canEditFn('trading-agent'));
    case 'organisation-agent':
      return renderOrganisationAgentTab(s.organisationAgent, canEditFn('organisation-agent'));
    case 'rsi-agent':
      return renderRsiAgentTab(s.rsiAgent, canEditFn('rsi-agent'));
    case 'financial-agent':
      return renderFinancialAgentTab(s.financialAgent, canEditFn('financial-agent'));
    case 'agents':
      return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn('agents'), API_BASE, setDiscoveredAgents, setAgentsError);
    case 'ocr-reference-db':
      return renderOcrReferenceDbTab(s.ocrReferenceDb, canEditFn('ocr-reference-db'));
    case 'network-services':
      return <NetworkServicesTab services={s.networkServices} canEdit={canEditFn('network-services')} setDirty={setDirty} discoveredAgents={discoveredAgents} apiBase={API_BASE} />;
    case 'authentication':
      return renderAuthenticationTab(s.authentication, canEditFn('authentication'), isAdmin);
    case 'reporting':
      return renderReportingTab(s.reporting, canEditFn('reporting'));
    case 'knowledge-base':
      return renderKnowledgeBaseTab(s.knowledgeBase, canEditFn('knowledge-base'));
    case 'deployment':
      return renderDeploymentTab(s.deployment, canEditFn('deployment'));
    default:
      return <div>Unknown tab</div>;
  }
};

export function SettingsCanvas({ isAuthenticated = false, authTier = null, userName = '', userPermissions = null }: { isAuthenticated?: boolean; authTier?: AuthTier | null; userName?: string; userPermissions?: UserPermission | null }) {
  const [activeTab, setActiveTab] = useState<string>('general');
  const [subTab, setSubTab] = useState<string>('general-settings');
  const [dirty, setDirty] = useState(false);
  const [loading, setLoading] = useState(false);
  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle');

  // Read auth state from localStorage (set by App.tsx login)
  const [storedAuthTier, setStoredAuthTier] = useState<AuthTier | null>(null);
  const [storedUserName, setStoredUserName] = useState<string>('');
  const [storedUserPermissions, setStoredUserPermissions] = useState<UserPermission | null>(null);

  useEffect(() => {
    try {
      const auth = localStorage.getItem('oam-auth');
      if (auth) {
        const parsed = JSON.parse(auth);
        setStoredAuthTier(parsed.tier);
        setStoredUserName(parsed.userName);
        setStoredUserPermissions(parsed.permissions);
      }
    } catch (e) {
      console.error('Failed to load auth settings:', e);
    }
  }, []);

  const effectiveAuthTier = authTier || storedAuthTier || null;
  const effectiveUserName = userName || storedUserName || '';
  const effectiveUserPermissions = userPermissions || storedUserPermissions || null;

  const isAdmin = effectiveAuthTier === 'admin';

  // All tabs always visible to all users
  const visibleTabs = TOP_LEVEL_TABS;

  const validTab = TOP_LEVEL_TABS.some((t) => t.id === activeTab) ? activeTab : TOP_LEVEL_TABS[0].id;

  const canViewTab = (tabId: string) => true;

  const canEditTab = (tabId: string) => {
    // Authentication and Account Management require admin tier
    if (tabId === 'authentication' || tabId === 'auth-settings') return isAdmin;
    return true;
  };

  // ---- Default settings ----

  const defaultGeneral: GeneralSettings = {
    siteName: 'Star Citizen ORG Asset Management',
    defaultLanguage: 'English',
    itemsPerPage: '25',
    dateFormat: 'YYYY-MM-DD',
    enableNotifications: true,
    autoLogout: false,
    autoLogoutMinutes: '30',
    theme: 'dark',
  };

  const defaultCoreAgent: CoreAgentSettings = {
    apiBaseUrl: 'http://localhost:8000/api',
    apiPort: '8000',
    debugMode: false,
    corsOrigins: 'http://localhost:3000',
    secretKey: '',
  };

  const defaultGameAgent: GameAgentSettings = {
    gameDataPath: '',
    p4kDcbPath: '',
    extractionCooldown: '3600',
    databaseUrl: '',
    extractionMode: '0',
    dcbRecordVersion: 'v8',
  };

  const defaultFleetAgent: FleetAgentSettings = {
    databaseUrl: '',
    shipDataSource: '',
    loadoutTracking: false,
  };

  const defaultWarehouseAgent: WarehouseAgentSettings = {
    databaseUrl: '',
    ownershipTracking: false,
    qualityDefault: '500',
  };

  const defaultClassification: ClassificationSettings = {
    ilgMapping: '',
    categoryConfig: '',
    unclassifiedBucket: true,
    sizeTierFiltering: false,
    gradeTierFiltering: false,
    manufacturerTracking: false,
    tagTracking: false,
  };

  const defaultTradingAgent: TradingAgentSettings = {
    databaseUrl: '',
    marketDataSource: '',
    playerTrading: false,
    uexApiKey: '',
    uexApiEndpoint: '',
  };

  const defaultOrganisationAgent: OrganisationAgentSettings = {
    databaseUrl: '',
    rsiIntegration: false,
    roleSystem: false,
  };

  const defaultRsiAgent: RsiAgentSettings = {
    databaseUrl: '',
    rsiApiIntegration: false,
    orgCombined: false,
  };

  const defaultFinancialAgent: FinancialAgentSettings = {
    databaseUrl: '',
    priceFeed: '',
    bankingEnabled: false,
    uexPricingSource: '',
  };

  const defaultOcrReferenceDb: OcrReferenceDbSettings = {
    ocrConfidence: '80',
    iconMatchingPhash: '85',
    dbMigration: false,
    dbSeeding: false,
    contentVerification: false,
  };

  const defaultReporting: ReportingSettings = {
    reportScheduling: false,
    exportFormats: ['csv', 'json'],
    analyticsTracking: false,
  };

  const defaultKnowledgeBase: KnowledgeBaseSettings = {
    kbSources: '',
    recipeManagement: false,
    guideUrls: '',
  };

  const defaultDeployment: DeploymentSettings = {
    profileSelection: 'qa',
    portOffsets: '',
    containerNaming: 'sc-oam-app',
  };

  const defaultUserPreferences: UserPreferencesSettings = {
    theme: 'dark',
    savedStates: true,
    notificationPreferences: true,
  };

  const defaultAuth: AuthSettings = {
    googleClientId: '',
    googleClientSecret: '',
    googleRedirectUri: 'http://localhost:8000/api/auth/google/callback',
    adminOsUsername: '',
    adminOsPassword: '',
    adminSessionTimeout: '480',
    rsiGoogleOAuthEnabled: false,
    rsiUsernamePasswordEnabled: false,
    rsiApiRateLimit: '60',
    tokenVaultEnabled: false,
    thirdPartyToolAccounts: [],
  };

  const defaultNetworkServices: NetworkService[] = [
    { id: 'core-backend', name: 'Core Backend', type: 'core', host: 'localhost', port: '8000', enabled: true, connected: true, local: true, isCore: true },
    { id: 'core-db', name: 'Core Database', type: 'core', host: 'localhost', port: '5432', enabled: true, connected: true, local: true, isCore: true },
    { id: 'core-frontend', name: 'Core Frontend', type: 'core', host: 'localhost', port: '3000', enabled: true, connected: true, local: true, isCore: true },
  ];

  const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api';

  const setAgentConfig = async (agentId: string, config: any) => {
    try {
      const res = await fetch(`${API_BASE}/agents/${agentId}/config`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
      });
      if (!res.ok) {
        throw new Error(`Failed to update config: ${res.status}`);
      }
    } catch (err) {
      console.error('Failed to update agent config:', err);
    }
  };

  const [settings, setSettings] = useState<AllSettings>({
    general: defaultGeneral,
    coreAgent: defaultCoreAgent,
    gameAgent: defaultGameAgent,
    fleetAgent: defaultFleetAgent,
    warehouseAgent: defaultWarehouseAgent,
    classification: defaultClassification,
    tradingAgent: defaultTradingAgent,
    organisationAgent: defaultOrganisationAgent,
    rsiAgent: defaultRsiAgent,
    financialAgent: defaultFinancialAgent,
    ocrReferenceDb: defaultOcrReferenceDb,
    authentication: defaultAuth,
    reporting: defaultReporting,
    knowledgeBase: defaultKnowledgeBase,
    deployment: defaultDeployment,
    userPreferences: defaultUserPreferences,
    networkServices: defaultNetworkServices,
  });

  const [credsLoading, setCredsLoading] = useState(true);
  const [credsError, setCredsError] = useState<string | null>(null);
  const [discoveredAgents, setDiscoveredAgents] = useState<DiscoveredAgent[]>([]);
  const [agentsLoading, setAgentsLoading] = useState(true);
  const [agentsError, setAgentsError] = useState<string | null>(null);
  const [buildVersions, setBuildVersions] = useState<BuildVersionInfo[]>([]);
  const [buildVersionsLoading, setBuildVersionsLoading] = useState(true);
  const [buildVersionsError, setBuildVersionsError] = useState<string | null>(null);
  const [agentConfigs, setAgentConfigs] = useState<Map<string, AgentConfig>>(new Map());

  // Fetch Google OAuth credentials from backend API on mount
  useEffect(() => {

    const fetchGoogleCreds = async () => {
      try {
        const res = await fetch(`${API_BASE}/auth/config/google-credentials`);
        if (res.ok) {
          const data = await res.json();
          setSettings((prev) => ({
            ...prev,
            authentication: {
              ...prev.authentication,
              googleClientId: data.client_id || '',
              googleClientSecret: data.client_secret || '',
              googleRedirectUri: data.redirect_uri || prev.authentication.googleRedirectUri,
            },
          }));
        } else {
          setCredsError(`API returned ${res.status}`);
        }
      } catch (err) {
        setCredsError(err instanceof Error ? err.message : 'Failed to fetch credentials');
      } finally {
        setCredsLoading(false);
      }
    };

    fetchGoogleCreds();
  }, [API_BASE]);

  // Fetch discovered agents from backend API for autodiscovery view
  useEffect(() => {
    const fetchAgents = async () => {
      try {
        const res = await fetch(`${API_BASE}/agents/list`);
        if (res.ok) {
          const data = await res.json();
          setDiscoveredAgents(data.agents || []);
        } else {
          setAgentsError(`API returned ${res.status}`);
        }
      } catch (err) {
        setAgentsError(err instanceof Error ? err.message : 'Failed to fetch agents');
      } finally {
        setAgentsLoading(false);
      }
    };

    fetchAgents();
  }, [API_BASE]);

  // Fetch discovered builds from backend API
  useEffect(() => {
    const fetchBuilds = async () => {
      try {
        const res = await fetch(`${API_BASE}/agents/builds`);
        if (res.ok) {
          const data = await res.json();
          setBuildVersions(data.builds || []);
        } else {
          setBuildVersionsError(`API returned ${res.status}`);
        }
      } catch (err) {
        setBuildVersionsError(err instanceof Error ? err.message : 'Failed to fetch builds');
      } finally {
        setBuildVersionsLoading(false);
      }
    };

    fetchBuilds();
  }, [API_BASE]);

  const updateSetting = (tabId: string, key: string, value: any) => {
    setSettings((prev) => {
      const newSettings = { ...prev };
      (newSettings as any)[tabId] = { ...(newSettings as any)[tabId], [key]: value };
      return newSettings;
    });
    setDirty(true);
  };

  const updateNetworkServices = (services: NetworkService[]) => {
    setSettings((prev) => ({ ...prev, networkServices: services }));
    setDirty(true);
  };

  const updateThirdPartyToolAccounts = (accounts: ThirdPartyToolAccount[]) => {
    setSettings((prev) => ({
      ...prev,
      authentication: { ...prev.authentication, thirdPartyToolAccounts: accounts },
    }));
    setDirty(true);
  };

  const handleCancel = () => {
    setDirty(false);
  };

  const handleApply = async () => {
    setLoading(true);
    setSaveStatus('saving');

    try {
      localStorage.setItem('oam-settings', JSON.stringify(settings));
      setDirty(false);
      setSaveStatus('saved');
      setTimeout(() => setSaveStatus('idle'), 2000);
    } catch (err) {
      console.error('Failed to save settings:', err);
      setSaveStatus('error');
      setTimeout(() => setSaveStatus('idle'), 2000);
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = (tier: AuthTier, name: string, permissions?: UserPermission) => {
    console.log(`Login requested: ${tier} - ${name}`);
  };

  const handleLogout = () => {
    console.log('Logout requested');
  };

  return (
    <div style={{
      background: '#0a0a0f',
      color: TEXT_PRIMARY,
      height: 'calc(100vh - 48px - 56px)', // Account for Header (48px) and Footer (48px) + small gap
      overflow: 'hidden',
      display: 'flex',
      flexDirection: 'column',
      position: 'absolute',
      top: '48px',
      left: 0,
      right: 0,
      bottom: '56px', // Footer height (48px) + small gap
    }}>
      {/* Tab Bar - Top Level */}
      <div style={{
        background: PANEL_BG,
        borderBottom: `1px solid ${PANEL_BORDER}`,
        display: 'flex',
        gap: '0',
        overflowX: 'auto',
        padding: '0 0.5rem',
      }}>
        {visibleTabs.map((tab) => {
          const isActive = validTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                setSubTab(SUB_TABS[tab.id]?.[0].id || tab.id);
              }}
              style={{
                flex: 'none',
                background: isActive ? PANEL_BORDER_ACTIVE : 'transparent',
                color: isActive ? NAVY : TEXT_PRIMARY,
                border: 'none',
                borderBottom: `2px solid ${isActive ? ACCENT_ORANGE : 'transparent'}`,
                padding: '0.75rem 1rem',
                fontSize: '0.875rem',
                fontWeight: isActive ? '600' : '500',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '0.5rem',
                whiteSpace: 'nowrap',
                opacity: 1,
              }}
            >
              <span>{tab.icon}</span>
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Sub-Tab Bar (Second Level) */}
      <div style={{
        background: '#1a1a2a',
        borderBottom: `1px solid ${PANEL_BORDER}`,
        display: 'flex',
        gap: '0',
        overflowX: 'auto',
        padding: '0 0.5rem',
        flexShrink: 0,
      }}>
        {SUB_TABS[validTab]?.map((tab) => {
          const isActive = subTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setSubTab(tab.id)}
              style={{
                flex: 'none',
                background: isActive ? PANEL_BORDER_ACTIVE : 'transparent',
                color: isActive ? NAVY : TEXT_PRIMARY,
                border: 'none',
                borderBottom: `2px solid ${isActive ? ACCENT_ORANGE : 'transparent'}`,
                padding: '0.5rem 0.75rem',
                fontSize: '0.75rem',
                fontWeight: isActive ? '600' : '500',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '0.25rem',
                whiteSpace: 'nowrap',
                opacity: 1,
              }}
            >
              <span>{tab.icon}</span>
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Main Content Area */}
      <div style={{
        flex: 1,
        overflow: 'hidden',
        display: 'flex',
        flexDirection: 'row',
      }}>
        {/* Settings Panel - Scrollable */}
        <div style={{
          flex: 1,
          overflowY: 'auto',
          padding: '1.5rem',
        }}>
          {renderTabContent(subTab, settings, canEditTab, isAdmin, effectiveAuthTier ?? ('user' as AuthTier), setDirty, discoveredAgents, API_BASE, setDiscoveredAgents, setAgentsError, agentsLoading, agentsError, buildVersions, buildVersionsLoading, buildVersionsError, setAgentConfig, agentConfigs)}
        </div>

        {/* Sidebar - Action buttons */}
        <div style={{
          width: '220px',
          background: PANEL_BG,
          borderLeft: `1px solid ${PANEL_BORDER}`,
          display: 'flex',
          flexDirection: 'column',
          gap: '0.75rem',
          padding: '1rem',
        }}>
          <button
            onClick={handleCancel}
            style={buttonStyle(false, dirty || loading)}
          >
            <span>↩️</span>
            <span>Cancel</span>
          </button>
          <button
            onClick={handleApply}
            disabled={!isAuthenticated || !dirty || loading}
            style={buttonStyle(true, !isAuthenticated || !dirty || loading)}
          >
            <span>{loading ? '⏳' : '💾'}</span>
            <span>{loading ? 'Saving...' : 'Apply'}</span>
          </button>
          <div style={{ marginTop: 'auto', paddingTop: '1rem', borderTop: `1px solid ${PANEL_BORDER}` }}>
            <div style={{ color: TEXT_MUTED, fontSize: '0.75rem', marginBottom: '0.5rem' }}>
              Status
            </div>
            <div style={{ color: saveStatus === 'saved' ? GREEN : saveStatus === 'error' ? RED : TEXT_MUTED, fontSize: '0.75rem' }}>
              {saveStatus === 'saved' ? 'Settings saved' : saveStatus === 'error' ? 'Save error' : 'Idle'}
            </div>
            <div style={{ color: dirty ? TEXT_MUTED : TEXT_PRIMARY, fontSize: '0.75rem', marginTop: '0.25rem' }}>
              {dirty ? 'Unsaved changes' : 'All changes saved'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}