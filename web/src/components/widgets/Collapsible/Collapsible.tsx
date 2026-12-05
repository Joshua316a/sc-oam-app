import { useState } from 'react';
import { getWidgetTheme, WIDGET_SPACING, WIDGET_BORDER_RADIUS, WIDGET_TYPOGRAPHY } from '../theme';

interface CollapsibleProps {
  title: string;
  icon?: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
  width?: string;
  isDarkTheme?: boolean;
}

export function Collapsible({
  title,
  icon,
  children,
  defaultOpen = true,
  width = '50%',
  isDarkTheme = true,
}: CollapsibleProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const colors = getWidgetTheme(isDarkTheme ? 'dark' : 'light').colors;

  return (
    <div
      style={{
        background: colors.panel,
        border: `1px solid ${isOpen ? colors.panelBorderActive : colors.panelBorder}`,
        borderRadius: WIDGET_BORDER_RADIUS.lg,
        marginBottom: WIDGET_SPACING.md,
        overflow: 'hidden',
        width: width,
        marginLeft: 'auto',
        marginRight: 'auto',
      }}
    >
      {/* Group Header - Clickable to toggle */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        style={{
          background: 'transparent',
          border: 'none',
          color: colors.textPrimary,
          width: '100%',
          padding: `${WIDGET_SPACING.sm} ${WIDGET_SPACING.md}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          cursor: 'pointer',
          textAlign: 'left',
          ...WIDGET_TYPOGRAPHY.heading,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: WIDGET_SPACING.sm }}>
          {icon && <span style={{ fontSize: '1.25rem' }}>{icon}</span>}
          <span>{title}</span>
        </div>
        <span style={{
          fontSize: '1rem',
          transition: 'transform 0.2s ease',
          transform: isOpen ? 'rotate(0deg)' : 'rotate(-90deg)',
          color: colors.textMuted,
        }}>
          ▼
        </span>
      </button>

      {/* Content Area - Collapsible */}
      <div
        style={{
          overflow: 'hidden',
          maxHeight: isOpen ? '1000px' : 0,
          transition: 'max-height 0.3s ease',
          padding: isOpen ? `0 ${WIDGET_SPACING.md} ${WIDGET_SPACING.md} ${WIDGET_SPACING.md}` : 0,
        }}
      >
        {children}
      </div>
    </div>
  );
}
