import { getThemeColors } from '../../theme';

// Button dimensions
const BUTTON_WIDTH = 170;
const BUTTON_HEIGHT = 160;

export const KNOWLEDGE_BASE_ITEMS = [
  { id: 'career-guide', name: 'Career Guide', description: 'Career paths and progression info', icon: '📖', route: '/dev/career-guide' },
  { id: 'game-lore', name: 'Game Lore', description: 'Star Citizen universe lore and history', icon: '📜', route: '/dev/game-lore' },
  { id: 'item-database', name: 'Item Database', description: 'Searchable items and equipment reference', icon: '🔍', route: '/dev/item-database' },
  { id: 'vehicle-database', name: 'Vehicle Database', description: 'Spacecraft and ground vehicle specs', icon: '🚁', route: '/dev/vehicle-database' },
];

export function KnowledgeBaseCards({ isDarkTheme = true }: { isDarkTheme?: boolean }) {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', justifyContent: 'center' }}>
      {KNOWLEDGE_BASE_ITEMS.map((item) => (
        <button
          key={item.id}
          onClick={() => { if (item.route) window.location.href = item.route; }}
          style={{
            background: colors.panel,
            border: `1px solid ${colors.panelBorder}`,
            borderRadius: '0.5rem',
            padding: '1rem',
            width: BUTTON_WIDTH,
            height: BUTTON_HEIGHT,
            cursor: 'pointer',
            flex: 1,
            minWidth: '150px',
            maxWidth: '200px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            textAlign: 'center',
            color: colors.textPrimary,
            transition: 'all 0.2s ease',
          }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLElement).style.background = isDarkTheme ? '#1a1a2a' : '#e0e0e0';
            (e.currentTarget as HTMLElement).style.borderColor = colors.accent;
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLElement).style.background = colors.panel;
            (e.currentTarget as HTMLElement).style.borderColor = colors.panelBorder;
          }}
        >
          <span style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>{item.icon}</span>
          <h3 style={{ margin: '0.25rem 0', fontSize: '0.9rem', fontWeight: '600' }}>{item.name}</h3>
          <p style={{ margin: 0, fontSize: '0.7rem', color: colors.textMuted, lineHeight: '1.3' }}>{item.description}</p>
        </button>
      ))}
    </div>
  );
}
