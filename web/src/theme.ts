// Shared theme colors for dark and light modes
export type Theme = 'dark' | 'light';

export const DARK_THEME = {
  // Backgrounds
  bg: '#0a0a0f',           // Deep navy - page background
  panel: '#12121a',        // Slightly lighter - cards, group boxes
  panelBorder: '#2a2a3a',  // Subtle borders
  panelBorderActive: '#ff6b2c',
  inputBg: '#0a0a0f',

  // Accent
  accent: '#ff6b2c',       // Orange - primary actions, buttons
  accentHover: '#e85c1f',  // Darker orange on hover

  // Text
  textPrimary: '#e0e0e8',  // Near-white
  textSecondary: '#7a7a8a', // Muted grey-blue
  textMuted: '#7a7a8a',

  // Status
  success: '#4caf50',
  error: '#dc2626',
  warning: '#ff9800',
  pending: '#2196f3',
};

export const LIGHT_THEME = {
  // Backgrounds
  bg: '#e8e8ea',           // Light grey - page background (not pure white)
  panel: '#f5f5f5',        // Slightly darker grey - cards, group boxes
  panelBorder: '#cccccc',  // Subtle borders
  panelBorderActive: '#00796b',
  inputBg: '#ffffff',

  // Accent
  accent: '#009688',       // Teal - primary actions, buttons (replaces orange)
  accentHover: '#00796b',  // Darker teal on hover

  // Text
  textPrimary: '#1a1a1a',  // Near-black for contrast on light bg
  textSecondary: '#4a4a4a', // Dark grey
  textMuted: '#6a6a6a',

  // Status
  success: '#2e7d32',
  error: '#c62828',
  warning: '#ef6c00',
  pending: '#1565c0',
};

export function getThemeColors(theme: Theme) {
  return theme === 'dark' ? DARK_THEME : LIGHT_THEME;
}

export function getThemeCSSVars(theme: Theme) {
  const colors = getThemeColors(theme);
  return {
    '--bg-color': colors.bg,
    '--panel-bg': colors.panel,
    '--panel-border': colors.panelBorder,
    '--panel-border-active': colors.panelBorderActive,
    '--accent-color': colors.accent,
    '--accent-hover': colors.accentHover,
    '--text-primary': colors.textPrimary,
    '--text-secondary': colors.textSecondary,
    '--text-muted': colors.textMuted,
    '--success': colors.success,
    '--error': colors.error,
    '--warning': colors.warning,
    '--pending': colors.pending,
  };
}
