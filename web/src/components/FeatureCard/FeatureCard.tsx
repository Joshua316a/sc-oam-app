import { Feature } from '../../types';

// Theme colors for cards
const CARD_BG = '#12121a';
const CARD_BORDER = '#2a2a3a';

export function FeatureCard({ feature }: { feature: Feature }) {
  return (
    <div
      className="group border border-border rounded-lg p-4 bg-card cursor-pointer"
      style={{
        background: CARD_BG,
        border: `1px solid ${CARD_BORDER}`,
        borderRadius: '0.75rem',
        padding: '1rem',
        height: '200px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'flex-start',
        gap: '0.5rem',
        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.3)',
        transition: 'all 0.2s ease',
      }}
      onMouseEnter={(e) => {
        const el = e.currentTarget;
        el.style.boxShadow = '0 8px 12px -1px rgba(0, 0, 0, 0.4)';
        el.style.transform = 'translateY(-2px)';
      }}
      onMouseLeave={(e) => {
        const el = e.currentTarget;
        el.style.boxShadow = '0 4px 6px -1px rgba(0, 0, 0, 0.3)';
        el.style.transform = 'translateY(0px)';
      }}
      onClick={() => {
        if (feature.route) window.location.href = feature.route;
      }}
    >
      <span className="icon" style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>
        {feature.icon}
      </span>
      <h3 className="font-medium text-card-foreground" style={{ margin: 0, fontSize: '1.125rem' }}>
        {feature.name}
      </h3>
      <p className="text-sm text-muted-foreground" style={{ margin: 0, fontSize: '0.875rem', lineHeight: '1.4' }}>
        {feature.description}
      </p>
    </div>
  );
}
