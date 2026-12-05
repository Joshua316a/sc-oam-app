import { getWidgetTheme, WIDGET_SPACING, WIDGET_BORDER_RADIUS } from '../theme';

interface CardProps {
  children: React.ReactNode;
  padding?: 'none' | 'sm' | 'md' | 'lg';
  elevated?: boolean;
  isDarkTheme?: boolean;
}

const PADDING_STYLES: Record<'none' | 'sm' | 'md' | 'lg', string> = {
  none: '0',
  sm: WIDGET_SPACING.sm,
  md: WIDGET_SPACING.md,
  lg: WIDGET_SPACING.lg,
};

export function Card({
  children,
  padding = 'md',
  elevated = false,
  isDarkTheme = true,
}: CardProps) {
  const colors = getWidgetTheme(isDarkTheme ? 'dark' : 'light').colors;

  return (
    <div
      style={{
        background: colors.panel,
        border: `1px solid ${colors.panelBorder}`,
        borderRadius: WIDGET_BORDER_RADIUS.lg,
        padding: PADDING_STYLES[padding],
        boxShadow: elevated
          ? '0 10px 15px -3px rgba(0, 0, 0, 0.3)'
          : 'none',
        transition: 'all 0.2s ease',
        display: 'flex',
        flexDirection: 'column',
        gap: WIDGET_SPACING.sm,
      }}
    >
      {children}
    </div>
  );
}
