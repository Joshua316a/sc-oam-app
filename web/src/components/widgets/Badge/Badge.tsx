import { getWidgetTheme, WIDGET_SPACING, WIDGET_BORDER_RADIUS, WIDGET_TYPOGRAPHY } from '../theme';

export type BadgeVariant = 'success' | 'error' | 'warning' | 'pending' | 'muted';

interface BadgeProps {
  children: React.ReactNode;
  variant?: BadgeVariant;
  isDarkTheme?: boolean;
}

const VARIANT_STYLES: Record<BadgeVariant, (colors: any) => React.CSSProperties> = {
  success: (colors) => ({
    background: colors.success + '22',
    color: colors.success,
    border: `1px solid ${colors.success}55`,
  }),
  error: (colors) => ({
    background: colors.error + '22',
    color: colors.error,
    border: `1px solid ${colors.error}55`,
  }),
  warning: (colors) => ({
    background: colors.warning + '22',
    color: colors.warning,
    border: `1px solid ${colors.warning}55`,
  }),
  pending: (colors) => ({
    background: colors.pending + '22',
    color: colors.pending,
    border: `1px solid ${colors.pending}55`,
  }),
  muted: (colors) => ({
    background: colors.panel,
    color: colors.textMuted,
    border: `1px solid ${colors.panelBorder}`,
  }),
};

export function Badge({
  children,
  variant = 'muted',
  isDarkTheme = true,
}: BadgeProps) {
  const colors = getWidgetTheme(isDarkTheme ? 'dark' : 'light').colors;
  const variantStyle = VARIANT_STYLES[variant](colors);

  return (
    <span
      style={{
        ...variantStyle,
        padding: `${WIDGET_SPACING.xs} ${WIDGET_SPACING.sm}`,
        borderRadius: WIDGET_BORDER_RADIUS.full,
        fontSize: WIDGET_TYPOGRAPHY.caption.fontSize,
        fontWeight: WIDGET_TYPOGRAPHY.caption.fontWeight,
        display: 'inline-block',
        whiteSpace: 'nowrap',
      }}
    >
      {children}
    </span>
  );
}
