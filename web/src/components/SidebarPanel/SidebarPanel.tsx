import { useState } from 'react';

import { getThemeColors } from '../../theme';

interface TabButtonProps {
  label: string;
  active: boolean;
  onClick: () => void;
  isDarkTheme?: boolean;
}

function TabButton({ label, active, onClick, isDarkTheme = true }: TabButtonProps) {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
  return (
    <button
      onClick={onClick}
      style={{
        flex: 1,
        padding: '0.5rem',
        background: active ? colors.panelBorderActive : 'transparent',
        color: active ? colors.bg : colors.textPrimary,
        border: 'none',
        cursor: 'pointer',
        fontSize: '0.75rem',
        fontWeight: '500',
      }}
    >
      {label}
    </button>
  );
}

interface SidebarPanelProps {
  pageContext?: string;
  isDarkTheme?: boolean;
}

export function SidebarPanel({ pageContext = 'landing', isDarkTheme = true }: SidebarPanelProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<'filter' | 'catalogue'>('filter');
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  // Context-sensitive filter items based on page context
  const isControlPage = pageContext === 'control' || pageContext === 'reference-db';
  const isInventoryPage = pageContext === 'inventory' || pageContext === 'warehouse';

  const filterItems = isControlPage
    ? [
        { id: 'all', label: 'All Environments', tier: 1 },
        { id: 'old', label: 'OLD (4.9.x)', tier: 1 },
        { id: 'live', label: 'LIVE (4.10.x)', tier: 1 },
        { id: 'ptu', label: 'PTU', tier: 1 },
        { id: 'eptu', label: 'EPTU', tier: 1 },
        { id: 'extraction', label: 'Extraction Control', tier: 1 },
      ]
    : isInventoryPage
      ? [
          { id: 'all', label: 'All Items', tier: 1 },
          { id: 'fleet', label: 'Fleet', tier: 1 },
          { id: 'inventory', label: 'Inventory', tier: 2 },
          { id: 'blueprints', label: 'Blueprints', tier: 2 },
          { id: 'extraction', label: 'Extraction', tier: 1 },
        ]
      : [
          { id: 'all', label: 'All Items', tier: 1 },
          { id: 'fleet', label: 'Fleet', tier: 1 },
          { id: 'inventory', label: 'Inventory', tier: 1 },
          { id: 'blueprints', label: 'Blueprints', tier: 1 },
          { id: 'extraction', label: 'Extraction', tier: 1 },
        ];

  const catalogueItems = isControlPage
    ? [
        { id: 'item1', label: 'Connected Game Agents', page: '/refdb/manage' },
        { id: 'item2', label: 'Extraction Job Log', page: '/refdb/log-viewer' },
        { id: 'item3', label: 'Reference Databases', page: '/refdb/manage' },
        { id: 'item4', label: 'Build Versions', page: '/refdb/manage' },
        { id: 'item5', label: 'Create Database', page: '/refdb/create' },
        { id: 'item6', label: 'Backup & Restore', page: '/refdb/backup-restore' },
        { id: 'item7', label: 'Table Viewer', page: '/refdb/table-viewer' },
        { id: 'item8', label: 'Phase Status', page: '/refdb/phase-status' },
        { id: 'item9', label: 'Job History', page: '/refdb/jobs' },
      ]
    : isInventoryPage
      ? [
          { id: 'item1', label: 'Fleet Operations Module', page: '/dev/fleet' },
          { id: 'item2', label: 'Inventory Management', page: '/dev/inventory' },
          { id: 'item3', label: 'Blueprint Designer', page: '/dev/blueprints' },
          { id: 'item4', label: 'Extraction Tools', page: '/dev/extraction' },
        ]
      : [
          { id: 'item1', label: 'Fleet Operations Module', page: '/dev/fleet' },
          { id: 'item2', label: 'Inventory Management', page: '/dev/inventory' },
          { id: 'item3', label: 'Blueprint Designer', page: '/dev/blueprints' },
          { id: 'item4', label: 'Extraction Tools', page: '/dev/extraction' },
        ];

  return (
    <div style={{
      position: 'absolute',
      top: 55,   // Below the header (48px) so it doesn't cover the Home button
      left: 3,
      zIndex: 300,
    }}>
      {/* Sidebar toggle button */}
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
          transition: 'all 0.2s ease',
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem',
          minWidth: '70px',
        }}
        onMouseEnter={(e) => {
          (e.currentTarget as HTMLElement).style.background = colors.accentHover;
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLElement).style.background = colors.accent;
        }}
      >
        {isOpen ? '✕ Close' : '☰ Menu'}
      </button>

      {/* Sidebar panel - 300px wide, positioned below the toggle button */}
      {isOpen && (
        <div style={{
          position: 'absolute',
          top: '2.75rem', // Below the toggle button (~44px)
          left: 3,
          width: '300px',
          maxHeight: 'calc(100vh - 110px)', // Below button, above footer
          background: colors.panel,
          border: `1px solid ${colors.panelBorder}`,
          borderRadius: '0.5rem',
          boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.5)',
          zIndex: 301,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}>
          {/* Header showing current context */}
          <div style={{
            padding: '0.5rem',
            background: colors.accent,
            color: colors.bg,
            fontSize: '0.75rem',
            fontWeight: '600',
            borderBottom: `1px solid ${colors.panelBorder}`,
            flexShrink: 0,
          }}>
            {isControlPage ? '🗄️ Reference DB Control' : pageContext === 'landing' ? '☰ Navigation' : '📦 Inventory & Tools'}
          </div>

          {/* Tabs */}
          <div style={{
            display: 'flex',
            borderBottom: `1px solid ${colors.panelBorder}`,
            flexShrink: 0,
          }}>
            <TabButton
              label="Filter"
              active={activeTab === 'filter'}
              onClick={() => setActiveTab('filter')}
              isDarkTheme={isDarkTheme}
            />
            <TabButton
              label="Catalogue"
              active={activeTab === 'catalogue'}
              onClick={() => setActiveTab('catalogue')}
              isDarkTheme={isDarkTheme}
            />
          </div>

          {/* Tab Content */}
          <div style={{
            flex: 1,
            overflowY: 'auto',
            padding: '0.5rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.75rem',
          }}>
            {activeTab === 'filter' ? (
              <>
                <div style={{
                  fontSize: '0.7rem',
                  color: colors.textMuted,
                  marginBottom: '0.5rem',
                }}>
                  {isControlPage
                    ? 'Game Environments & Extraction'
                    : isInventoryPage
                      ? 'Inventory/Warehouse Filter (Two-Tier)'
                      : 'Manufacturers (Flat List)'}
                </div>

                {/* Filter selection list */}
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.3rem',
                }}>
                  {filterItems.map((item) => (
                    <button
                      key={item.id}
                      onClick={() => {}}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '0.3rem 0.5rem',
                        background: 'transparent',
                        color: colors.textPrimary,
                        border: 'none',
                        borderRadius: '0.3rem',
                        cursor: 'pointer',
                        fontSize: '0.75rem',
                        textAlign: 'left',
                        width: '100%',
                      }}
                    >
                      <span>{item.label}</span>
                      <span style={{
                        fontSize: '0.6rem',
                        color: colors.accent,
                        fontWeight: 'bold',
                      }}>
                        {item.tier === 2 ? '▸' : '⬚'}
                      </span>
                    </button>
                  ))}
                </div>

                <div style={{
                  marginTop: '0.75rem',
                  paddingTop: '0.5rem',
                  borderTop: `1px solid ${colors.panelBorder}`,
                  display: 'flex',
                  gap: '0.5rem',
                }}>
                  <button
                    onClick={() => {}}
                    style={{
                      flex: 1,
                      padding: '0.3rem',
                      background: colors.panelBorder,
                      color: colors.bg,
                      border: 'none',
                      borderRadius: '0.3rem',
                      cursor: 'pointer',
                      fontSize: '0.7rem',
                      fontWeight: '600',
                    }}
                  >
                    All
                  </button>
                  <button
                    onClick={() => {}}
                    style={{
                      flex: 1,
                      padding: '0.3rem',
                      background: 'transparent',
                      color: colors.textPrimary,
                      border: `1px solid ${colors.panelBorder}`,
                      borderRadius: '0.3rem',
                      cursor: 'pointer',
                      fontSize: '0.7rem',
                    }}
                  >
                    None
                  </button>
                </div>
              </>
            ) : (
              <>
                {/* Catalogue tab: Search control */}
                <div style={{
                  marginBottom: '0.75rem',
                }}>
                  <input
                    type="text"
                    placeholder="Search catalogue..."
                    style={{
                      width: '100%',
                      padding: '0.35rem',
                      fontSize: '0.7rem',
                      background: colors.inputBg,
                      border: `1px solid ${colors.panelBorder}`,
                      color: colors.textPrimary,
                      borderRadius: '0.3rem',
                      boxSizing: 'border-box',
                    }}
                  />
                </div>

                {/* Filtered catalogue list */}
                <div style={{
                  flex: 1,
                  overflowY: 'auto',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.4rem',
                }}>
                  {catalogueItems.map((item) => (
                    <button
                      key={item.id}
                      onClick={() => { if (item.page) window.location.href = item.page; }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '0.4rem 0.5rem',
                        background: colors.bg,
                        color: colors.textPrimary,
                        border: `1px solid ${colors.panelBorder}`,
                        borderRadius: '0.3rem',
                        cursor: 'pointer',
                        fontSize: '0.75rem',
                        textAlign: 'left',
                        width: '100%',
                        transition: 'all 0.15s ease',
                      }}
                      onMouseEnter={(e) => {
                        (e.currentTarget as HTMLElement).style.background = isDarkTheme ? '#1a1a2a' : '#e0e0e0';
                        (e.currentTarget as HTMLElement).style.borderColor = colors.accent;
                      }}
                      onMouseLeave={(e) => {
                        (e.currentTarget as HTMLElement).style.background = colors.bg;
                        (e.currentTarget as HTMLElement).style.borderColor = colors.panelBorder;
                      }}
                    >
                      <span>{item.label}</span>
                      <span style={{
                        fontSize: '0.6rem',
                        color: colors.textMuted,
                      }}>
                        {item.page}
                      </span>
                    </button>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
