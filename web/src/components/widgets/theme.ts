// Widget design tokens extending the shared theme
import { DARK_THEME, LIGHT_THEME, getThemeColors } from '../../theme';

export type Theme = 'dark' | 'light';

export const WIDGET_SPACING = {
  xs: '0.25rem',
  sm: '0.5rem',
  md: '1rem',
  lg: '1.5rem',
  xl: '2rem',
} as const;

export const WIDGET_BORDER_RADIUS = {
  sm: '0.375rem',
  md: '0.5rem',
  lg: '0.75rem',
  full: '9999px',
} as const;

export const WIDGET_TYPOGRAPHY = {
  caption: { fontSize: '0.65rem', fontWeight: '500' as const },
  body: { fontSize: '0.875rem', fontWeight: '400' as const },
  heading: { fontSize: '1rem', fontWeight: '600' as const },
  label: { fontSize: '0.75rem', fontWeight: '600' as const },
} as const;

export interface WidgetTheme {
  colors: ReturnType<typeof getThemeColors>;
  spacing: typeof WIDGET_SPACING;
  borderRadius: typeof WIDGET_BORDER_RADIUS;
  typography: typeof WIDGET_TYPOGRAPHY;
}

export function getWidgetTheme(theme: Theme): WidgetTheme {
  return {
    colors: getThemeColors(theme),
    spacing: WIDGET_SPACING,
    borderRadius: WIDGET_BORDER_RADIUS,
    typography: WIDGET_TYPOGRAPHY,
  };
}
