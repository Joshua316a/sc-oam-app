import { useState, useCallback, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

// Theme colors
import { getThemeColors } from '../../theme';

// SVG Icons
const HouseIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
    <polyline points="9 22 9 12 15 12 15 22" />
  </svg>
);

const GearIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="3" />
    <path d="M22 12 L18.5 14.7 L19.1 19.1 L14.7 18.5 L12 22 L9.3 18.5 L4.9 19.1 L5.5 14.7 L2 12 L5.5 9.3 L4.9 4.9 L9.3 5.5 L12 2 L14.7 5.5 L19.1 4.9 L18.5 9.3 Z" />
  </svg>
);

const SunIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="5" />
    <line x1="12" y1="1" x2="12" y2="3" />
    <line x1="12" y1="21" x2="12" y2="23" />
    <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
    <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
    <line x1="1" y1="12" x2="3" y2="12" />
    <line x1="21" y1="12" x2="23" y2="12" />
    <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
    <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
  </svg>
);

const MoonIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79" />
  </svg>
);

// Context-specific menu items by page
const CONTEXT_MENU_ITEMS: Record<string, string[]> = {
  '/dev/fleet': ['Ships', 'Hangar', 'Manufacturers', 'Missions'],
  '/dev/inventory': ['Items', 'Warehouse', 'Categories', 'Search'],
  '/dev/blueprints': ['Designs', 'Templates', 'Components', 'Materials'],
  '/dev/extraction': ['Sites', 'Operations', 'Yields', 'Resources'],
};

interface HeaderProps {
  isAuthenticated?: boolean;
  userName?: string;
  onLogoClick?: () => void;
  onSignIn?: () => void;
  onSettings?: () => void;
  onThemeToggle?: (isDark: boolean) => void;
  isDarkTheme?: boolean;
}

export function Header({
  isAuthenticated = false,
  userName,
  onLogoClick,
  onSignIn,
  onSettings,
  onThemeToggle,
  isDarkTheme = true,
}: HeaderProps) {
  const [isAuthDialogOpen, setIsAuthDialogOpen] = useState(false);
  const [authMethod, setAuthMethod] = useState<'google' | 'rsi' | 'local'>('google');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [localUserName, setLocalUserName] = useState<string>('');
  const navigate = useNavigate();

  // Resolve theme colors based on current theme
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  // Load theme from localStorage on mount
  useEffect(() => {
    // Apply theme to document
    if (isDarkTheme) {
      document.documentElement.setAttribute('data-theme', 'dark');
      document.body.style.backgroundColor = colors.bg;
      document.body.style.color = colors.textPrimary;
    } else {
      document.documentElement.setAttribute('data-theme', 'light');
      document.body.style.backgroundColor = colors.bg;
      document.body.style.color = colors.textPrimary;
    }
  }, [isDarkTheme, colors]);

  const handleLogoClick = () => {
    if (onLogoClick) {
      onLogoClick();
    }
  };

  const handleSignIn = () => {
    setIsAuthDialogOpen(true);
  };

  const handleThemeToggle = () => {
    const newTheme = !isDarkTheme;
    localStorage.setItem('oam-theme', newTheme ? 'dark' : 'light');
    if (onThemeToggle) {
      onThemeToggle(newTheme);
    }
  };

  const handleSettings = () => {
    navigate('/settings');
  };

  // Backend API URL for OAuth redirects (frontend on 3000, backend on 8000)
  const BACKEND_URL = 'http://localhost:8000';

  // Google OAuth login - redirects to backend which redirects to Google
  const handleGoogleLogin = () => {
    const email = username || '';
    const params = email ? `?login_hint=${encodeURIComponent(email)}` : '';
    window.location.href = `${BACKEND_URL}/api/auth/google/login${params}`;
  };

  // RSI login - redirects to backend which redirects to Google OAuth (RSI tier)
  const handleRsiLogin = () => {
    const email = username || '';
    const params = email ? `?login_hint=${encodeURIComponent(email)}` : '';
    window.location.href = `${BACKEND_URL}/api/auth/rsi/login${params}`;
  };

  // Local username/password login
  const handleLocalLogin = () => {
    setIsAuthDialogOpen(false);
    setLocalUserName(username || 'Admin');
    localStorage.setItem('oam-authenticated', 'true');
    localStorage.setItem('oam-auth-tier', 'user');
    localStorage.setItem('oam-username', username || 'Admin');
    setUsername('');
    setPassword('');
  };

  const handleAuthCancel = () => {
    setIsAuthDialogOpen(false);
    setUsername('');
    setPassword('');
  };

  const getContextMenuItems = () => {
    const currentPath = window.location.pathname;
    return CONTEXT_MENU_ITEMS[currentPath] || CONTEXT_MENU_ITEMS['/dev/fleet'];
  };

  return (
    <>
      <header style={{
        background: colors.bg,
        color: colors.textPrimary,
        height: '48px',
        display: 'flex',
        alignItems: 'center',
        borderBottom: `1px solid ${colors.panelBorder}`,
        zIndex: 200,
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        margin: 0,
        padding: 0,
        width: '100%',
      }}>
        {/* Left Area: Brand Icon (House) */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          flex: 1,
          paddingLeft: '1.5rem',
        }}>
          <button
            onClick={handleLogoClick}
            style={{
              background: colors.accent,
              color: colors.bg,
              border: 'none',
              borderRadius: '0.25rem',
              padding: '0.5rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.background = colors.accentHover;
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.background = colors.accent;
            }}
          >
            <HouseIcon />
          </button>
        </div>

        {/* Center Area: App Name + Context Menu Bar */}
        <div style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <h1 style={{ fontSize: '1.25rem', fontWeight: 'bold', margin: 0 }}>
            Star Citizen ORG Asset Management
          </h1>
          <div style={{
            display: 'flex',
            gap: '1rem',
            marginTop: '0.125rem',
          }}>
            {getContextMenuItems().map((item) => (
              <button
                key={item}
                onClick={() => {}}
                style={{
                  background: 'transparent',
                  color: colors.textPrimary,
                  border: 'none',
                  borderRadius: '0.25rem',
                  padding: '0.25rem 0.75rem',
                  fontSize: '0.75rem',
                  cursor: 'pointer',
                }}
                onMouseEnter={(e) => {
                  (e.currentTarget as HTMLElement).style.background = isDarkTheme ? '#1a1a2a' : '#e0e0e0';
                }}
                onMouseLeave={(e) => {
                  (e.currentTarget as HTMLElement).style.background = 'transparent';
                }}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        {/* Right Area: Settings, Theme Toggle, Sign-In */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          flex: 1,
          justifyContent: 'flex-end',
          paddingRight: '1.5rem',
          gap: '1rem',
        }}>
          {/* Settings Icon */}
          <button
            onClick={handleSettings}
            style={{
              background: colors.accent,
              color: colors.bg,
              border: 'none',
              borderRadius: '0.25rem',
              padding: '0.5rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.background = colors.accentHover;
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.background = colors.accent;
            }}
          >
            <GearIcon />
          </button>

          {/* Theme Toggle */}
          <button
            onClick={handleThemeToggle}
            style={{
              background: colors.accent,
              color: colors.bg,
              border: 'none',
              borderRadius: '0.25rem',
              padding: '0.5rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.background = colors.accentHover;
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.background = colors.accent;
            }}
          >
            {isDarkTheme ? <SunIcon /> : <MoonIcon />}
          </button>

          {/* Sign-In Button */}
          <button
            onClick={handleSignIn}
            style={{
              background: isAuthenticated ? colors.accent : 'transparent',
              color: isAuthenticated ? colors.bg : colors.textPrimary,
              border: isAuthenticated ? 'none' : `1px solid ${colors.accent}`,
              borderRadius: '0.375rem',
              padding: '0.25rem 0.75rem',
              fontSize: '0.75rem',
              fontWeight: '500',
              cursor: 'pointer',
            }}
            onMouseEnter={(e) => {
              if (!isAuthenticated) {
                (e.currentTarget as HTMLElement).style.background = isDarkTheme ? '#1a1a2a' : '#e0e0e0';
              }
            }}
            onMouseLeave={(e) => {
              if (!isAuthenticated) {
                (e.currentTarget as HTMLElement).style.background = 'transparent';
              }
            }}
          >
            {isAuthenticated ? userName || 'Profile' : 'Sign In'}
          </button>
        </div>
      </header>

      {/* Authentication Dialog */}
      {isAuthDialogOpen && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(0, 0, 0, 0.7)',
          zIndex: 400,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <div style={{
            background: colors.panel,
            border: `1px solid ${colors.accent}`,
            borderRadius: '0.375rem',
            padding: '1.5rem',
            width: '400px',
            maxWidth: '90vw',
            maxHeight: '90vh',
            overflowY: 'auto',
            boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.5)',
          }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: '1rem',
            }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold', margin: 0, color: colors.textPrimary }}>
                Sign In
              </h2>
              <button
                onClick={handleAuthCancel}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: colors.textSecondary,
                  cursor: 'pointer',
                  fontSize: '1.25rem',
                }}
              >
                ✕
              </button>
            </div>

            {/* Auth Method Selection */}
            <div style={{ marginBottom: '1rem' }}>
              <div style={{ color: colors.textMuted, fontSize: '0.75rem', marginBottom: '0.5rem' }}>
                Sign In Method
              </div>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button
                  onClick={() => setAuthMethod('google')}
                  style={{
                    background: authMethod === 'google' ? colors.accent : colors.bg,
                    border: `1px solid ${authMethod === 'google' ? colors.accent : colors.panelBorder}`,
                    borderRadius: '0.375rem',
                    color: authMethod === 'google' ? colors.bg : colors.textPrimary,
                    padding: '0.5rem 0.75rem',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                  }}
                >
                  🔐 Google OAuth
                </button>
                <button
                  onClick={() => setAuthMethod('rsi')}
                  style={{
                    background: authMethod === 'rsi' ? colors.accent : colors.bg,
                    border: `1px solid ${authMethod === 'rsi' ? colors.accent : colors.panelBorder}`,
                    color: authMethod === 'rsi' ? colors.bg : colors.textPrimary,
                    borderRadius: '0.375rem',
                    padding: '0.5rem 0.75rem',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.25rem',
                  }}
                >
                  <span>🏛️</span>
                  <span>RSI Login</span>
                </button>
                <button
                  onClick={() => setAuthMethod('local')}
                  style={{
                    background: authMethod === 'local' ? colors.accent : colors.bg,
                    border: `1px solid ${authMethod === 'local' ? colors.accent : colors.panelBorder}`,
                    color: authMethod === 'local' ? colors.bg : colors.textPrimary,
                    borderRadius: '0.375rem',
                    padding: '0.5rem 0.75rem',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.25rem',
                  }}
                >
                  <span>🔐</span>
                  <span>Local Account</span>
                </button>
              </div>
            </div>

            {/* Authentication Form */}
            <div style={{ marginBottom: '1rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
                <span style={{ fontWeight: '600', color: colors.textPrimary, fontSize: '0.875rem' }}>
                  Sign in with {authMethod === 'google' ? 'Google' : authMethod === 'rsi' ? 'RSI' : 'Local'}
                </span>
              </div>
              <input
                type={authMethod === 'google' ? 'email' : 'text'}
                placeholder={authMethod === 'google' ? 'Enter Google email' : authMethod === 'rsi' ? 'Enter RSI username' : 'Username'}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                style={{
                  width: '100%',
                  padding: '0.5rem',
                  background: colors.inputBg,
                  border: `1px solid ${colors.accent}`,
                  borderRadius: '0.375rem',
                  color: colors.textPrimary,
                  fontSize: '0.875rem',
                  boxSizing: 'border-box',
                }}
              />
              {authMethod !== 'google' && (
                <div style={{ marginTop: '0.5rem' }}>
                  <label style={{ display: 'block', marginBottom: '0.25rem', color: colors.textMuted, fontSize: '0.75rem' }}>
                    Password
                  </label>
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    style={{
                      width: '100%',
                      padding: '0.5rem',
                      background: colors.inputBg,
                      border: `1px solid ${colors.accent}`,
                      color: colors.textPrimary,
                      fontSize: '0.875rem',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>
              )}
            </div>

            <div style={{ display: 'flex', gap: '0.75rem', marginTop: '1rem' }}>
              <button
                onClick={handleAuthCancel}
                style={{
                  background: 'transparent',
                  color: colors.textPrimary,
                  border: `1px solid ${colors.accent}`,
                  borderRadius: '0.375rem',
                  padding: '0.5rem 1rem',
                  fontSize: '0.875rem',
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
              <button
                onClick={authMethod === 'google' ? handleGoogleLogin : authMethod === 'rsi' ? handleRsiLogin : handleLocalLogin}
                style={{
                  background: colors.accent,
                  color: colors.bg,
                  border: 'none',
                  borderRadius: '0.375rem',
                  padding: '0.5rem 1rem',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                {authMethod === 'google' ? 'Continue with Google' : authMethod === 'rsi' ? 'Login with RSI' : 'Sign In'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
