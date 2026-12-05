import { useState, useEffect } from 'react';

// Theme colors
const PANEL_BG = '#12121a';
const PANEL_BORDER = '#2a2a3a';
const PANEL_HOVER_BORDER = '#ff6b2c';
const TEXT_PRIMARY = '#e0e0e8';
const TEXT_MUTED = '#7a7a8a';
const DISABLED_OPACITY = '0.5';

// Feature definitions matching the API
// 2 public (always enabled), 2 admin-only (greyed out if not logged in)
const PUBLIC_FEATURES = [
  { id: 'fleet', name: 'Fleet', description: 'Operations endpoint for Fleet', route: '/dev/fleet', icon: '🚢', color: '#ff6b2c' },
  { id: 'inventory', name: 'Inventory', description: 'Operations endpoint for Inventory', route: '/dev/inventory', icon: '📦', color: '#00d4aa' },
];

const ADMIN_FEATURES = [
  { id: 'blueprints', name: 'Blueprints', description: 'Operations endpoint for Blueprints', route: '/dev/blueprints', icon: '📐', color: '#8b5cf6' },
  { id: 'extraction', name: 'Extraction', description: 'Operations endpoint for Extraction', route: '/dev/extraction', icon: '⛏️', color: '#fbbf24' },
];

interface FeatureButtonProps {
  id: string;
  name: string;
  description: string;
  route: string;
  icon: string;
  color: string;
  isAdmin: boolean;
  isPublic: boolean;
}

export function FeatureButton({ id, name, description, route, icon, color, isAdmin, isPublic }: FeatureButtonProps) {
  const [pressed, setPressed] = useState(false);
  const [hovered, setHovered] = useState(false);

  const isDisabled = !isAdmin && !isPublic;

  const handleMouseDown = () => { if (!isDisabled) setPressed(true); };
  const handleMouseUp = () => setPressed(false);
  const handleMouseLeave = () => {
    setPressed(false);
    setHovered(false);
  };

  const handleClick = () => {
    if (isDisabled || !route) return;
    setPressed(true);
    // Show depressed state briefly before navigating
    setTimeout(() => {
      window.location.href = route;
    }, 150);
  };

  const getButtonStyle = () => {
    const base: React.CSSProperties = {
      background: PANEL_BG,
      border: `2px solid ${hovered ? PANEL_HOVER_BORDER : PANEL_BORDER}`,
      borderRadius: '1rem',
      padding: '1rem',
      color: TEXT_PRIMARY,
      cursor: isDisabled ? 'not-allowed' : 'pointer',
      transition: 'all 0.2s ease',
      width: '180px',
      height: '160px',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      boxShadow: pressed
        ? '0 4px 6px -1px rgba(0, 0, 0, 0.5)'          // depressed
        : hovered
          ? '0 20px 25px -5px rgba(0, 0, 0, 0.5), 0 8px 10px -6px rgba(0, 0, 0, 0.5)'  // raised
          : '0 10px 15px -3px rgba(0, 0, 0, 0.3)',          // normal
      transform: pressed ? 'translateY(2px)' : hovered ? 'translateY(-4px)' : 'translateY(0px)',
      opacity: isDisabled ? DISABLED_OPACITY : '1',
      filter: isDisabled ? 'grayscale(100%)' : 'none',
    };
    return base;
  };

  return (
    <button
      style={getButtonStyle()}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseLeave}
      onMouseEnter={() => { if (!isDisabled) setHovered(true); }}
      onClick={handleClick}
      disabled={isDisabled}
      aria-disabled={isDisabled}
      title={isDisabled ? 'Log in as Admin to enable' : `Open ${name}`}
    >
      <div style={{ fontSize: '2.5rem', marginBottom: '0.75rem', filter: isDisabled ? 'grayscale(100%)' : 'none' }}>
        {icon}
      </div>
      <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: '600', lineHeight: '1.2', filter: isDisabled ? 'grayscale(100%)' : 'none' }}>
        {name}
      </h3>
      <p style={{ margin: '0.25rem 0 0 0', fontSize: '0.7rem', color: TEXT_MUTED, lineHeight: '1.3', filter: isDisabled ? 'grayscale(100%)' : 'none' }}>
        {description}
      </p>
      {!isAdmin && !isPublic && (
        <span style={{ marginTop: '0.5rem', fontSize: '0.65rem', color: '#ff6b2c', fontWeight: '500' }}>
          ADMIN
        </span>
      )}
    </button>
  );
}

export function ButtonGrid() {
  const [isAdmin, setIsAdmin] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const apiBase = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api';
        const response = await fetch(`${apiBase}/auth/status`);
        const data = await response.json();
        setIsAdmin(data.tiers?.local_admin?.active === true);
      } catch (err) {
        setIsAdmin(false);
      } finally {
        setLoading(false);
      }
    };
    checkAuth();
  }, []);

  if (loading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '160px', color: TEXT_MUTED }}>
        Loading controls...
      </div>
    );
  }

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
      gap: '1rem',
      justifyContent: 'center',
      maxWidth: '900px',
      padding: '0 1rem',
    }}>
      {PUBLIC_FEATURES.map((feature) => (
        <FeatureButton key={feature.id} {...feature} isAdmin={isAdmin} isPublic={true} />
      ))}
      {ADMIN_FEATURES.map((feature) => (
        <FeatureButton key={feature.id} {...feature} isAdmin={isAdmin} isPublic={false} />
      ))}
    </div>
  );
}
