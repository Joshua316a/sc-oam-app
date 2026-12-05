import { useState, useEffect } from 'react';

import { getThemeColors } from '../../theme';

export function Footer({ isAuthenticated = false, userName = '', isDarkTheme = true }: { isAuthenticated?: boolean; userName?: string; isDarkTheme?: boolean }) {
  const [lineIndex, setLineIndex] = useState(0);
  const [appStatus, setAppStatus] = useState<string>('');
  const [dbInfo, setDbInfo] = useState<string>('Reference DB: None  |  Profile DB: None');

  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  useEffect(() => {
    // Fetch app status from backend
    const fetchStatus = async () => {
      try {
        const apiBase = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api';
        const response = await fetch(`${apiBase.replace('/api', '')}/health`);
        const data = await response.json();
        setAppStatus(`OAM v${data.version} — Status: ${data.status.toUpperCase()}`);
      } catch (err) {
        setAppStatus('OAM — Status: unknown');
      }
    };
    fetchStatus();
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

  const DISCLAIMER =
    'This is an unofficial Star Citizen fansite, not affiliated with the Cloud Imperium group of companies. ' +
    'All content on this site not authored by its host or users are property of their respective owners. ' +
    'Star Citizen®, Roberts Space Industries® and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC';

  return (
    <footer style={{
      background: colors.bg,
      color: colors.textPrimary,
      height: '48px',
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
    }}>
      <div style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', flex: 1, display: 'flex', alignItems: 'center' }}>
        {currentLine}
      </div>
      <div style={{ fontSize: '0.75rem', color: colors.textMuted, textAlign: 'center', marginTop: '2px', display: 'flex', alignItems: 'center' }}>
        {DISCLAIMER}
      </div>
    </footer>
  );
}
