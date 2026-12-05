import LogoCanvas from '../LogoCanvas/LogoCanvas';
import { SidebarPanel } from '../SidebarPanel/SidebarPanel';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import { AssetManagementCards } from './AssetManagementCards';
import { NavigationCareerCards } from './NavigationCareerCards';
import { SupportToolsCards } from './SupportToolsCards';
import { OrganisationToolsCards } from './OrganisationToolsCards';
import { KnowledgeBaseCards } from './KnowledgeBaseCards';

import { getThemeColors } from '../../theme';

interface MainCanvasProps {
  featureData?: any;
  isDarkTheme?: boolean;
}

// Button dimensions - identical for ALL cards/buttons
const BUTTON_WIDTH = 170;
const BUTTON_HEIGHT = 160;

export function MainCanvas({ featureData, isDarkTheme = true }: MainCanvasProps) {
  const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');

  return (
    <>
      {/* Sidebar panel - floats above the canvas, fixed in viewport (does not scroll with canvas) */}
      <SidebarPanel isDarkTheme={isDarkTheme} />

      <main
        className="main-canvas flex flex-col items-center"
        style={{
          position: 'absolute',
          backgroundColor: colors.bg,
          color: colors.textPrimary,
          top: '48px',
          left: 0,
          right: 0,
          bottom: '48px',
          margin: 0,
          padding: 0,
          overflowY: 'auto',
          overflowX: 'hidden',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >

        {/* Branding: 3D rotating silver coin */}
      <div className="branding-section flex flex-col items-center justify-center gap-6 py-12"
           style={{ width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', paddingTop: '3rem', paddingBottom: '3rem' }}>
        <video
      src="/assets/logo_animation.mp4"
      autoPlay
      muted
      loop
    />
        {/* System & Planet Name Overlay */}
        <div style={{
          background: isDarkTheme ? 'rgba(0, 0, 0, 0.6)' : 'rgba(255, 255, 255, 0.6)',
          border: `1px solid ${colors.accent}`,
          borderRadius: '0.5rem',
          padding: '1rem 1.5rem',
          marginTop: '1rem',
          backdropFilter: 'blur(4px)',
          boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.5)',
        }}>
          <h2 style={{
            margin: 0,
            color: colors.textPrimary,
            fontSize: '1.5rem',
            fontWeight: '700',
            letterSpacing: '0.1rem',
            textAlign: 'center',
          }}>
            System: NYX
          </h2>
          <p style={{
            margin: '0.25rem 0 0 0',
            color: colors.accent,
            fontSize: '1.125rem',
            fontWeight: '500',
            textAlign: 'center',
          }}>
            Planet: Nyx I
          </p>
        </div>
      </div>

      {/* Collapsible Group Boxes - All with equal width */}
      <div style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '1rem',
        width: '100%',
        padding: '0 1rem',
        boxSizing: 'border-box',
      }}>
        {/* Group 1: Asset Management */}
        <CollapsibleGroupBox title="Asset Management" icon="📦" width="80%" isDarkTheme={isDarkTheme}>
          <AssetManagementCards isDarkTheme={isDarkTheme} />
        </CollapsibleGroupBox>

        {/* Group 2: Navigation & Career Tools */}
        <CollapsibleGroupBox title="Navigation & Career Tools" icon="🌌" width="80%" isDarkTheme={isDarkTheme}>
          <NavigationCareerCards isDarkTheme={isDarkTheme} />
        </CollapsibleGroupBox>

        {/* Group 3: Support Tools */}
        <CollapsibleGroupBox title="Support Tools" icon="🛠️" width="80%" isDarkTheme={isDarkTheme}>
          <SupportToolsCards isDarkTheme={isDarkTheme} />
        </CollapsibleGroupBox>

        {/* Group 4: Organisation Tools */}
        <CollapsibleGroupBox title="Organisation Tools" icon="🏢" width="80%" isDarkTheme={isDarkTheme}>
          <OrganisationToolsCards isDarkTheme={isDarkTheme} />
        </CollapsibleGroupBox>

        {/* Group 5: Knowledge Base */}
        <CollapsibleGroupBox title="Knowledge Base" icon="📖" width="80%" isDarkTheme={isDarkTheme}>
          <KnowledgeBaseCards isDarkTheme={isDarkTheme} />
        </CollapsibleGroupBox>
      </div>
      </main>
    </>
  );
}