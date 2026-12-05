import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getThemeColors } from '../../theme';

interface FlatSidebarItem {
  id: string;
  label: string;
  icon?: string;
  route: string;
}

interface FlatSidebarProps {
  items: FlatSidebarItem[];
  title?: string;
  isDarkTheme?: boolean;
  defaultOpen?: boolean;
}

export function FlatSidebar({
  items,
  title = 'Menu',
  isDarkTheme = true,
  defaultOpen = false,
}: FlatSidebarProps): JSX.Element {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  const textPrimary = colors.textPrimary;
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const navigate = useNavigate();

  return (
    <div
      style={{
        position: 'absolute',
        top: '55px', // Just below Header
        left: '3px',
        zIndex: 400,
        display: 'flex',
        flexDirection: 'column',
        gap: '0.25rem',
      }}
    >
      {/* Toggle button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        style={{
          background: colors.accent,
          color: colors.bg,
          border: 'none',
          borderRadius: '0.5rem',
          padding: '0.5rem 1rem',
          fontWeight: '600',
          fontSize: '0.875rem',
          cursor: 'pointer',
          boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.5)',
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem',
          minWidth: '90px',
        }}
      >
        {isOpen ? '✕ Close' : '☰ Menu'}
      </button>

      {/* Menu items - float above page content */}
      {isOpen && (
        <div
          style={{
            position: 'absolute',
            top: '3rem', // Below the toggle button
            left: '3px',
            width: '220px',
            background: colors.bg,
            border: `1px solid ${colors.panelBorder}`,
            borderRadius: '0.75rem',
            boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.5)',
            zIndex: 401,
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          {/* Sidebar title */}
          <div style={{
            padding: '0.5rem',
            background: colors.accent,
            color: colors.bg,
            fontSize: '0.75rem',
            fontWeight: '600',
            borderBottom: `1px solid ${colors.panelBorder}`,
            flexShrink: 0,
          }}>
            {title}
          </div>

          {/* Menu items */}
          {items.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                setIsOpen(false);
                navigate(item.route);
              }}
              style={{
                width: '100%',
                padding: '0.6rem 1rem',
                background: 'transparent',
                color: textPrimary,
                border: 'none',
                borderRadius: '0',
                textAlign: 'left',
                cursor: 'pointer',
                fontSize: '0.875rem',
                fontWeight: '500',
                textDecoration: 'none',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem',
                transition: 'all 0.2s ease',
              }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLElement).style.background = colors.accent;
                (e.currentTarget as HTMLElement).style.color = colors.bg;
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLElement).style.background = 'transparent';
                (e.currentTarget as HTMLElement).style.color = textPrimary;
              }}
            >
              {item.icon && (
                <span style={{ fontSize: '1.1rem', minWidth: '1.5rem' }}>
                  {item.icon}
                </span>
              )}
              <span style={{ flex: 1 }}>{item.label}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
