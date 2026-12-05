# OAM Widget Library Design

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Proposed  
**Applies to:** `web/src/components/widgets/`

---

## 1. Overview

OAM currently has **no shared widget library**. UI components are scattered across `web/src/components/` and `web/src/components/Layout/` with duplicated inline styles, independent color constants, and no consistent design system. This document proposes a widget library under `web/src/components/widgets/` that provides reusable, theme-aware primitives.

---

## 2. Goals

| Goal | Rationale |
|------|-----------|
| **Single source of truth for styles** | Eliminate duplicated color constants, border styles, hover effects across components |
| **Theme-aware components** | All widgets read from `theme.ts` (`getThemeColors`) — no hardcoded hex values |
| **Composable primitives** | Small, focused widgets that compose into larger UI surfaces |
| **Consistent API surface** | Shared prop conventions (theme, disabled, loading, variant, size) |
| **Backward compatible** | Existing components continue working; new widgets are opt-in |

---

## 3. Directory Structure

```
web/src/components/widgets/
├── index.ts              # Barrel exports
├── theme.ts              # Widget-specific theme extensions (spacing, typography, border-radius)
├── Button/               # Base button with variants (primary, secondary, ghost, danger)
│   ├── Button.tsx
│   └── index.ts
├── Card/                 # Generic card container
│   ├── Card.tsx
│   └── index.ts
├── Collapsible/          # CollapsibleGroupBox extracted as a widget
│   ├── Collapsible.tsx
│   └── index.ts
├── Spinner/              # Loading indicator
│   ├── Spinner.tsx
│   └── index.ts
├── Badge/                # Status badge
│   ├── Badge.tsx
│   └── index.ts
├── Input/                # Form input
│   ├── Input.tsx
│   └── index.ts
├── Table/                # Data table with sorting/pagination
│   ├── Table.tsx
│   └── index.ts
├── Modal/                # Modal dialog
│   ├── Modal.tsx
│   └── index.ts
└── FeatureButton/        # Feature action button (extracted from ButtonGrid)
    ├── FeatureButton.tsx
    └── index.ts
```

---

## 4. Theme Extension

`web/src/components/widgets/theme.ts` extends the existing `theme.ts` with widget-specific design tokens:

```typescript
import { DARK_THEME, LIGHT_THEME, getThemeColors } from '../../theme';

export const WIDGET_SPACING = {
  xs: '0.25rem',
  sm: '0.5rem',
  md: '1rem',
  lg: '1.5rem',
  xl: '2rem',
};

export const WIDGET_BORDER_RADIUS = {
  sm: '0.375rem',
  md: '0.5rem',
  lg: '0.75rem',
  full: '9999px',
};

export const WIDGET_TYPOGRAPHY = {
  caption: { fontSize: '0.65rem', fontWeight: '500' },
  body: { fontSize: '0.875rem', fontWeight: '400' },
  heading: { fontSize: '1rem', fontWeight: '600' },
  label: { fontSize: '0.75rem', fontWeight: '600' },
};

export interface WidgetTheme {
  colors: ReturnType<typeof getThemeColors>;
  spacing: typeof WIDGET_SPACING;
  borderRadius: typeof WIDGET_BORDER_RADIUS;
  typography: typeof WIDGET_TYPOGRAPHY;
}

export function getWidgetTheme(theme: 'dark' | 'light'): WidgetTheme {
  return {
    colors: getThemeColors(theme),
    spacing: WIDGET_SPACING,
    borderRadius: WIDGET_BORDER_RADIUS,
    typography: WIDGET_TYPOGRAPHY,
  };
}
```

---

## 5. Widget Specifications

### 5.1 Button

**File:** `widgets/Button/Button.tsx`

Base button with variants: `primary`, `secondary`, `ghost`, `danger`.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `React.ReactNode` | — | Button content |
| `variant` | `'primary' \| 'secondary' \| 'ghost' \| 'danger'` | `'primary'` | Visual style |
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | Padding scale |
| `disabled` | `boolean` | `false` | Disabled state |
| `loading` | `boolean` | `false` | Shows spinner, disables click |
| `onClick` | `() => void` | — | Click handler |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

**Design tokens:**
- Primary: accent background, textPrimary text
- Secondary: panel background, textPrimary text, panelBorder border
- Ghost: transparent background, textPrimary text, no border
- Danger: error background, white text

---

### 5.2 Card

**File:** `widgets/Card/Card.tsx`

Generic container with consistent border, padding, and shadow.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `React.ReactNode` | — | Card content |
| `padding` | `'none' \| 'sm' \| 'md' \| 'lg'` | `'md'` | Internal padding |
| `elevated` | `boolean` | `false` | Adds shadow |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

---

### 5.3 Collapsible

**File:** `widgets/Collapsible/Collapsible.tsx`

Extracted from `CollapsibleGroupBox.tsx`. Collapsible container with toggle header.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `title` | `string` | — | Header title |
| `icon` | `string` | — | Optional emoji/icon |
| `children` | `React.ReactNode` | — | Content |
| `defaultOpen` | `boolean` | `true` | Initial state |
| `width` | `string` | `'50%'` | Container width |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

---

### 5.4 Spinner

**File:** `widgets/Spinner/Spinner.tsx`

Loading indicator using Bootstrap spinner classes.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | Spinner size |
| `text` | `string` | `'Loading...'` | Visually hidden text |

---

### 5.5 Badge

**File:** `widgets/Badge/Badge.tsx`

Status indicator pill.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `React.ReactNode` | — | Badge content |
| `variant` | `'success' \| 'error' \| 'warning' \| 'pending' \| 'muted'` | `'muted'` | Color variant |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

---

### 5.6 FeatureButton

**File:** `widgets/FeatureButton/FeatureButton.tsx`

Extracted from `ButtonGrid.tsx`. Clickable feature action button with icon, name, description.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `id` | `string` | — | Feature identifier |
| `name` | `string` | — | Display name |
| `description` | `string` | — | Description text |
| `route` | `string` | — | Navigation target |
| `icon` | `string` | — | Emoji icon |
| `color` | `string` | — | Accent color |
| `disabled` | `boolean` | `false` | Disabled state |
| `onClick` | `() => void` | — | Click handler |

---

### 5.7 Table

**File:** `widgets/Table/Table.tsx`

Data table with sorting, pagination, and row selection. Used by the Table Viewer.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `columns` | `Column[]` | — | Column definitions |
| `data` | `any[]` | — | Row data |
| `pageSize` | `number` | `50` | Rows per page |
| `onSort` | `(col: string) => void` | — | Sort handler |
| `onPageChange` | `(page: number) => void` | — | Page change handler |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

---

### 5.8 Modal

**File:** `widgets/Modal/Modal.tsx`

Overlay dialog for confirmations, forms, and detailed views.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `isOpen` | `boolean` | — | Modal visibility |
| `onClose` | `() => void` | — | Close handler |
| `title` | `string` | — | Modal title |
| `children` | `React.ReactNode` | — | Modal content |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

---

### 5.9 Input

**File:** `widgets/Input/Input.tsx`

Styled form input with label, error state, and helper text.

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `label` | `string` | — | Input label |
| `value` | `string` | — | Controlled value |
| `onChange` | `(e) => void` | — | Change handler |
| `type` | `string` | `'text'` | Input type |
| `error` | `string` | — | Error message |
| `helperText` | `string` | — | Helper text |
| `disabled` | `boolean` | `false` | Disabled state |
| `isDarkTheme` | `boolean` | `true` | Theme mode |

---

## 6. Migration Path

### Phase 1: Create Widget Library (no breaking changes)

1. Create `web/src/components/widgets/` directory
2. Extract `CollapsibleGroupBox` → `widgets/Collapsible/Collapsible.tsx`
3. Extract `Spinner` → `widgets/Spinner/Spinner.tsx`
4. Extract `FeatureButton` → `widgets/FeatureButton/FeatureButton.tsx`
5. Create `widgets/index.ts` barrel exports
6. Existing components continue using their local copies

### Phase 2: Adopt Widgets in Layout Components

1. Update `RefDbManageControl.tsx` to use `widgets/Collapsible` instead of inline `CollapsibleGroupBox`
2. Update `ReferenceDbControl.tsx` to use `widgets/Collapsible`
3. Update `ButtonGrid.tsx` to use `widgets/FeatureButton` and `widgets/Button`

### Phase 3: Remove Duplicates

1. Remove inline color constants from components that now use widgets
2. Remove `CollapsibleGroupBox.tsx` if fully replaced
3. Remove `Spinner.tsx` if fully replaced

---

## 7. Usage Examples

### Basic Button

```tsx
import { Button } from '@/components/widgets';

<Button variant="primary" onClick={handleClick} loading={isLoading}>
  Extract Database
</Button>
```

### Collapsible Section

```tsx
import { Collapsible } from '@/components/widgets';

<Collapsible title="Database Management" icon="📂" width="95%">
  <SomeContent />
</Collapsible>
```

### Feature Button Grid

```tsx
import { FeatureButton } from '@/components/widgets';

<div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '1rem' }}>
  <FeatureButton
    id="fleet"
    name="Fleet"
    description="Operations endpoint for Fleet"
    route="/dev/fleet"
    icon="🚢"
    color="#ff6b2c"
    onClick={handleClick}
  />
</div>
```

---

## 8. Design Principles

| Principle | Guideline |
|-----------|-----------|
| **Theme-first** | All colors from `theme.ts`; no hardcoded hex in widgets |
| **Props over CSS** | Behavior and appearance controlled via props, not CSS classes |
| **Composition** | Widgets compose; they don't inherit from each other |
| **Accessibility** | `aria-*` attributes, keyboard navigation, disabled states |
| **TypeScript** | All props typed; no `any` in widget interfaces |

---

## 9. Files to Create

| File | Purpose |
|------|---------|
| `web/src/components/widgets/theme.ts` | Design tokens (spacing, border-radius, typography) |
| `web/src/components/widgets/index.ts` | Barrel exports |
| `web/src/components/widgets/Button/Button.tsx` | Base button component |
| `web/src/components/widgets/Button/index.ts` | Button export |
| `web/src/components/widgets/Card/Card.tsx` | Card container |
| `web/src/components/widgets/Card/index.ts` | Card export |
| `web/src/components/widgets/Collapsible/Collapsible.tsx` | Collapsible container |
| `web/src/components/widgets/Collapsible/index.ts` | Collapsible export |
| `web/src/components/widgets/Spinner/Spinner.tsx` | Loading indicator |
| `web/src/components/widgets/Spinner/index.ts` | Spinner export |
| `web/src/components/widgets/Badge/Badge.tsx` | Status badge |
| `web/src/components/widgets/Badge/index.ts` | Badge export |
| `web/src/components/widgets/FeatureButton/FeatureButton.tsx` | Feature action button |
| `web/src/components/widgets/FeatureButton/index.ts` | FeatureButton export |
| `web/src/components/widgets/Table/Table.tsx` | Data table |
| `web/src/components/widgets/Table/index.ts` | Table export |
| `web/src/components/widgets/Modal/Modal.tsx` | Modal dialog |
| `web/src/components/widgets/Modal/index.ts` | Modal export |
| `web/src/components/widgets/Input/Input.tsx` | Form input |
| `web/src/components/widgets/Input/index.ts` | Input export |
| `docs/frontend/widget-library-design.md` | This document |
