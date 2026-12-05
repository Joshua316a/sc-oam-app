import { useState } from 'react';
import { getWidgetTheme, WIDGET_SPACING, WIDGET_BORDER_RADIUS, WIDGET_TYPOGRAPHY } from '../theme';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type ButtonSize = 'sm' | 'md' | 'lg';

interface ButtonProps {
  children: React.ReactNode;
  variant?: ButtonVariant;
  size?: ButtonSize;
  disabled?: boolean;
  loading?: boolean;
  onClick?: () => void;
  isDarkTheme?: boolean;
}

const VARIANT_STYLES: Record<ButtonVariant, (colors: any) => React.CSSProperties> = {
  primary: (colors) => ({
    background: colors.accent,
    color: '#0a0a0f', // dark text on accent
    border: `1px solid ${colors.accent}`,
  }),
  secondary: (colors) => ({
    background: colors.panel,
    color: colors.textPrimary,
    border: `1px solid ${colors.panelBorder}`,
  }),
  ghost: (colors) => ({
    background: 'transparent',
    color: colors.textPrimary,
    border: 'none',
  }),
  danger: (colors) => ({
    background: colors.error,
    color: '#ffffff',
    border: `1px solid ${colors.error}`,
  }),
};

const SIZE_STYLES: Record<ButtonSize, React.CSSProperties> = {
  sm: {
    padding: `${WIDGET_SPACING.xs} ${WIDGET_SPACING.sm}`,
    fontSize: WIDGET_TYPOGRAPHY.caption.fontSize,
  },
  md: {
    padding: `${WIDGET_SPACING.sm} ${WIDGET_SPACING.md}`,
    fontSize: WIDGET_TYPOGRAPHY.body.fontSize,
  },
  lg: {
    padding: `${WIDGET_SPACING.md} ${WIDGET_SPACING.lg}`,
    fontSize: WIDGET_TYPOGRAPHY.heading.fontSize,
  },
};

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  disabled = false,
  loading = false,
  onClick,
  isDarkTheme = true,
}: ButtonProps) {
  const [pressed, setPressed] = useState(false);
  const colors = getWidgetTheme(isDarkTheme ? 'dark' : 'light').colors;
  const variantStyle = VARIANT_STYLES[variant](colors);
  const sizeStyle = SIZE_STYLES[size];

  const handleMouseDown = () => { if (!disabled && !loading) setPressed(true); };
  const handleMouseUp = () => setPressed(false);
  const handleMouseLeave = () => setPressed(false);

  const handleClick = () => {
    if (!disabled && !loading && onClick) {
      onClick();
    }
  };

  const baseStyle: React.CSSProperties = {
    ...variantStyle,
    ...sizeStyle,
    borderRadius: WIDGET_BORDER_RADIUS.md,
    cursor: disabled || loading ? 'not-allowed' : 'pointer',
    transition: 'all 0.2s ease',
    width: '100%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '0.5rem',
    boxShadow: pressed
      ? '0 4px 6px -1px rgba(0, 0, 0, 0.5)'
      : '0 10px 15px -3px rgba(0, 0, 0, 0.3)',
    transform: pressed ? 'translateY(2px)' : 'translateY(0px)',
    opacity: disabled || loading ? '0.5' : '1',
  };

  return (
    <button
      style={baseStyle}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseLeave}
      onClick={handleClick}
      disabled={disabled || loading}
      aria-disabled={disabled || loading}
    >
      {loading && (
        <span style={{ fontSize: '0.75rem', animation: 'spin 1s linear infinite' }} role="img" aria-label="loading">⟳</span>
      )}
      {!loading && children}
    </button>
  );
}
