import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
// BUILD_TEST_APP_MARKER
import { Header } from './components/Layout/Header';
import { MainCanvas } from './components/Layout/MainCanvas';
import { SettingsCanvas } from './components/Layout/SettingsCanvas/SettingsCanvas';
// BUILD_TEST_APP_2
import { ReferenceDbControl } from './components/Layout/ReferenceDbControl';
import { DatabaseCompareControl } from './components/Layout/DatabaseCompareControl';
import JobHistoryControl from './components/Layout/JobHistoryControl';
import { RefDbCreateControl } from './components/Layout/RefDbCreateControl';
import { RefDbManageControl } from './components/Layout/RefDbManageControl';
import { RefDbBackupRestoreControl } from './components/Layout/RefDbBackupRestoreControl';
import { RefDbTableViewerControl } from './components/Layout/RefDbTableViewerControl';
import { RefDbLogViewerControl } from './components/Layout/RefDbLogViewerControl';
import { RefDbPhaseStatusControl } from './components/Layout/RefDbPhaseStatusControl';
import { RefDbSidebar } from './components/Layout/RefDbSidebar';
import { Footer } from './components/Layout/Footer';

// Theme colors
import { DARK_THEME, LIGHT_THEME, getThemeCSSVars, getThemeColors } from './theme';

interface FeaturePageProps {
  feature: any;
}

function FeaturePage({ feature }: FeaturePageProps) {
  return (
    <div style={{ padding: '1rem' }}>
      <h1>{feature.name}</h1>
      <p>{feature.description}</p>
      <p>Route: {feature.route}</p>
    </div>
  );
}

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [userName, setUserName] = useState<string>('');
  const [isDarkTheme, setIsDarkTheme] = useState(true);
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const [authTier, setAuthTier] = useState<string | null>(null);

  // Handle OAuth callback redirect from backend
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const authTierParam = params.get('auth_tier');
    const userParam = params.get('user');
    const messageParam = params.get('message');

    if (authTierParam && userParam) {
      try {
        const user = JSON.parse(decodeURIComponent(userParam));
        const tierMap: Record<string, string> = {
          google: 'user',
          rsi: 'rsi',
        };
        const tier = tierMap[authTierParam] || 'user';

        localStorage.setItem('oam-authenticated', 'true');
        localStorage.setItem('oam-auth-tier', tier);
        localStorage.setItem('oam-username', user.email || user.name || '');
        localStorage.setItem(
          'oam-auth',
          JSON.stringify({
            tier,
            userName: user.email || user.name || '',
            permissions: {
              settingsTabAccess: [],
              settingsTabEdit: [],
              featureAccess: [],
              agentManagement: [],
              dataAccess: [],
            },
          })
        );

        setIsAuthenticated(true);
        setUserName(user.email || user.name || '');
        setAuthTier(tier);

        // Clean URL and redirect to home
        window.history.replaceState({}, document.title, '/');
        window.location.href = '/';
      } catch (e) {
        console.error('Failed to parse auth callback:', e);
      }
    } else if (params.get('error')) {
      const errorMsg = params.get('message') || 'Authentication failed';
      console.error('Auth callback error:', errorMsg);
      alert(`Authentication failed: ${errorMsg}`);
      // Clean URL and redirect to home
      window.history.replaceState({}, document.title, '/');
      window.location.href = '/';
    }
  }, []);

  // Load theme and auth state from localStorage on mount
  useEffect(() => {
    const savedTheme = localStorage.getItem('oam-theme');
    if (savedTheme !== null) {
      setIsDarkTheme(savedTheme === 'dark');
    }

    const savedAuth = localStorage.getItem('oam-authenticated');
    if (savedAuth === 'true') {
      setIsAuthenticated(true);
      setUserName(localStorage.getItem('oam-username') || 'Admin');
      setAuthTier(localStorage.getItem('oam-auth-tier') || null);
    }
  }, []);

  // Apply theme to document - set CSS variables and data-theme attribute
  useEffect(() => {
    const theme = isDarkTheme ? 'dark' : 'light';
    const colors = getThemeCSSVars(theme);

    document.documentElement.setAttribute('data-theme', theme);
    Object.entries(colors).forEach(([key, value]) => {
      document.documentElement.style.setProperty(key, value);
    });

    document.body.style.backgroundColor = isDarkTheme ? DARK_THEME.bg : LIGHT_THEME.bg;
    document.body.style.color = isDarkTheme ? DARK_THEME.textPrimary : LIGHT_THEME.textPrimary;
  }, [isDarkTheme]);

  const handleLogin = (username: string) => {
    setIsAuthenticated(true);
    setUserName(username);
    localStorage.setItem('oam-authenticated', 'true');
    localStorage.setItem('oam-username', username);
  };

  const handleLogout = () => {
    setIsAuthenticated(false);
    setUserName('');
    localStorage.removeItem('oam-authenticated');
    localStorage.removeItem('oam-username');
  };

  const handleLogoClick = () => {
    window.location.href = '/';
  };

  return (
    <BrowserRouter>
      {/* Level 0: Base page background - fills entire viewport */}
      <div 
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: isDarkTheme ? DARK_THEME.bg : LIGHT_THEME.bg,
          color: isDarkTheme ? DARK_THEME.textPrimary : LIGHT_THEME.textPrimary,
          margin: 0,
          padding: 0,
          overflow: 'hidden',
        }}
      >
        {/* Level 2: Header - fixed at top edge */}
        <Header 
          isAuthenticated={isAuthenticated}
          userName={userName}
          onLogoClick={handleLogoClick}
          onSignIn={() => {
            if (!isAuthenticated) {
              handleLogin('admin');
            } else {
              handleLogout();
            }
          }}
          onThemeToggle={() => setIsDarkTheme(prev => !prev)}
          isDarkTheme={isDarkTheme}
        />
        {/* Level 1: Main Canvas - fills gap between Header and Footer */}
        <Routes>
          <Route path="/" element={<MainCanvas isDarkTheme={isDarkTheme} />} />
          {/* Reference DB Control - Landing page (NO sidebar - card menu only) */}
          <Route path="/refdb" element={<ReferenceDbControl isDarkTheme={isDarkTheme} />} />
          {/* Reference DB Control - Child pages (each with flat sidebar for cross-navigation) */}
          <Route path="/refdb/create" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '3%',
                bottom: '48px', // Above Footer
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <RefDbCreateControl isDarkTheme={isDarkTheme} />
              </div>
            </>
          } />
          <Route path="/refdb/manage" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '0',
                bottom: '48px',
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <RefDbManageControl isDarkTheme={isDarkTheme} />
              </div>
            </>
          } />
          <Route path="/refdb/backup-restore" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '0',
                bottom: '48px',
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <RefDbBackupRestoreControl isDarkTheme={isDarkTheme} />
              </div>
            </>
          } />
          <Route path="/refdb/table-viewer" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '0',
                bottom: '48px',
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <RefDbTableViewerControl isDarkTheme={isDarkTheme} />
              </div>
            </>
          } />
          <Route path="/refdb/log-viewer" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '0',
                bottom: '48px',
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <RefDbLogViewerControl isDarkTheme={isDarkTheme} />
              </div>
            </>
          } />
          <Route path="/refdb/phase-status" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '0',
                bottom: '48px',
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <RefDbPhaseStatusControl isDarkTheme={isDarkTheme} />
              </div>
            </>
          } />
          <Route path="/refdb/jobs" element={
            <>
              <RefDbSidebar isDarkTheme={isDarkTheme} />
              <div style={{
                position: 'absolute',
                top: '64px',
                left: '3%',
                right: '0',
                bottom: '48px',
                overflowY: 'auto',
                overflowX: 'hidden',
                backgroundColor: colors.bg,
                color: colors.textPrimary,
              }}
              >
                <JobHistoryControl />
              </div>
            </>
          } />
          <Route path="/compare" element={<DatabaseCompareControl isDarkTheme={isDarkTheme} />} />
          <Route path="/auth/callback" element={<></>} />
          <Route path="/settings" element={<SettingsCanvas isAuthenticated={isAuthenticated} />} />
        </Routes>
        {/* Level 2: Footer - fixed at bottom edge */}
        <Footer 
          isAuthenticated={isAuthenticated}
          userName={userName}
          isDarkTheme={isDarkTheme}
        />
      </div>
    </BrowserRouter>
  );
}

export default App;