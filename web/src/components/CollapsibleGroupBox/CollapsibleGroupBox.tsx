import { useState } from 'react';

import { getThemeColors } from '../../theme';

interface CollapsibleGroupBoxProps {
  title: string;
  icon?: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
  width?: string;
  isDarkTheme?: boolean;
}

export function CollapsibleGroupBox({ title, icon, children, defaultOpen = true, width = '50%', isDarkTheme = true }: CollapsibleGroupBoxProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  return (
    <div style={{
      background: colors.panel,
      border: `1px solid ${isOpen ? colors.panelBorderActive : colors.panelBorder}`,
      borderRadius: '0.75rem',
      marginBottom: '1rem',
      overflow: 'hidden',
      width: width,
      marginLeft: 'auto',
      marginRight: 'auto',
    }}>
      {/* Group Header - Clickable to toggle */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        style={{
          background: 'transparent',
          border: 'none',
          color: colors.textPrimary,
          width: '100%',
          padding: '0.75rem 1rem',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          cursor: 'pointer',
          textAlign: 'left',
          fontSize: '0.875rem',
          fontWeight: '600',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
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
      <div style={{
        overflow: 'hidden',
        maxHeight: isOpen ? '1000px' : 0,
        transition: 'max-height 0.3s ease',
        padding: isOpen ? '0 1rem 1rem 1rem' : 0,
      }}>
        {children}
      </div>
    </div>
  );
}
