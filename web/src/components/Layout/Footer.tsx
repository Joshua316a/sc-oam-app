import { useState, useEffect } from 'react';

import { getThemeColors } from '../../theme';
import { listAgents } from '../../api';

export function Footer({ isAuthenticated = false, userName = '', isDarkTheme = true }: { isAuthenticated?: boolean; userName?: string; isDarkTheme?: boolean }) {
  const [lineIndex, setLineIndex] = useState(0);
  const [appStatus, setAppStatus] = useState<string>('');
  const [dbInfo, setDbInfo] = useState<string>('Reference DB: None  |  Profile DB: None');

  // Container status lights
  const [coreBackendStatus, setCoreBackendStatus] = useState<'green' | 'amber' | 'red'>('amber');
  const [coreDbStatus, setCoreDbStatus] = useState<'green' | 'amber' | 'red'>('amber');
  const [coreWebuiStatus, setCoreWebuiStatus] = useState<'green' | 'amber' | 'red'>('green');
  const [agentCount, setAgentCount] = useState(0);
  const [agentStatus, setAgentStatus] = useState<'green' | 'red'>('red');

  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  useEffect(() => {
    // Fetch app status from backend
    const fetchStatus = async () => {
      try {
        const apiBase = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api';
        const response = await fetch(`${apiBase.replace('/api', '')}/health`);
        if (response.ok) {
          const data = await response.json();
          setAppStatus(`OAM v${data.version} — Status: ${data.status.toUpperCase()}`);
          setCoreBackendStatus('green');
          // If the backend can respond, the DB is reachable too
          setCoreDbStatus('green');
        } else {
          setCoreBackendStatus('red');
          setCoreDbStatus('red');
        }
      } catch (err) {
        setAppStatus('OAM — Status: unknown');
        setCoreBackendStatus('red');
        setCoreDbStatus('red');
      }
    };
    fetchStatus();
  }, []);

  // Fetch connected agents (non-Core) - poll every 10 seconds
  useEffect(() => {
    const fetchAgents = async () => {
      try {
        const result = await listAgents();
        const count = result.agents?.length || 0;
        setAgentCount(count);
        setAgentStatus(count > 0 ? 'green' : 'red');
      } catch (err) {
        setAgentCount(0);
        setAgentStatus('red');
      }
    };
    fetchAgents();
    const interval = setInterval(fetchAgents, 10000);
    return () => clearInterval(interval);
  }, []);

  // ── Sync opened database from localStorage ──
  // ReferenceDbControl persists openedDatabase here; read it to show in footer
  useEffect(() => {
    const updateDbInfo = () => {
      try {
        const saved = localStorage.getItem('oam_opened_database');
        if (saved) {
          const db = JSON.parse(saved);
          setDbInfo(`Reference DB: ${db.databaseName} (Build ${db.buildNumber})  |  Profile DB: None`);
        } else {
          setDbInfo('Reference DB: None  |  Profile DB: None');
        }
      } catch {
        setDbInfo('Reference DB: None  |  Profile DB: None');
      }
    };
    updateDbInfo();
    window.addEventListener('storage', updateDbInfo);
    window.addEventListener('oam_opened_database_changed', updateDbInfo);
    return () => {
      window.removeEventListener('storage', updateDbInfo);
      window.removeEventListener('oam_opened_database_changed', updateDbInfo);
    };
  }, []);

  // Cycle through status lines every 30 seconds each
  useEffect(() => {
    const interval = setInterval(() => {
      setLineIndex((prev) => (prev + 1) % 3);
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  const loggedOnLine = isAuthenticated
    ? `Logged on: ${userName || 'Admin'}`
    : 'Logged off';

  const statusLines = [
    loggedOnLine,
    appStatus || 'OAM — Loading...',
    dbInfo || 'Reference DB: None  |  Profile DB: None',
  ];

  const currentLine = statusLines[lineIndex];

  const lightColor = (status: 'green' | 'amber' | 'red') => {
    switch (status) {
      case 'green': return '#4caf50';
      case 'amber': return '#ff9800';
      case 'red': return '#f44336';
    }
  };

  const agentLightColor = (status: 'green' | 'red') => {
    return status === 'green' ? '#4caf50' : '#f44336';
  };

  const DISCLAIMER =
    'This is an unofficial Star Citizen fansite, not affiliated with the Cloud Imperium group of companies. ' +
    'All content on this site not authored by its host or users are property of their respective owners. ' +
    'Star Citizen®, Roberts Space Industries® and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC';

  return (
    <footer style={{
      background: colors.bg,
      color: colors.textPrimary,
      height: '72px',
      borderTop: `1px solid ${colors.panelBorder}`,
      fontSize: '1rem',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      zIndex: 200,
      position: 'fixed',
      bottom: 0,
      left: 0,
      right: 0,
      margin: 0,
      padding: 0,
      width: '100%',
      paddingLeft: '1.5rem',
      paddingRight: '1.5rem',
      boxSizing: 'border-box',
    }}>
      {/* Line 1: cycling status text */}
      <div style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', flex: 1, display: 'flex', alignItems: 'center', marginBottom: '4px' }}>
        {currentLine}
      </div>

      {/* Line 2: container traffic lights */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '2px' }}>
        <ContainerLight label="Core Backend" status={coreBackendStatus} color={lightColor(coreBackendStatus)} />
        <ContainerLight label="Core DB" status={coreDbStatus} color={lightColor(coreDbStatus)} />
        <ContainerLight label="Core WebUI" status={coreWebuiStatus} color={lightColor(coreWebuiStatus)} />
        <AgentLight count={agentCount} status={agentStatus} color={agentLightColor(agentStatus)} />
      </div>

      {/* Line 3: disclaimer */}
      <div style={{ fontSize: '0.75rem', color: colors.textMuted, textAlign: 'center', marginTop: '2px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        {DISCLAIMER}
      </div>
    </footer>
  );
}

interface ContainerLightProps {
  label: string;
  status: 'green' | 'amber' | 'red';
  color: string;
}

function ContainerLight({ label, status, color }: ContainerLightProps) {
  return (
    <span
      title={`${label}: ${status === 'green' ? 'Online/Healthy' : status === 'amber' ? 'Starting/Degraded' : 'Down/Offline'}`}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '0.25rem',
        fontSize: '0.75rem',
        fontWeight: '600',
        color: status === 'red' ? '#f44336' : status === 'amber' ? '#ff9800' : '#4caf50',
      }}
    >
      <span
        style={{
          display: 'inline-block',
          width: '8px',
          height: '8px',
          borderRadius: '50%',
          background: color,
          boxShadow: `0 0 4px ${color}`,
        }}
      ></span>
      {label}
    </span>
  );
}

interface AgentLightProps {
  count: number;
  status: 'green' | 'red';
  color: string;
}

function AgentLight({ count, status, color }: AgentLightProps) {
  return (
    <span
      title={`Game Agents: ${count} connected${status === 'red' ? ' — none connected' : ''}`}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '0.25rem',
        fontSize: '0.75rem',
        fontWeight: '600',
        color: status === 'red' ? '#f44336' : '#4caf50',
      }}
    >
      <span
        style={{
          display: 'inline-block',
          width: '8px',
          height: '8px',
          borderRadius: '50%',
          background: color,
          boxShadow: `0 0 4px ${color}`,
        }}
      ></span>
      Agents ({count})
    </span>
  );
}
