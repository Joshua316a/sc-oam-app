# sc-oam-app Layout & Presentation Addendum

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app — Org Asset Manager Frontend  
**Status:** Complete  
**Companion Documents:** `UI_STYLE_GUIDE.md`, `UI_DESIGN_AND_IMPLEMENTATION.md`, `UI_WIDGET_DESIGN_SYSTEM.md`, `widget-library-design.md`

---

## Table of Contents

1. [Responsive Breakpoints](#responsive-breakpoints)
2. [Design Tokens](#design-tokens)
3. [Z-Index Scale](#z-index-scale)
4. [Layout Composition Rules](#layout-composition-rules)
5. [Migration & Adoption](#migration--adoption)

---

## 1. Responsive Breakpoints

OAM currently targets desktop layouts with fixed pixel dimensions. This section defines responsive breakpoints for future mobile/tablet support while preserving the existing desktop-first layout.

### Breakpoint Scale

| Breakpoint | Min Width | Max Width | Target Device | Layout Behavior |
|------------|-----------|-----------|---------------|-----------------|
| `xs` | 0px | 599px | Mobile phones | Single column, stacked elements, reduced padding |
| `sm` | 600px | 899px | Small tablets | Two-column grids, condensed sidebars |
| `md` | 900px | 1199px | Tablets, small laptops | Near-desktop, adjusted max-widths |
| `lg` | 1200px+ | — | Desktops, large screens | Full desktop layout (current default) |

### CSS Custom Properties for Breakpoints

```css
/* web/src/components/widgets/breakpoints.css */
:root {
  --breakpoint-xs: 0px;
  --breakpoint-sm: 600px;
  --breakpoint-md: 900px;
  --breakpoint-lg: 1200px;
}

@media (max-width: 599px) {
  /* Mobile-specific overrides */
}

@media (min-width: 600px) and (max-width: 899px) {
  /* Small tablet overrides */
}

@media (min-width: 900px) and (max-width: 1199px) {
  /* Tablet overrides */
}

@media (min-width: 1200px) {
  /* Desktop — current default layout */
}
```

### Component-Specific Responsive Rules

| Component | Desktop (lg) | Tablet (md) | Small Tablet (sm) | Mobile (xs) |
|-----------|-------------|-------------|-------------------|-------------|
| **Header** | Fixed, 48px, three-area flex | Fixed, 48px, three-area flex | Fixed, 40px, stacked areas | Fixed, 40px, stacked, smaller fonts |
| **Main Canvas** | `top: 48px; bottom: 24px` | `top: 48px; bottom: 24px` | `top: 40px; bottom: 20px` | `top: 40px; bottom: 20px` |
| **Footer** | Fixed, 24px | Fixed, 24px | Fixed, 20px | Fixed, 20px |
| **Feature Grid** | `repeat(auto-fill, minmax(240px, 1fr))`, max 280px | `repeat(auto-fill, minmax(200px, 1fr))`, max 240px | `repeat(auto-fill, minmax(160px, 1fr))`, max 200px | `1fr` single column, max 180px |
| **Button Grid** | `repeat(auto-fill, minmax(180px, 1fr))`, max 900px | `repeat(auto-fill, minmax(160px, 1fr))`, max 720px | `repeat(auto-fill, minmax(140px, 1fr))`, max 560px | `1fr` single column, max 320px |
| **Sidebar Panel** | 300px wide, absolute | 280px wide, absolute | 260px wide, absolute | 100% width, bottom sheet overlay |
| **Logo Coin** | 357px container | 320px container | 280px container | 240px container |
| **Collapsible Group Box** | Fixed width (e.g., 420px) | `width: 90%` | `width: 95%` | `width: 100%` |
| **Feature Button** | 180 × 160px | 160 × 140px | 140 × 120px | 120 × 100px |

### Responsive Implementation Pattern

```tsx
// Example: Responsive grid container using breakpoints
<div
  style={{
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))',
    gap: '1rem',
    maxWidth: '280px',
    // Mobile: single column
    '@media (max-width: 599px)': {
      gridTemplateColumns: '1fr',
      maxWidth: '180px',
    },
  }}
>
  {children}
</div>
```

---

## 2. Design Tokens

Design tokens are the single source of truth for visual design decisions. OAM currently defines colors in `web/src/theme.ts`. This section extends tokens to spacing, typography, border-radius, shadows, and z-index as CSS custom properties.

### Token File: `web/src/components/widgets/tokens.css`

```css
/* web/src/components/widgets/tokens.css */
:root {
  /* ── Color Tokens (Dark Theme Default) ── */
  --token-color-bg: #0a0a0f;
  --token-color-panel: #12121a;
  --token-color-panel-border: #2a2a3a;
  --token-color-panel-border-active: #ff6b2c;
  --token-color-input-bg: #0a0a0f;
  --token-color-accent: #ff6b2c;
  --token-color-accent-hover: #e85c1f;
  --token-color-text-primary: #e0e0e8;
  --token-color-text-secondary: #7a7a8a;
  --token-color-text-muted: #7a7a8a;
  --token-color-success: #4caf50;
  --token-color-error: #dc2626;
  --token-color-warning: #ff9800;
  --token-color-pending: #2196f3;

  /* ── Spacing Tokens ── */
  --token-space-xs: 0.25rem;
  --token-space-sm: 0.5rem;
  --token-space-md: 1rem;
  --token-space-lg: 1.5rem;
  --token-space-xl: 2rem;

  /* ── Border Radius Tokens ── */
  --token-radius-sm: 0.375rem;
  --token-radius-md: 0.5rem;
  --token-radius-lg: 0.75rem;
  --token-radius-full: 9999px;

  /* ── Typography Tokens ── */
  --token-font-sans: "Orbitron", "Rajdhani", "system-ui", "sans-serif";
  --token-font-mono: "SF Mono", "Fira Mono", "monospace";
  --token-text-caption: 0.65rem;
  --token-text-body: 0.875rem;
  --token-text-heading: 1rem;
  --token-text-label: 0.75rem;
  --token-font-weight-regular: 400;
  --token-font-weight-medium: 500;
  --token-font-weight-semibold: 600;
  --token-font-weight-bold: 700;
  --token-font-weight-black: 900;

  /* ── Shadow Tokens ── */
  --token-shadow-sm: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
  --token-shadow-md: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
  --token-shadow-lg: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
  --token-shadow-xl: 0 25px 50px -12px rgba(0, 0, 0, 0.5);

  /* ── Transition Tokens ── */
  --token-transition-fast: all 0.15s ease;
  --token-transition-base: all 0.2s ease;
  --token-transition-slow: all 0.3s ease;
}
```

### Light Theme Token Overrides

```css
/* Light theme overrides — applied via [data-theme="light"] or class */
[data-theme="light"] {
  --token-color-bg: #e8e8ea;
  --token-color-panel: #f5f5f5;
  --token-color-panel-border: #cccccc;
  --token-color-panel-border-active: #00796b;
  --token-color-input-bg: #ffffff;
  --token-color-accent: #009688;
  --token-color-accent-hover: #00796b;
  --token-color-text-primary: #1a1a1a;
  --token-color-text-secondary: #4a4a4a;
  --token-color-text-muted: #6a6a6a;
  --token-color-success: #2e7d32;
  --token-color-error: #c62828;
  --token-color-warning: #ef6c00;
  --token-color-pending: #1565c0;
}
```

### Using Tokens in React Components

```tsx
import { useState } from 'react';

interface ThemedButtonProps {
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  disabled?: boolean;
  onClick?: () => void;
}

export function ThemedButton({
  children,
  variant = 'primary',
  disabled = false,
  onClick,
}: ThemedButtonProps) {
  return (
    <button
      style={{
        // Color tokens
        background: variant === 'primary' ? 'var(--token-color-accent)' : 'var(--token-color-panel)',
        color: variant === 'primary' ? '#0a0a0f' : 'var(--token-color-text-primary)',
        border: `1px solid ${variant === 'primary' ? 'var(--token-color-accent)' : 'var(--token-color-panel-border)'}`,
        
        // Spacing tokens
        padding: 'var(--token-space-sm) var(--token-space-md)',
        
        // Border radius tokens
        borderRadius: 'var(--token-radius-md)',
        
        // Typography tokens
        fontFamily: 'var(--token-font-sans)',
        fontSize: 'var(--token-text-body)',
        fontWeight: 'var(--token-font-weight-semibold)',
        
        // Shadow tokens
        boxShadow: 'var(--token-shadow-md)',
        
        // Transition tokens
        transition: 'var(--token-transition-base)',
        
        // Disabled state
        opacity: disabled ? '0.5' : '1',
        cursor: disabled ? 'not-allowed' : 'pointer',
      }}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}
```

### Token Adoption Rules

| Rule | Description |
|------|-------------|
| **No hardcoded hex in components** | All colors must reference CSS variables from `tokens.css` |
| **No hardcoded spacing values** | Use `--token-space-*` variables |
| **No hardcoded border-radius** | Use `--token-radius-*` variables |
| **No hardcoded font sizes/weights** | Use `--token-text-*` and `--token-font-weight-*` variables |
| **Theme switching** | Toggle `[data-theme]` attribute on root element to swap token values |
| **Widget library integration** | All widgets in `web/src/components/widgets/` must use tokens by Phase 3 |

---

## 3. Z-Index Scale

OAM currently uses a 4-layer z-index system (Levels 0–3). This section formalizes the scale for future components (modals, dropdowns, tooltips, notifications).

### Z-Index Tokens

```css
/* web/src/components/widgets/z-index.css */
:root {
  /* ── Layer 0: Base ── */
  --token-z-page-bg: 0;           /* Page background */
  
  /* ── Layer 1: Structural ── */
  --token-z-main-canvas: 10;      /* Main Canvas content area */
  
  /* ── Layer 2: Fixed Chrome ── */
  --token-z-header: 200;          /* Header (fixed top) */
  --token-z-footer: 200;          /* Footer (fixed bottom) */
  
  /* ── Layer 3: Overlays ── */
  --token-z-sidebar-toggle: 300;  /* Sidebar toggle button */
  --token-z-sidebar-panel: 301;   /* Sidebar panel (above toggle) */
  
  /* ── Layer 4: Floating UI ── */
  --token-z-dropdown: 400;        /* Dropdown menus */
  --token-z-tooltip: 450;         /* Tooltips */
  --token-z-modal-backdrop: 500;  /* Modal backdrop */
  --token-z-modal: 510;           /* Modal dialog (above backdrop) */
  
  /* ── Layer 5: System ── */
  --token-z-notification: 600;    /* Toast notifications */
  --token-z-loading-overlay: 700; /* Full-screen loading overlay */
}
```

### Z-Index Usage Rules

| Rule | Description |
|------|-------------|
| **Never use magic numbers** | Always reference `--token-z-*` CSS variables |
| **Higher = closer to user** | Modals (510) > Dropdowns (400) > Sidebar (301) > Header (200) > Main Canvas (10) |
| **Modals need backdrop** | Always pair `--token-z-modal-backdrop` (500) with `--token-z-modal` (510) |
| **Tooltips above content** | Tooltips (450) must be above dropdowns (400) but below modals (500) |
| **Notifications on top** | Notifications (600) appear above all other UI except loading overlays |

### Z-Index in React Components

```tsx
export function Modal({ isOpen, onClose, children }: ModalProps) {
  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.5)',
          zIndex: 'var(--token-z-modal-backdrop)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
        onClick={onClose}
      />
      {/* Modal Dialog */}
      <div
        style={{
          position: 'fixed',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          background: 'var(--token-color-panel)',
          border: '1px solid var(--token-color-panel-border)',
          borderRadius: 'var(--token-radius-lg)',
          padding: 'var(--token-space-lg)',
          zIndex: 'var(--token-z-modal)',
          minWidth: '300px',
          maxWidth: '500px',
          maxHeight: '80vh',
          overflowY: 'auto',
        }}
      >
        {children}
        <button
          style={{
            marginTop: 'var(--token-space-md)',
            background: 'var(--token-color-accent)',
            border: 'none',
            borderRadius: 'var(--token-radius-md)',
            padding: 'var(--token-space-xs) var(--token-space-sm)',
            cursor: 'pointer',
          }}
          onClick={onClose}
        >
          Close
        </button>
      </div>
    </>
  );
}
```

---

## 4. Layout Composition Rules

### 4.1 The 4-Layer Model (Preserved)

All existing layout rules from `UI_DESIGN_AND_IMPLEMENTATION.md` remain in effect:

| Layer | Element | Positioning | Z-Index |
|-------|---------|-------------|---------|
| 0 | Page Background | `absolute`, fills viewport | 0 |
| 1 | Main Canvas | `absolute`, `top: 48px; bottom: 24px` | 10 |
| 2 | Header | `fixed`, `top: 0` | 200 |
| 2 | Footer | `fixed`, `bottom: 0` | 200 |
| 3 | Sidebar Panel | `absolute`, top-left | 300-301 |

### 4.2 Scroll Rules

| Rule | Description |
|------|-------------|
| Page wrapper | `overflow: hidden` — page cannot scroll |
| Main Canvas | `overflowY: auto; overflowX: hidden` — only scrollable region |
| Header/Footer | Fixed, do not scroll |
| Sidebar Panel | Internal scrolling when content exceeds `calc(100vh - 110px)` |
| Modals | `overflowY: auto` when content exceeds `80vh` |

### 4.3 Centering Rules

| Context | Method |
|---------|--------|
| Main Canvas children | `align-items: center` (horizontal center) |
| Feature Grid | `maxWidth: 280px`, centered via Main Canvas alignment |
| Button Grid | `maxWidth: 900px`, centered via Main Canvas alignment |
| Logo Coin | `357px` container, centered via Main Canvas alignment |
| Modals | `translate(-50%, -50%)` from `top: 50%; left: 50%` |

### 4.4 Border Rule (Extended)

| Element | Max Border Width | Preferred |
|---------|-----------------|-----------|
| Structural (Header/Footer borders) | 1px | 1px |
| Cards | 1px | 1px |
| Buttons | 2px | 2px (normal), 2px accent (hover) |
| Controls/Tables | 1px | 1px |
| `<div>` containers | 0px unless required | 0px |

### 4.5 Padding & Margin Rules

| Context | Padding | Margin |
|---------|---------|--------|
| Header sides | `0 1.5rem` | 0 |
| Footer sides | `0 1.5rem` | 0 |
| Main Canvas | 0 | 0 |
| Card internal | `var(--token-space-md)` | 0 |
| Button internal | `var(--token-space-sm) var(--token-space-md)` | 0 |
| Collapsible group bottom | — | `var(--token-space-md)` |
| Section spacing | — | `var(--token-space-xl)` |

---

## 5. Migration & Adoption

### Phase 1: Create Token Files (no breaking changes)

1. Create `web/src/components/widgets/tokens.css` with all design tokens
2. Create `web/src/components/widgets/z-index.css` with z-index scale
3. Create `web/src/components/widgets/breakpoints.css` with responsive breakpoints
4. Import token files in `web/src/main.tsx` or `web/src/index.css`
5. Existing components continue using inline styles

### Phase 2: Refactor Widgets to Use Tokens

1. Update all widgets in `web/src/components/widgets/` to use CSS variables instead of inline color/spacing values
2. Update `theme.ts` to optionally return CSS variable names instead of hex values
3. Add `[data-theme="light"]` support for light theme switching

### Phase 3: Refactor Layout Components

1. Update `Header.tsx`, `Footer.tsx`, `MainCanvas.tsx` to use token variables
2. Update `SidebarPanel.tsx` to use z-index tokens
3. Update `CollapsibleGroupBox.tsx` to use border-radius and spacing tokens
4. Remove hardcoded hex values from layout components

### Phase 4: Remove Duplicates

1. Remove inline color constants from components that now use tokens
2. Consolidate duplicate spacing values into `--token-space-*`
3. Deprecate `theme.ts` color exports in favor of CSS variables (keep for JS logic that needs color values)

---

## 6. Files to Create

| File | Purpose |
|------|---------|
| `web/src/components/widgets/tokens.css` | Color, spacing, border-radius, typography, shadow, transition tokens |
| `web/src/components/widgets/z-index.css` | Z-index scale (0–700) |
| `web/src/components/widgets/breakpoints.css` | Responsive breakpoints (xs–lg) |
| `docs/frontend/layout-presentation-addendum.md` | This document |

### Integration Points

| Existing File | Integration |
|--------------|-------------|
| `web/src/theme.ts` | Can optionally reference CSS variables instead of duplicating hex values |
| `web/src/index.css` | Import `tokens.css`, `z-index.css`, `breakpoints.css` |
| `web/src/main.tsx` | Ensure token CSS is loaded before component styles |
| `web/src/components/widgets/index.ts` | Export token-related types if needed |

---

## 7. Do's and Don'ts (Layout & Presentation)

### Do ✅

- Use `--token-space-*` for all padding/margin values
- Use `--token-radius-*` for all border-radius values
- Use `--token-z-*` for all z-index values
- Use `--token-color-*` for all color values
- Use `--token-transition-base` for all hover/active transitions
- Keep Main Canvas as the only scrollable region
- Keep Header/Footer fixed at viewport edges
- Center content horizontally in Main Canvas using `align-items: center`

### Don't ❌

- Don't hardcode hex colors in component styles
- Don't use magic numbers for z-index (always use `--token-z-*`)
- Don't add `overflow: scroll` to page wrapper
- Don't exceed 2px borders on any element
- Don't use fixed heights that don't account for Header (48px) + Footer (24px)
- Don't add margins to `<div>` tags unless required for buttons/cards/controls
- Don't create new z-index layers without updating `z-index.css`

---

## 8. References

- `docs/ui/UI_STYLE_GUIDE.md` — Color palette, typography, spacing, component styling rules
- `docs/ui/UI_DESIGN_AND_IMPLEMENTATION.md` — Layer system, coordinate model, component specs
- `docs/ui/UI_WIDGET_DESIGN_SYSTEM.md` — Widget families, composition patterns, accessibility
- `docs/frontend/widget-library-design.md` — Widget library structure and migration path
- `AGENTS.md` — File Size Limit (500 lines), UI Component Refactoring principles
