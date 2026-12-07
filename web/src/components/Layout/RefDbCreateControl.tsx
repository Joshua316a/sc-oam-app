import React, { useState, useEffect } from 'react';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import {
  AgentInfo,
  GameBuildInfo,
  ExtractionJobInfo,
  listAgents,
  listBuilds,
  listExtractionJobs,
  requestExtraction,
  getAgentConfig,
  updateAgentConfig,
} from '../../api';
import { getThemeColors } from '../../theme';
import { extractJobsByAgent } from '../../utils/databaseGrouping';

interface RefDbCreateControlProps {
  isDarkTheme?: boolean;
}

export function RefDbCreateControl({ isDarkTheme = true }: RefDbCreateControlProps): JSX.Element {
  const themeColors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const accentOrange = themeColors.accent;
  const textPrimary = themeColors.textPrimary;
  const textMuted = themeColors.textMuted;
  const successColor = themeColors.success;
  const errorColor = themeColors.error;
  const pendingColor = themeColors.pending;
  const panelBg = themeColors.bg;
  const panelBorder = themeColors.panelBorder;

  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [builds, setBuilds] = useState<GameBuildInfo[]>([]);
  const [jobs, setJobs] = useState<ExtractionJobInfo[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<string>('');
  const [selectedEnvironment, setSelectedEnvironment] = useState<string>('');
  const [selectedBuild, setSelectedBuild] = useState<number | null>(null);
  const [selectedBuildRelease, setSelectedBuildRelease] = useState<string>('');
  const [pauseEnabled, setPauseEnabled] = useState(false);
  const [agentConfig, setAgentConfig] = useState<{ pause_at_transition: boolean; pause_requested: boolean; auto_extract: Record<string, any>; game_root_path?: string } | null>(null);
  const [configLoading, setConfigLoading] = useState(false);
  const [isRequesting, setIsRequesting] = useState(false);
  const [requestMessage, setRequestMessage] = useState<string>('');
  const [requestError, setRequestError] = useState<string>('');
  const [phaseConfig, setPhaseConfig] = useState<{ phase_0_dcb?: boolean; phase_1_metadata?: boolean; phase_2_content?: boolean }>({
    phase_0_dcb: true,
    phase_1_metadata: true,
    phase_2_content: false,
  });
  const [resumeFromCompleted, setResumeFromCompleted] = useState(false);

  useEffect(() => {
    loadAllData();
    const interval = setInterval(loadAllData, 5000);
    return () => clearInterval(interval);
  }, []);

  const loadAllData = async () => {
    try {
      const [agentRes, buildRes, jobRes] = await Promise.all([
        listAgents().catch(() => ({ agents: [] })),
        listBuilds().catch(() => ({ builds: [] })),
        listExtractionJobs().catch(() => ({ jobs: [] })),
      ]);
      setAgents(agentRes.agents || []);
      setBuilds(buildRes.builds || []);
      setJobs(jobRes.jobs || []);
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

  // Group extracting (pending/running) jobs by agent
  const extractingJobsByAgent = extractJobsByAgent(jobs, agents);

  const handleTogglePause = async () => {
    if (!selectedAgent || !agentConfig) return;
    const newVal = !agentConfig.pause_at_transition;
    try {
      setConfigLoading(true);
      await updateAgentConfig(selectedAgent, { pause_at_transition: newVal, pause_requested: false });
      setAgentConfig((prev) => prev ? {
        ...prev,
        pause_at_transition: newVal,
        pause_requested: false,
      } : { pause_at_transition: newVal, pause_requested: false, auto_extract: {}, game_root_path: undefined });
      setRequestMessage(`Pause at phase transition ${newVal ? 'enabled' : 'disabled'}.`);
    } catch (err: any) {
      setRequestError(err.message || 'Failed to pause setting');
    } finally {
      setConfigLoading(false);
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
        phaseConfig,
        resume_from_completed: resumeFromCompleted,
      };
    try {
      const result = await requestExtraction(selectedAgent, payload);
      setRequestMessage(result.message || 'Extraction requested');
      setSelectedBuild(null);
      // Refresh jobs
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
        setConfigLoading(false);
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

  return (
    <CollapsibleGroupBox title="Create Database" icon="🗄️" width="95%">
      <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'flex-end', marginBottom: '0.5rem' }}>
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
                {agent.short_name ?? agent.agent_id} • {agent.host} ({agent.deploy_env} v${agent.version})${agent.machine_id ? ` | machine: ${agent.machine_id.substring(0, 8)}...` : ''}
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
        {/* Phase Configuration */}
        <div style={{ flex: 1, minWidth: '240px' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Phases to Extract
          </div>
          <div style={{ padding: '0.4rem', background: panelBg, border: '1px solid #2a2a3a', borderRadius: '0.375rem', display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={phaseConfig.phase_0_dcb ?? true}
                onChange={(e) => setPhaseConfig({ ...phaseConfig, phase_0_dcb: e.target.checked })}
                style={{ width: '14px', height: '14px', accentColor: accentOrange }}
              />
              <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>Phase 0: DCB Parsing</span>
              <span style={{ fontSize: '0.6rem', color: textMuted }}>(required for Phases 1 & 2)</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={phaseConfig.phase_1_metadata ?? true}
                onChange={(e) => setPhaseConfig({ ...phaseConfig, phase_1_metadata: e.target.checked })}
                style={{ width: '14px', height: '14px', accentColor: accentOrange }}
              />
              <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>Phase 1: File Metadata</span>
              <span style={{ fontSize: '0.6rem', color: textMuted }}>(required for Phase 2)</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={phaseConfig.phase_2_content ?? false}
                onChange={(e) => setPhaseConfig({ ...phaseConfig, phase_2_content: e.target.checked })}
                style={{ width: '14px', height: '14px', accentColor: accentOrange }}
              />
              <span style={{ fontSize: '0.75rem', fontWeight: '600' }}>Phase 2: Content Parsing</span>
              <span style={{ fontSize: '0.6rem', color: textMuted }}>(XML/socpak content, slower)</span>
            </div>
          </div>
        </div>
        {/* Resume from Completed */}
        <div style={{ minWidth: '120px', display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
          <div style={{ fontSize: '0.7rem', color: textMuted, marginBottom: '0.2rem' }}>
            Resume Behavior
          </div>
          <input
            type="checkbox"
            checked={resumeFromCompleted}
            onChange={() => setResumeFromCompleted(!resumeFromCompleted)}
            style={{ width: '14px', height: '14px', accentColor: accentOrange }}
          />
          <span style={{ fontSize: '0.7rem', color: textMuted }}>
            Resume from completed phases (skip already-completed phases)
          </span>
        </div>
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
                    <span style={{ fontSize: '0.7rem', fontWeight: '600' }}>
                      {agentGroup.agent_name}
                    </span>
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
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Build</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Status</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500', width: '100px' }}>Progress</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Time</th>
                        <th style={{ padding: '0.4rem', color: textMuted, fontWeight: '500' }}>Records</th>
                      </tr>
                    </thead>
                    <tbody>
                      {agentGroup.jobs.map((job) => {
                        const totalRecords = (Object.values(job.record_counts || {}) as number[]).reduce((a: number, b: number) => a + b, 0);
                        return (
                          <tr
                            key={job.job_id}
                            style={{ borderBottom: '1px solid #1a1a2a', background: job.status === 'running' ? panelBg + '22' : 'transparent' }}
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
                            <td style={{ padding: '0.4rem', color: textMuted, fontSize: '0.65rem' }}>
                              {job.progress !== undefined ? job.progress.toFixed(0) + '%' : '—'}
                            </td>
                            <td style={{ padding: '0.4rem', color: textMuted, fontSize: '0.65rem' }}>
                              {formatJobTime(job.requested_at)}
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
              </div>
            ))}
          </div>
        )}
      </div>
    </CollapsibleGroupBox>
  );
}
