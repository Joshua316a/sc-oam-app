import { useState } from 'react';
import { getWidgetTheme, WIDGET_SPACING, WIDGET_BORDER_RADIUS, WIDGET_TYPOGRAPHY } from '../theme';

interface FeatureButtonProps {
  id: string;
  name: string;
  description: string;
  route: string;
  icon: string;
  color?: string;
  disabled?: boolean;
  onClick?: () => void;
  isDarkTheme?: boolean;
}

const DEFAULT_COLOR = '#ff6b2c';

export function FeatureButton({
  id,
  name,
  description,
  route,
  icon,
  color = DEFAULT_COLOR,
  disabled = false,
  onClick,
  isDarkTheme = true,
}: FeatureButtonProps) {
  const [pressed, setPressed] = useState(false);
  const [hovered, setHovered] = useState(false);
  const colors = getWidgetTheme(isDarkTheme ? 'dark' : 'light').colors;

  const isDisabled = disabled;

  const handleMouseDown = () => { if (!isDisabled) setPressed(true); };
  const handleMouseUp = () => setPressed(false);
  const handleMouseLeave = () => {
    setPressed(false);
    setHovered(false);
  };

  const handleClick = () => {
    if (isDisabled || !route) return;
    if (onClick) {
      onClick();
    } else {
      setPressed(true);
      setTimeout(() => {
        window.location.href = route;
      }, 150);
    }
  };

  const baseStyle: React.CSSProperties = {
    background: colors.panel,
    border: `2px solid ${hovered ? color : colors.panelBorder}`,
    borderRadius: WIDGET_BORDER_RADIUS.lg,
    padding: WIDGET_SPACING.md,
    color: colors.textPrimary,
    cursor: isDisabled ? 'not-allowed' : 'pointer',
    transition: 'all 0.2s ease',
    width: '180px',
    height: '160px',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    boxShadow: pressed
      ? '0 4px 6px -1px rgba(0, 0, 0, 0.5)'
      : hovered
        ? '0 20px 25px -5px rgba(0, 0, 0, 0.5), 0 8px 10px -6px rgba(0, 0, 0, 0.5)'
        : '0 10px 15px -3px rgba(0, 0, 0, 0.3)',
    transform: pressed ? 'translateY(2px)' : hovered ? 'translateY(-4px)' : 'translateY(0px)',
    opacity: isDisabled ? '0.5' : '1',
  };

  return (
    <button
      style={baseStyle}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseLeave}
      onMouseEnter={() => { if (!isDisabled) setHovered(true); }}
      onClick={handleClick}
      disabled={isDisabled}
      aria-disabled={isDisabled}
      title={isDisabled ? 'Disabled' : `Open ${name}`}
    >
      <div style={{ fontSize: '2.5rem', marginBottom: WIDGET_SPACING.sm }}>
        {icon}
      </div>
      <h3 style={{ margin: 0, fontSize: WIDGET_TYPOGRAPHY.heading.fontSize, fontWeight: '600', lineHeight: '1.2' }}>
        {name}
      </h3>
      <p style={{ margin: '0.25rem 0 0 0', fontSize: WIDGET_TYPOGRAPHY.caption.fontSize, color: colors.textMuted, lineHeight: '1.3' }}>
        {description}
      </p>
    </button>
  );
}
