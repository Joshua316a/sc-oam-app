import React, { useState, useEffect } from 'react';
import { listAgents, listBuilds, listExtractionJobs, requestExtraction, getAgentConfig, updateAgentConfig, resumeAgent, deleteExtractionJob } from '../../api';
import { getThemeColors } from '../../theme';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';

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
}

interface RefDbCreateControlProps {
  isDarkTheme?: boolean;
}

export function RefDbCreateControl({ isDarkTheme = true }: RefDbCreateControlProps) {
  const themeColors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const accentOrange = themeColors.accent;
  const textPrimary = themeColors.textPrimary;
  const textMuted = themeColors.textMuted;
  const successColor = themeColors.success;
  const errorColor = themeColors.error;
  const pendingColor = themeColors.pending;
  const panelBg = themeColors.bg;
  const panelBorder = themeColors.panelBorder;

  const [agents, setAgents] = useState<any[]>([]);
  const [builds, setBuilds] = useState<any[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const extractingJobsByAgent = jobs.reduce((acc: any[], job: any) => {
    const agentGroup = acc.find((a: any) => a.agent_id === job.agent_id);
    if (agentGroup) {
      agentGroup.jobs.push(job);
    } else {
      acc.push({ agent_id: job.agent_id, agent_name: job.agent_id, jobs: [job] });
    }
    return acc;
  }, [] as any[]);

  const [selectedAgent, setSelectedAgent] = useState<string>('');
  const [selectedEnvironment, setSelectedEnvironment] = useState<string>('');
  const [selectedBuild, setSelectedBuild] = useState<number | null>(null);
  const [selectedBuildRelease, setSelectedBuildRelease] = useState<string>('');
  const [pauseEnabled, setPauseEnabled] = useState(false);
  const [agentConfig, setAgentConfig] = useState<any>(null);
  const [configLoading, setConfigLoading] = useState(false);
  const [isRequesting, setIsRequesting] = useState(false);
  const [requestMessage, setRequestMessage] = useState<string>('');
  const [requestError, setRequestError] = useState<string>('');
  const [cancellingJobs, setCancellingJobs] = useState<Set<string>>(new Set());
  const [pausingJobs, setPausingJobs] = useState<Set<string>>(new Set());
  const [phaseConfig, setPhaseConfig] = useState<{
    phase_0_dcb?: boolean;
    phase_1_metadata?: boolean;
    phase_2_content?: boolean;
  }>({ phase_0_dcb: true, phase_1_metadata: true, phase_2_content: true });
  const [resumeFromCompleted, setResumeFromCompleted] = useState(false);
  const [contentFilter, setContentFilter] = useState<any>({});
  const [databaseExists, setDatabaseExists] = useState(false);
  const [validateCorrect, setValidateCorrect] = useState<any>({});
  const [gameAgents, setGameAgents] = useState<any[]>([]);
  const [phaseProgress, setPhaseProgress] = useState<Record<string, { records: number; status: string }>>({});
  const [extractionStartTime, setExtractionStartTime] = useState<number | null>(null);
  const [savedDurationSeconds, setSavedDurationSeconds] = useState(0);
  const [durationTick, setDurationTick] = useState(0);
  const [hoveredPhase, setHoveredPhase] = useState<string | null>(null);
  const [expandedJob, setExpandedJob] = useState<string | null>(null);
  const [isExpanding, setIsExpanding] = useState(false);


  const contentConfig = {
    phase_0_dcb: true,
    phase_1_metadata: true,
    phase_2_content: true,
  };

  // ── Data Loading ────────────────────────────────────────────────────
  useEffect(() => {
    // Initialize contentFilter with ALL sub-phases enabled by default
    setContentFilter({
      sub_phases: subPhaseTemplates.map((tmpl) => ({
        name: tmpl.label,
        enabled: true,
        path_patterns: tmpl.path_patterns,
        record_types: tmpl.record_types,
      })),
    });

    // Load agents, builds, and jobs on mount + poll every 5s
    const loadAllData = async () => {
      try {
        const [agentRes, buildRes, jobRes] = await Promise.all([
          listAgents().catch(() => ({ agents: [] })),
          listBuilds().catch(() => ({ builds: [] })),
          listExtractionJobs().catch(() => ({ jobs: [] })),
        ]);
        setAgents(agentRes.agents || []);
        const gameAgentsList = (agentRes.agents || []).filter(
          (a: any) => a.agent_type === 'gameagnt'
        );
        setGameAgents(gameAgentsList);
        setBuilds(buildRes.builds || []);
        setJobs(jobRes.jobs || []);

        // Track phase-level progress from running/completed jobs
        const newPhaseProgress: Record<string, { records: number; status: string }> = {};
        let runningStartTime: number | null = null;
        let accumulatedSeconds = 0;
        (jobRes.jobs || []).forEach((job: any) => {
          const rc = job.record_counts || {};
          if (rc.phase && typeof rc.records_count === 'number') {
            newPhaseProgress[rc.phase] = {
              records: rc.records_count,
              status: rc.status,
            };
          }
          // Mark completed phases
          (job.completed_phases || []).forEach((ph: string) => {
            if (!newPhaseProgress[ph]) {
              newPhaseProgress[ph] = { records: 0, status: 'completed' };
            }
          });

          // Duration tracking
          if (job.status === 'running') {
            if (job.started_at && (!runningStartTime || job.started_at < runningStartTime)) {
              runningStartTime = job.started_at;
            }
          } else if (job.status === 'completed' || job.status === 'failed' || job.status === 'cancelled') {
            // Accumulate duration from finished jobs (use diagnostic_report if available, else compute)
            let jobSeconds = 0;
            if (job.diagnostic_report && typeof job.diagnostic_report === 'object') {
              const dr = job.diagnostic_report as any;
              if (dr.duration_seconds != null) jobSeconds = dr.duration_seconds;
              else if (dr.checks?.job_record?.age_seconds != null) jobSeconds = dr.checks.job_record.age_seconds;
            }
            if (!jobSeconds && job.started_at && job.completed_at) {
              jobSeconds = job.completed_at - job.started_at;
            }
            accumulatedSeconds += Math.max(0, jobSeconds);
          }
        });
        setPhaseProgress(newPhaseProgress);
        setExtractionStartTime(runningStartTime);
        setSavedDurationSeconds(accumulatedSeconds);
      } catch (err) {
        console.error('Failed to load data:', err);
      }
    };

    loadAllData();
    const interval = setInterval(loadAllData, 5000);
    return () => clearInterval(interval);
  }, []);

  // ── Duration timer ── update the elapsed duration display every second
  useEffect(() => {
    if (!extractionStartTime) return;
    const timer = setInterval(() => {
      setDurationTick((t) => t + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [extractionStartTime]);

  const subPhaseTemplates = [
    {
      id: 'inventory_items',
      label: 'Inventory Items',
      description: 'Item definitions, components, ammo, consumables',
      path_patterns: ['*/Items/*', '*/Inventory/*'],
      record_types: ['ItemTypeDefinition', 'AmmoDefinition', 'ComponentDefinition'],
    },
    {
      id: 'vehicles_parameters',
      label: 'Vehicles - Parameters',
      description: 'Vehicle specs, stats, handling data (no model files)',
      path_patterns: ['*/Vehicles/*', '*/Spaceships/*/data.xml'],
      record_types: ['VehicleDefinition', 'ShipDefinition'],
    },
    {
      id: 'vehicles_models',
      label: 'Vehicles - Models',
      description: 'Vehicle geometry, textures, materials (.cgf, .dds, .skinm)',
      path_patterns: ['*/Vehicles/*/*.cgf', '*/Vehicles/*/*.dds', '*/Vehicles/*/*.skinm', '*/Spaceships/*/*.cgf', '*/Spaceships/*/*.dds'],
    },
    {
      id: 'audio',
      label: 'Audio',
      description: 'Sound effects, music, voice (.wem, .wav)',
      path_patterns: ['*/Sounds/*', '*/Audio/*', '*.wem', '*.wav'],
    },
    {
      id: 'characters',
      label: 'Characters',
      description: 'Character definitions, clothing, armor',
      path_patterns: ['*/Characters/*', '*/Items/Armor/*', '*/Items/Clothing/*'],
    },
    {
      id: 'weapons',
      label: 'Weapons',
      description: 'Weapon definitions, attachments, ammo',
      path_patterns: ['*/Items/Weapons/*', '*/Weapons/*'],
    },
  ];

  const environmentsForAgent = (agentId: string): string[] => {
    const agent = agents.find((a) => a.agent_id === agentId);
    if (!agent) return [];
    return (
      agent.capabilities
        .filter((c: string) => c.startsWith('game-env:'))
        .map((c: string) => c.replace('game-env:', ''))
    ) || [];
  };

  const buildsForEnvironment = (environment: string) => {
    return builds.filter((b) => b.environment === environment);
  };

  const handleAgentChange = (agentId: string) => {
    setSelectedAgent(agentId);
    setSelectedEnvironment('');
    setSelectedBuild(null);
    setSelectedBuildRelease('');
    setPauseEnabled(false);
    if (agentId) {
      setConfigLoading(true);
      getAgentConfig(agentId).then((cfg) => {
        setAgentConfig(cfg);
        setConfigLoading(false);
      }).catch((err) => {
        console.error('Failed to fetch agent config:', err);
        setAgentConfig(null);
      });
    } else {
      setAgentConfig(null);
    }
  };

  const jobStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return successColor;
      case 'failed': return errorColor;
      case 'running': return pendingColor;
      case 'pending': return pendingColor;
      default: return textMuted;
    }
  };

  const formatJobTime = (ts: number | undefined): string => {
    if (!ts) return '—';
    return new Date(ts * 1000).toLocaleTimeString();
  };

  const formatDuration = (seconds: number): string => {
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    return [h, m, s]
      .map((v) => v.toString().padStart(2, '0'))
      .join(':');
  };

  const recentCompletedJobs = jobs.filter(
    (job) =>
      (job.status === 'completed' || job.status === 'failed') &&
      job.completed_at &&
      Date.now() / 1000 - job.completed_at <= 900, // 15 minutes
  );

  const handleExtractNow = async (env: string, buildNumber: number | null) => {
    if (!selectedAgent || !env) return;
    setIsRequesting(true);
    setRequestMessage('');
    setRequestError('');

    const effectivePhaseConfig = { ...phaseConfig };
    if (effectivePhaseConfig.phase_1_metadata) effectivePhaseConfig.phase_0_dcb = true;
    if (effectivePhaseConfig.phase_2_content) {
      effectivePhaseConfig.phase_0_dcb = true;
      effectivePhaseConfig.phase_1_metadata = true;
    }

    const payload = {
      environment: env,
      build_number: buildNumber || undefined,
      force: false,
      phase_config: effectivePhaseConfig,
      resume_from_completed: resumeFromCompleted,
      content_filter: effectivePhaseConfig.phase_2_content ? contentFilter : undefined,
    };

    try {
      const result = await requestExtraction(selectedAgent, payload);
      setRequestMessage(result.message || 'Extraction requested');
      setSelectedBuild(null);
      setDatabaseExists(result.database_exists || false);
      setValidateCorrect(result.validate_correct || {});
      // Start duration counter from 00:00:00 immediately
      setExtractionStartTime(Date.now() / 1000);
      setSavedDurationSeconds(0);
      setDurationTick(0);
      try {
        const jobRes = await listExtractionJobs();
        setJobs(jobRes.jobs || []);
      } catch (err) {
        console.error('Failed to refresh jobs:', err);
      }
    } catch (err: any) {
      setRequestError(err.message || 'Failed to request extraction');
    } finally {
      setIsRequesting(false);
    }
  };

  const handleTogglePause = async () => {
    if (!selectedAgent || !agentConfig) return;
    try {
      const newVal = !agentConfig.pause_at_transition;
      await updateAgentConfig(selectedAgent, { pause_at_transition: newVal });
      setAgentConfig((prev: any) => ({ ...prev, pause_at_transition: newVal }));
      setRequestMessage(
        `Pause at phase transition ${newVal ? 'enabled' : 'disabled'}`
      );
    } catch (err: any) {
      setRequestError(err.message || 'Failed to update pause setting');
    }
  };

  const handleCancelJob = async (jobId: string, agentId: string) => {
    setCancellingJobs((prev) => new Set([...prev, jobId]));
    try {
      await deleteExtractionJob(jobId);
      setRequestMessage(`Job ${jobId.replace('extract-', '')} cancelled`);
      try {
        const jobRes = await listExtractionJobs();
        setJobs(jobRes.jobs || []);
      } catch (err) {
        console.error('Failed to refresh jobs after cancel:', err);
      }
    } catch (err: any) {
      setRequestError(err.message || 'Failed to cancel job');
    } finally {
      setCancellingJobs((prev) => {
        const next = new Set(prev);
        next.delete(jobId);
        return next;
      });
    }
  };

  const handlePauseJob = async (agentId: string) => {
    if (!agentConfig) return;
    setPausingJobs((prev) => new Set([...prev, agentId]));
    try {
      await updateAgentConfig(agentId, { pause_requested: true });
      setRequestMessage('Pause requested — agent will pause at next phase transition');
      try {
        const jobRes = await listExtractionJobs();
        setJobs(jobRes.jobs || []);
      } catch (err) {
        console.error('Failed to refresh jobs after pause:', err);
      }
    } catch (err: any) {
      setRequestError(err.message || 'Failed to pause');
    } finally {
      setPausingJobs((prev) => {
        const next = new Set(prev);
        next.delete(agentId);
        return next;
      });
    }
  };

  const handleResumeJob = async (agentId: string) => {
    setPausingJobs((prev) => new Set([...prev, agentId]));
    try {
      await resumeAgent(agentId);
      setRequestMessage('Extraction resumed');
      try {
        const jobRes = await listExtractionJobs();
        setJobs(jobRes.jobs || []);
      } catch (err) {
        console.error('Failed to refresh jobs after resume:', err);
      }
    } catch (err: any) {
      setRequestError(err.message || 'Failed to resume');
    } finally {
      setPausingJobs((prev) => {
        const next = new Set(prev);
        next.delete(agentId);
        return next;
      });
    }
  };

  return (
    <CollapsibleGroupBox title="Create Database" icon="🗄️" width="95%">
      {/* Top row: Game Agent, Environment, Build selectors */}
      <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'flex-end', marginBottom: '0.75rem' }}>
        <div style={{ flex: 1, minWidth: '180px' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Game Agent
          </div>
          <select
            value={selectedAgent}
            onChange={(e) => handleAgentChange(e.target.value)}
            style={{
              width: '100%',
              padding: '0.4rem',
              background: panelBg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.375rem',
              color: textPrimary,
              fontSize: '0.8rem',
            }}
          >
            <option value="">Select Agent</option>
            {gameAgents.map((agent) => (
              <option key={agent.agent_id} value={agent.agent_id}>
                {agent.short_name ?? agent.agent_id} • {agent.host} ({agent.deploy_env} v${agent.version}){agent.machine_id ? ` | machine: ${agent.machine_id.substring(0, 8)}...` : ''}
              </option>
            ))}
          </select>
        </div>
        <div style={{ flex: 1, minWidth: '120px' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Environment
          </div>
          <select
            value={selectedEnvironment}
            onChange={(e) => {
              const env = e.target.value;
              setSelectedEnvironment(env);
              setPauseEnabled(false);
              const envBuilds = buildsForEnvironment(env);
              if (envBuilds.length > 0) {
                const build = envBuilds[0];
                setSelectedBuild(build.build_number);
                setSelectedBuildRelease(`${build.release_version ?? ''}${build.release_date ? ` (${build.release_date})` : ''}`);
              } else {
                setSelectedBuild(null);
                setSelectedBuildRelease('');
              }
            }}
            style={{
              width: '100%',
              padding: '0.4rem',
              background: panelBg,
              border: '1px solid #2a2a3a',
              borderRadius: '0.375rem',
              color: textPrimary,
              fontSize: '0.8rem',
            }}
          >
            <option value="">Select Environment</option>
            {selectedAgent &&
              environmentsForAgent(selectedAgent).map((env) => (
                <option key={env} value={env}>
                  {env}
                </option>
              ))}
          </select>
        </div>
        <div style={{ minWidth: '120px' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Build
          </div>
          <div style={{ background: panelBg, border: '1px solid #2a2a3a', borderRadius: '0.375rem', padding: '0.4rem', color: textPrimary, fontSize: '0.8rem', fontFamily: 'monospace' }}>
            {selectedBuild ? `${selectedBuild} ${selectedBuildRelease ? `(${selectedBuildRelease})` : ''}` : '—'}
          </div>
        </div>
      </div>

      {/* Phase Configuration */}
      <div style={{ marginTop: '0.5rem' }}>
        <div style={{ padding: '0.4rem', background: panelBg, border: '1px solid #2a2a3a', borderRadius: '0.375rem', display: 'flex', flexDirection: 'column', gap: '0.2rem' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Phases to Extract
          </div>
          {/* Phase 0 */}
          <div
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', position: 'relative' }}
            onMouseEnter={() => setHoveredPhase('phase_0_dcb')}
            onMouseLeave={() => setHoveredPhase(null)}
          >
            <input
              type="checkbox"
              checked={phaseConfig.phase_0_dcb ?? true}
              onChange={(e) => {
                const val = e.target.checked;
                setPhaseConfig({ ...phaseConfig, phase_0_dcb: val });
                if (!val) {
                  setPhaseConfig({ ...phaseConfig, phase_1_metadata: false, phase_2_content: false });
                }
              }}
              style={{ width: '14px', height: '14px', accentColor: accentOrange }}
            />
            <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>P0</span>
            <span style={{ fontSize: '0.6rem', color: textMuted }}>(DCB)</span>
            <span style={{ fontSize: '0.6rem', color: textMuted, marginLeft: '0.5rem' }}>required for P1 & P2</span>
            {databaseExists && (
              <span style={{ fontSize: '0.6rem', color: validateCorrect.phase_0_dcb ? '#4caf50' : '#ff9800' }}>{validateCorrect.phase_0_dcb ? ' ✓ validated' : ' ⚠ needs validate'}</span>
            )}
            {/* Hover popup */}
            <div style={{
              position: 'absolute',
              top: '100%',
              left: 0,
              marginTop: '0.25rem',
              padding: '0.5rem',
              background: '#1a1a2a',
              border: '1px solid #3a3a4a',
              borderRadius: '0.375rem',
              zIndex: 10,
              fontSize: '0.65rem',
              pointerEvents: 'none',
              opacity: hoveredPhase === 'phase_0_dcb' ? 1 : 0,
              transition: 'opacity 0.2s',
              whiteSpace: 'nowrap',
            }}>
              {phaseProgress['phase_0_dcb'] ? (
                <>
                  <div style={{ marginBottom: '0.125rem' }}>P0 — DCB Parsing</div>
                  <div>Records: {phaseProgress['phase_0_dcb'].records.toLocaleString()}</div>
                  <div>Status: {phaseProgress['phase_0_dcb'].status}</div>
                </>
              ) : (
                <div>P0 — not yet started</div>
              )}
            </div>
          </div>
          {/* Phase 1 */}
          <div
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', position: 'relative' }}
            onMouseEnter={() => setHoveredPhase('phase_1_metadata')}
            onMouseLeave={() => setHoveredPhase(null)}
          >
            <input
              type="checkbox"
              checked={(phaseConfig.phase_1_metadata ?? true) && phaseConfig.phase_0_dcb !== false}
              disabled={!phaseConfig.phase_0_dcb}
              onChange={(e) => {
                const val = e.target.checked;
                setPhaseConfig({ ...phaseConfig, phase_1_metadata: val });
                if (!val) {
                  setPhaseConfig({ ...phaseConfig, phase_2_content: false });
                }
              }}
              style={{ width: '14px', height: '14px', accentColor: accentOrange }}
            />
            <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>P1</span>
            <span style={{ fontSize: '0.6rem', color: textMuted }}>(Metadata)</span>
            <span style={{ fontSize: '0.6rem', color: textMuted, marginLeft: '0.5rem' }}>required for P2</span>
            {databaseExists && (
              <span style={{ fontSize: '0.6rem', color: validateCorrect.phase_1_metadata ? '#4caf50' : '#ff9800' }}>{validateCorrect.phase_1_metadata ? ' ✓ validated' : ' ⚠ needs validate'}</span>
            )}
            {/* Hover popup */}
            <div style={{
              position: 'absolute',
              top: '100%',
              left: 0,
              marginTop: '0.25rem',
              padding: '0.5rem',
              background: '#1a1a2a',
              border: '1px solid #3a3a4a',
              borderRadius: '0.375rem',
              zIndex: 10,
              fontSize: '0.65rem',
              pointerEvents: 'none',
              opacity: hoveredPhase === 'phase_1_metadata' ? 1 : 0,
              transition: 'opacity 0.2s',
              whiteSpace: 'nowrap',
            }}>
              {phaseProgress['phase_1_metadata'] ? (
                <>
                  <div style={{ marginBottom: '0.125rem' }}>P1 — File Metadata</div>
                  <div>Records: {phaseProgress['phase_1_metadata'].records.toLocaleString()}</div>
                  <div>Status: {phaseProgress['phase_1_metadata'].status}</div>
                </>
              ) : (
                <div>P1 — not yet started</div>
              )}
            </div>
          </div>
          {/* Phase 2 */}
          <div
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', position: 'relative' }}
            onMouseEnter={() => setHoveredPhase('phase_2_content')}
            onMouseLeave={() => setHoveredPhase(null)}
          >
            <input
              type="checkbox"
              checked={(phaseConfig.phase_2_content ?? false) && phaseConfig.phase_1_metadata !== false && phaseConfig.phase_0_dcb !== false}
              disabled={!phaseConfig.phase_0_dcb || !phaseConfig.phase_1_metadata}
              onChange={(e) => setPhaseConfig({ ...phaseConfig, phase_2_content: e.target.checked })}
              style={{ width: '14px', height: '14px', accentColor: accentOrange }}
            />
            <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>P2</span>
            <span style={{ fontSize: '0.6rem', color: textMuted }}>(Content)</span>
            <span style={{ fontSize: '0.6rem', color: textMuted, marginLeft: '0.5rem' }}>XML/socpak, slower</span>
            {databaseExists && (
              <span style={{ fontSize: '0.6rem', color: validateCorrect.phase_2_content ? '#4caf50' : '#ff9800' }}>{validateCorrect.phase_2_content ? ' ✓ validated' : ' ⚠ needs validate'}</span>
            )}
            {/* Hover popup */}
            <div style={{
              position: 'absolute',
              top: '100%',
              left: 0,
              marginTop: '0.25rem',
              padding: '0.5rem',
              background: '#1a1a2a',
              border: '1px solid #3a3a4a',
              borderRadius: '0.375rem',
              zIndex: 10,
              fontSize: '0.65rem',
              pointerEvents: 'none',
              opacity: hoveredPhase === 'phase_2_content' ? 1 : 0,
              transition: 'opacity 0.2s',
              whiteSpace: 'nowrap',
            }}>
              {phaseProgress['phase_2_content'] ? (
                <>
                  <div style={{ marginBottom: '0.125rem' }}>P2 — Content Parsing</div>
                  <div>Records: {phaseProgress['phase_2_content'].records.toLocaleString()}</div>
                  <div>Status: {phaseProgress['phase_2_content'].status}</div>
                </>
              ) : (
                <div>P2 — not yet started</div>
              )}
            </div>
          </div>
        </div>
        {/* Sub-Phase Selection (only when Phase 2 is enabled) */}
        {phaseConfig.phase_2_content && (
          <div style={{ flex: 1, minWidth: '240px' }}>
            <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
              Phase 2 Sub-Phases
            </div>
            <div style={{ padding: '0.4rem', background: panelBg, border: '1px solid #2a2a3a', borderRadius: '0.375rem', display: 'flex', flexDirection: 'column', gap: '0.2rem', maxHeight: '200px', overflowY: 'auto' }}>
              {subPhaseTemplates.map((tmpl) => {
                const isEnabled = contentFilter.sub_phases?.some((sp: any) => sp.name === tmpl.label && sp.enabled) ?? false;
                return (
                  <div key={tmpl.id} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={isEnabled}
                      onChange={() => {
                        const existing = contentFilter.sub_phases?.find((sp: any) => sp.name === tmpl.label);
                        if (existing) {
                          existing.enabled = !isEnabled;
                          setContentFilter({ ...contentFilter, sub_phases: [...contentFilter.sub_phases!] });
                        } else {
                          setContentFilter({
                            ...contentFilter,
                            sub_phases: [
                              ...(contentFilter.sub_phases || []),
                              {
                                name: tmpl.label,
                                enabled: true,
                                path_patterns: tmpl.path_patterns,
                                record_types: tmpl.record_types,
                              },
                            ],
                          });
                        }
                      }}
                      style={{ width: '14px', height: '14px', accentColor: accentOrange }}
                    />
                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>{tmpl.label}</span>
                      <span style={{ fontSize: '0.6rem', color: textMuted }}>{tmpl.description}</span>
                    </div>
                  </div>
                );
              })}
              <div style={{ fontSize: '0.6rem', color: textMuted, marginTop: '0.2rem' }}>
                Select sub-phases to cherry-pick content. Models (.cgf) and Audio (.wem/.wav) are kept separate from parameters/data.
              </div>
            </div>
          </div>
        )}
      </div>

        {/* Extraction Duration */}
        <div style={{ marginTop: '0.5rem', padding: '0.5rem', background: panelBg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', fontSize: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontWeight: '600', color: textPrimary }}>Duration:</span>
            <span style={{ fontFamily: 'monospace', color: accentOrange, fontWeight: '600' }} id="extraction-duration">
              {extractionStartTime
                ? formatDuration(savedDurationSeconds + (Date.now() / 1000 - extractionStartTime))
                : '00:00:00'}
              {/* durationTick forces re-render every second */}
              {durationTick > -1}
            </span>
            <span style={{ fontSize: '0.65rem', color: textMuted }}>
              {extractionStartTime ? '(elapsed)' : '(idle)'}
            </span>
          </div>
        </div>

      {/* Action Row: Pause + Extract */}
      <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-end', marginTop: '0.5rem' }}>
        <div style={{ minWidth: '110px', display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted }}>Pause</div>
          <input
            type="checkbox"
            checked={pauseEnabled}
            onChange={() => setPauseEnabled(!pauseEnabled)}
            style={{ width: '14px', height: '14px', accentColor: accentOrange }}
          />
        </div>
        {selectedAgent && agentConfig !== null && pauseEnabled && (
          <div style={{ minWidth: '110px', display: 'flex', flexDirection: 'column', gap: '0.2rem' }}>
            <button
              onClick={handleTogglePause}
              disabled={configLoading}
              style={{
                background: agentConfig.pause_at_transition ? accentOrange : panelBorder,
                color: agentConfig.pause_at_transition ? panelBg : textPrimary,
                border: `1px solid ${agentConfig.pause_at_transition ? accentOrange : panelBorder}`,
                borderRadius: '0.375rem',
                padding: '0.4rem 0.6rem',
                fontSize: '0.75rem',
                fontWeight: '600',
                cursor: configLoading ? 'not-allowed' : 'pointer',
                width: '100%',
              }}
            >
              {configLoading ? '...' : (agentConfig.pause_at_transition ? 'Disable Pause' : 'Enable Pause')}
            </button>
          </div>
        )}
        <div style={{ minWidth: '110px' }}>
          <button
            onClick={() => handleExtractNow(selectedEnvironment, selectedBuild)}
            disabled={!selectedAgent || !selectedEnvironment || !selectedBuild || isRequesting}
            style={{
              background: accentOrange,
              color: panelBg,
              border: 'none',
              borderRadius: '0.375rem',
              padding: '0.4rem 0.6rem',
              fontSize: '0.75rem',
              fontWeight: '600',
              cursor: (!selectedAgent || !selectedEnvironment || !selectedBuild || isRequesting) ? 'not-allowed' : 'pointer',
              width: '100%',
            }}
          >
            {isRequesting ? 'Extracting...' : 'Extract'}
          </button>
        </div>
      </div>

      {agentConfig && (
        <div style={{ marginTop: '0.5rem', padding: '0.5rem', background: panelBg, border: '1px solid #2a2a3a', borderRadius: '0.5rem', fontSize: '0.7rem', color: textMuted }}>
          <div>Agent Config: pause_at_transition={String(agentConfig.pause_at_transition)}, pause_requested={String(agentConfig.pause_requested)}</div>
          <div>Game Root: {agentConfig.game_root_path || 'not set'}</div>
        </div>
      )}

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

      {/* Extracting Jobs - grouped by Game Agent (source) */}
      <div style={{ marginTop: '1rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, fontWeight: '600' }}>
            Extractions In Progress (grouped by Game Agent)
          </div>
        </div>
        {extractingJobsByAgent.length === 0 && (
          <div style={{ color: textMuted, fontStyle: 'italic', padding: '1rem' }}>
            No extractions in progress.
          </div>
        )}
        {extractingJobsByAgent.length > 0 && (
          <div>
            {extractingJobsByAgent.map((agentGroup) => (
              <div
                key={agentGroup.agent_id}
                style={{
                  background: panelBg,
                  border: '1px solid #2a2a3a',
                  borderRadius: '0.5rem',
                  marginBottom: '0.5rem',
                  overflow: 'hidden',
                  fontSize: '0.7rem',
                }}
              >
                <div
                  style={{
                    padding: '0.5rem 0.75rem',
                    background: panelBorder,
                    color: textPrimary,
                    cursor: 'pointer',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.7rem', fontWeight: '600' }}>{agentGroup.agent_name}</span>
                    <span
                      style={{
                        fontSize: '0.6rem',
                        padding: '0.1rem 0.4rem',
                        borderRadius: '0.2rem',
                        background: pendingColor + '22',
                        color: pendingColor,
                        fontWeight: '600',
                      }}
                    >
                      {agentGroup.jobs.length} job(s)
                    </span>
                  </div>
                </div>
                <div style={{ padding: '0.5rem 0.75rem', background: panelBg }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.7rem' }}>
                    <thead>
                      <tr style={{ textAlign: 'left', borderBottom: '1px solid #1a1a2a' }}>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Job ID</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Environment</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Release</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Build</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Status</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500', width: '90px' }}>Progress</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500', width: '95px' }}>Start Time</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500', width: '95px' }}>Duration</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500', width: '120px' }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {agentGroup.jobs.map((job: any) => {
                        const isExpanded = expandedJob === job.job_id;
                        const releaseStr = job.build_release ?? '—';
                        const jobStartTime = job.started_at ? formatJobTime(job.started_at) : '—';
                        const jobDuration = job.started_at
                          ? formatDuration((job.completed_at || Date.now() / 1000) - job.started_at)
                          : '00:00:00';
                        return (
                          <>
                            <tr
                              key={job.job_id}
                              style={{ borderBottom: '1px solid #1a1a2a', background: job.status === 'running' ? panelBg + '22' : 'transparent' }}
                            >
                              <td style={{ padding: '0.4rem', color: textPrimary, fontFamily: 'monospace', fontSize: '0.65rem' }}>
                                {job.job_id.replace('extract-', '')}
                              </td>
                              <td style={{ padding: '0.4rem', color: textPrimary }}>{job.environment}</td>
                              <td style={{ padding: '0.4rem', color: textMuted, fontSize: '0.65rem' }}>{releaseStr}</td>
                              <td style={{ padding: '0.4rem', color: textMuted, fontSize: '0.65rem' }}>{job.build_number ?? 'auto'}</td>
                              <td style={{ padding: '0.4rem' }}>
                                <span
                                  style={{
                                    display: 'inline-block',
                                    padding: '0.1rem 0.4rem',
                                    borderRadius: '0.2rem',
                                    fontSize: '0.6rem',
                                    background: jobStatusColor(job.status) + '22',
                                    color: jobStatusColor(job.status),
                                    border: '1px solid ' + jobStatusColor(job.status) + '55',
                                  }}
                                >
                                  {job.status}
                                </span>
                              </td>
                              <td style={{ padding: '0.2rem', fontSize: '0.65rem' }}>
                                <div style={{ width: '60px', height: '8px', background: '#2a2a3a', borderRadius: '4px', overflow: 'hidden', position: 'relative' }}>
                                  <div style={{ width: job.progress ? job.progress + '%' : '0%', height: '100%', background: accentOrange, transition: 'width 0.3s' }} />
                                  <div style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.6rem', fontWeight: '600', color: textPrimary }}>
                                    {job.progress !== undefined ? job.progress.toFixed(0) + '%' : '—'}
                                  </div>
                                </div>
                              </td>
                              {/* Phases column */}
                              <td style={{ padding: '0.2rem', fontSize: '0.6rem', display: 'flex', flexDirection: 'column', gap: '0.15rem' }}>
                                {(['phase_0_dcb', 'phase_1_metadata', 'phase_2_content'] as const).map((phaseKey, idx) => {
                                  const phaseLabels: Record<string, string> = {
                                    phase_0_dcb: 'P0 — DCB',
                                    phase_1_metadata: 'P1 — Metadata',
                                    phase_2_content: 'P2 — Content',
                                  };
                                  const phaseEnabled = !!(job.phase_config?.[phaseKey]);
                                  const phaseCompleted = (job.completed_phases || []).includes(phaseKey);
                                  const phaseRecords = job.record_counts?.phase === phaseKey ? job.record_counts.records_count : null;
                                  const phaseStatus = phaseCompleted ? 'completed' : phaseEnabled ? 'pending' : 'disabled';
                                  const isHovered = hoveredPhase === `${job.job_id}-${phaseKey}`;
                                  return (
                                    <div
                                      key={phaseKey}
                                      style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: '0.2rem' }}
                                      onMouseEnter={() => setHoveredPhase(`${job.job_id}-${phaseKey}`)}
                                      onMouseLeave={() => setHoveredPhase(null)}
                                    >
                                      <input
                                        type="checkbox"
                                        checked={phaseEnabled || phaseCompleted}
                                        disabled
                                        style={{
                                          width: '12px',
                                          height: '12px',
                                          accentColor: phaseCompleted ? '#4caf50' : accentOrange,
                                        }}
                                      />
                                      <span
                                        style={{
                                          fontSize: '0.55rem',
                                          fontWeight: '600',
                                          color: phaseCompleted ? '#4caf50' : phaseEnabled ? textPrimary : textMuted,
                                        }}
                                      >
                                        {phaseLabels[phaseKey]}
                                      </span>
                                      {/* Hover popup */}
                                      {isHovered && (
                                        <div style={{
                                          position: 'absolute',
                                          top: '110%',
              left: 0,
              marginTop: '0.25rem',
              padding: '0.5rem',
              background: '#1a1a2a',
              border: '1px solid #3a3a4a',
              borderRadius: '0.375rem',
              zIndex: 30,
              fontSize: '0.65rem',
              pointerEvents: 'none',
              whiteSpace: 'nowrap',
              minWidth: '140px',
            }}>
              <div style={{ marginBottom: '0.125rem', fontWeight: '600', color: textPrimary }}>{phaseLabels[phaseKey]}</div>
              <div style={{ color: textMuted }}>Records: {phaseRecords ? phaseRecords.toLocaleString() : '—'}</div>
              <div style={{ color: phaseCompleted ? '#4caf50' : phaseEnabled ? textPrimary : textMuted }}>{phaseStatus}</div>
                                        </div>
                                      )}
                                    </div>
                                  );
                                })}
                              </td>
                              <td style={{ padding: '0.4rem', color: textMuted, fontSize: '0.65rem' }}>
                                {formatJobTime(job.requested_at)}
                              </td>
                              <td style={{ padding: '0.4rem', color: textPrimary, fontSize: '0.65rem' }}>
                                {(job.record_counts && Object.values(job.record_counts).length > 0
                                  ? Object.values(job.record_counts as Record<string, number>).reduce((a: number, b: number) => a + b, 0).toLocaleString()
                                  : '—')}
                              </td>
                              <td style={{ padding: '0.4rem', display: 'flex', gap: '0.2rem', justifyContent: 'center' }}>
                                <button
                                  onClick={() => setExpandedJob(isExpanded ? null : job.job_id)}
                                  disabled={isExpanding}
                                  style={{
                                    padding: '0.1rem 0.3rem',
                                    fontSize: '0.6rem',
                                    background: '#2a2a3a',
                                    color: textPrimary,
                                    border: '1px solid #3a3a4a',
                                    borderRadius: '0.2rem',
                                    cursor: 'pointer',
                                  }}
                                  title={isExpanded ? 'Collapse details' : 'Expand details'}
                                >
                                  {isExpanded ? '▼' : '▶'}
                                </button>
                                {(job.status === 'pending' || job.status === 'running') && (
                                  <button
                                    onClick={() => handleCancelJob(job.job_id, job.agent_id)}
                                    disabled={cancellingJobs.has(job.job_id)}
                                    style={{
                                      padding: '0.15rem 0.4rem',
                                      fontSize: '0.6rem',
                                      background: cancellingJobs.has(job.job_id) ? '#555' : '#d32f2f',
                                      color: '#fff',
                                      border: 'none',
                                      borderRadius: '0.25rem',
                                      cursor: cancellingJobs.has(job.job_id) ? 'not-allowed' : 'pointer',
                                    }}
                                    title="Cancel job"
                                  >
                                    {cancellingJobs.has(job.job_id) ? 'Cancelling…' : 'Cancel'}
                                  </button>
                                )}
                                {job.status === 'running' && (
                                  <button
                                    onClick={() => handlePauseJob(job.agent_id)}
                                    disabled={pausingJobs.has(job.agent_id)}
                                    style={{
                                      padding: '0.15rem 0.4rem',
                                      fontSize: '0.6rem',
                                      background: pausingJobs.has(job.agent_id) ? '#555' : '#f57c00',
                                      color: '#fff',
                                      border: 'none',
                                      borderRadius: '0.25rem',
                                      cursor: pausingJobs.has(job.agent_id) ? 'not-allowed' : 'pointer',
                                    }}
                                    title="Pause extraction"
                                  >
                                    {pausingJobs.has(job.agent_id) ? 'Pausing…' : 'Pause'}
                                  </button>
                                )}
                              </td>
                            </tr>
                            {/* Expandable details row */}
                            {isExpanded && (
                              <tr
                                key={job.job_id + '-details'}
                                style={{ borderBottom: '1px solid #1a1a2a', background: '#16161e' }}
                              >
                                <td colSpan={8} style={{ padding: '0.4rem' }}>
                                  <div style={{ fontSize: '0.65rem', color: textMuted, marginBottom: '0.25rem' }}>
                                    <span style={{ fontWeight: '600', color: textPrimary }}>Phase Details:</span>
                                  </div>
                                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem' }}>
                                    {Object.entries(job.record_counts || {}).map(([key, value]: [string, any]) => (
                                      <div key={key} style={{ display: 'flex', flexDirection: 'column', gap: '0.1rem', minWidth: '120px' }}>
                                        <span style={{ fontSize: '0.6rem', color: textMuted }}>{key}</span>
                                        <span style={{ fontSize: '0.7rem', color: textPrimary, fontFamily: 'monospace' }}>
                                          {typeof value === 'number' ? value.toLocaleString() : typeof value === 'object' ? JSON.stringify(value) : String(value)}
                                        </span>
                                      </div>
                                    ))}
                                    {(job.completed_phases || []).length > 0 && (
                                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.1rem', minWidth: '140px' }}>
                                        <span style={{ fontSize: '0.6rem', color: textMuted }}>Completed Phases</span>
                                        <span style={{ fontSize: '0.7rem', color: '#4caf50', fontFamily: 'monospace' }}>
                                          {(job.completed_phases as string[]).join(', ')}
                                        </span>
                                      </div>
                                    )}
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.1rem', minWidth: '100px' }}>
                                      <span style={{ fontSize: '0.6rem', color: textMuted }}>Phase Config</span>
                                      <span style={{ fontSize: '0.65rem', color: textPrimary, fontFamily: 'monospace' }}>
                                        {JSON.stringify(job.phase_config || {})}
                                      </span>
                                    </div>
                                  </div>
                                  {job.error_message && (
                                    <div style={{ marginTop: '0.25rem', color: themeColors.error, fontSize: '0.65rem', background: themeColors.error + '11', padding: '0.25rem', borderRadius: '0.2rem', border: '1px solid ' + themeColors.error + '33' }}>
                                      Error: {job.error_message}
                                    </div>
                                  )}
                                  {job.validate_correct && Object.keys(job.validate_correct).length > 0 && (
                                    <div style={{ marginTop: '0.25rem' }}>
                                      <span style={{ fontSize: '0.6rem', color: textMuted, display: 'block', marginBottom: '0.1rem' }}>Validate/Correct:</span>
                                      {Object.entries(job.validate_correct as Record<string, boolean>).map(([phase, isValid]) => (
                                        <div key={phase} style={{ fontSize: '0.65rem', display: 'flex', gap: '0.5rem' }}>
                                          <span style={{ color: textMuted }}>{phase}:</span>
                                          <span style={{ color: isValid ? '#4caf50' : '#ff9800', fontWeight: '600' }}>{isValid ? '✓ validated' : '⚠ needs validate'}</span>
                                        </div>
                                      ))}
                                    </div>
                                  )}
                                </td>
                              </tr>
                            )}
                          </>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recently Completed / Failed Jobs (last 15 minutes) */}
      {recentCompletedJobs.length > 0 && (
        <div style={{ marginTop: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
            <div style={{ fontSize: '0.7rem', color: textMuted, fontWeight: '600' }}>
              Recently Completed / Failed (last 15 min)
            </div>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.7rem' }}>
            <thead>
              <tr style={{ textAlign: 'left', borderBottom: '1px solid #1a1a2a' }}>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Job ID</th>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Environment</th>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Build</th>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Status</th>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500', width: '100px' }}>Progress</th>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Time</th>
                <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Records</th>
              </tr>
            </thead>
            <tbody>
              {recentCompletedJobs.map((job: any) => {
                const totalRecords = (Object.values(job.record_counts || {}) as number[]).reduce((a: number, b: number) => a + b, 0);
                return (
                  <tr
                    key={job.job_id}
                    style={{ borderBottom: '1px solid #1a1a2a', background: job.status === 'failed' ? '#3a1a1a22' : 'transparent' }}
                  >
                    <td style={{ padding: '0.4rem', color: textPrimary, fontFamily: 'monospace', fontSize: '0.65rem' }}>
                      {job.job_id.replace('extract-', '')}
                    </td>
                    <td style={{ padding: '0.4rem', color: textPrimary }}>{job.environment}</td>
                    <td style={{ padding: '0.4rem', color: textMuted }}>{job.build_number ?? 'auto'}</td>
                    <td style={{ padding: '0.4rem' }}>
                      <span
                        style={{
                          display: 'inline-block',
                          padding: '0.1rem 0.4rem',
                          borderRadius: '0.2rem',
                          fontSize: '0.6rem',
                          background: jobStatusColor(job.status) + '22',
                          color: jobStatusColor(job.status),
                          border: '1px solid ' + jobStatusColor(job.status) + '55',
                        }}
                      >
                        {job.status}
                      </span>
                    </td>
                    <td style={{ padding: '0.2rem', fontSize: '0.65rem' }}>
                      <div style={{ width: '60px', height: '8px', background: '#2a2a3a', borderRadius: '4px', overflow: 'hidden', position: 'relative' }}>
                        <div style={{ width: job.progress ? job.progress + '%' : '0%', height: '100%', background: accentOrange, transition: 'width 0.3s' }} />
                        <div style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.6rem', fontWeight: '600', color: textPrimary }}>
                          {job.progress !== undefined ? job.progress.toFixed(0) + '%' : '—'}
                        </div>
                      </div>
                    </td>
                    <td style={{ padding: '0.4rem', color: textMuted, fontSize: '0.65rem' }}>
                      {formatJobTime(job.completed_at)}
                    </td>
                    <td style={{ padding: '0.4rem', color: textPrimary, fontSize: '0.65rem' }}>
                      {totalRecords}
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
}