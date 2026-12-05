# RefDb Component Pattern

**Version:** 1.0  
**Date:** 2026-12-04  
**Project:** sc-oam-app  
**Status:** Template  

---

## Overview

This document defines the **RefDbComponentPattern** — a reusable template for decomposing monolithic React components into focused, single-responsibility components. The pattern was first applied to `ReferenceDbControl.tsx` (Reference Database Control pane) and should be used as the template for all future component refactoring across the application.

The pattern is specifically designed to:
1. Keep files under the **500-line target** (per `AGENTS.md` file size limit)
2. Avoid naming collisions between related feature areas (e.g., Reference DB vs Profile DB)
3. Isolate bugs to individual components
4. Make components independently testable and documentable

---

## Pattern Rules

### 1. Naming Convention

All component files use a feature-specific prefix to avoid collisions:

| Prefix | Feature Area | Example Files |
|--------|-------------|---------------|
| `RefDb*` | Reference Database (read-only from p4k archives) | `RefDbCreateControl.tsx`, `RefDbManageControl.tsx` |
| `ProfDb*` | Profile Database (read-write player/org data) — **future** | `ProfDbCreateControl.tsx`, `ProfDbManageControl.tsx` |
| `GameDb*` | Game configuration database — **future** | `GameDbCreateControl.tsx` |
| `LogDb*` | Game log analysis database — **future** | `LogDbCreateControl.tsx` |

**Rule:** Never use generic names like `CreateControl.tsx`, `ManageControl.tsx`, or `BackupControl.tsx` — these will collide when multiple feature areas are implemented.

### 2. File Size Limit

Each component file must stay under **500 lines** (per `AGENTS.md` target). If a component approaches this limit, split it further by responsibility.

| Component | File | Lines |
|-----------|------|-------|
| `RefDbCreateControl.tsx` | ~150 lines | ✅ |
| `RefDbManageControl.tsx` | ~450 lines | ✅ |
| `RefDbBackupRestoreControl.tsx` | ~400 lines | ✅ |
| `RefDbTableViewerControl.tsx` | ~350 lines | ✅ |
| `RefDbPhaseStatusControl.tsx` | ~170 lines | ✅ |
| `RefDbLogViewerControl.tsx` | ~60 lines | ✅ |

### 3. Component Responsibility

Each component has **exactly one responsibility**:

| Component | Responsibility |
|-----------|---------------|
| `RefDbCreateControl` | Agent/env/build selection + extraction trigger |
| `RefDbManageControl` | Open/close/enable/disable/delete databases |
| `RefDbBackupRestoreControl` | SQLite backup/restore, purge/delete dialogs |
| `RefDbTableViewerControl` | Browse table content of open database |
| `RefDbLogViewerControl` | View extraction job logs |
| `RefDbPhaseStatusControl` | View extraction phase status log |

### 4. State Management Pattern

**Landing page holds all shared state.** Sub-components receive state via props and communicate back via handler props.

```
ReferenceDbControl.tsx (landing page)
├── Holds all shared state (agents, builds, jobs, databases, filters, etc.)
├── Passes state DOWN to sub-components via props
└── Receives callbacks UP from sub-components via handler props
```

### 5. Interface Definition

Each component exports a named interface for its props:

```typescript
interface RefDbManageControlProps {
  selectedAgent: string;
  selectedEnvironment: string;
  // ... all required props
}

export function RefDbManageControl({
  selectedAgent,
  // ... destructured props
}: RefDbManageControlProps) {
  // component body
}
```

### 6. Import Pattern

Each component imports only what it needs:

```typescript
import React, { useState, useEffect } from 'react';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import {
  AgentInfo,
  ExtractionDatabaseInfo,
  GameBuildInfo,
  listAllDatabases,
} from '../../api';
import { getThemeColors } from '../../theme';
```

### 7. Color/Style Pattern

Use the shared theme colors from `../../theme`, respecting the `isDarkTheme` prop:

```typescript
const colors = getThemeColors(isDarkTheme ? 'dark' : 'light');
const ACCENT_ORANGE = colors.accent;
const TEXT_PRIMARY = colors.textPrimary;
const TEXT_MUTED = colors.textMuted;
const SUCCESS_COLOR = colors.success;
const ERROR_COLOR = colors.error;
const PENDING_COLOR = colors.pending;
```

### 8. Sidebar Pattern

Reference DB pages follow this sidebar pattern:

| Page Type | Sidebar | Layout |
|-----------|---------|--------|
| Landing page (`/control`) | ❌ Not shown | Card menu grid covers full content area |
| Child pages (`/control/*`) | ✅ Shown | Flat sidebar floats top-left under Header |

**Sidebar Rules:**
- Landing pages (card button pages): NO sidebar
- Child pages (linked from landing page cards): Flat sidebar with menu items matching card buttons
- Sidebar floats above page content, fixed top-left corner just under Header section
- Content area has `paddingLeft: '240px'` to avoid being covered when sidebar open
- Sidebar toggle: ☰ Menu (closed) / ✕ Close (open)
- Sidebar is non-tabbed (flat menu list)

---

## FlatSidebar - Generic Reusable Component

**File:** `web/src/components/Layout/FlatSidebar.tsx`

A generic, templated non-tabbed floating sidebar component that can be reused throughout OAM for any feature area. Not specific to Reference DB - can be used for Profile DB, Game Config DB, or any other feature area.

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `items` | `FlatSidebarItem[]` | required | Menu items with `id`, `label`, `icon?`, `route` |
| `title` | `string` | `'Menu'` | Sidebar header title |
| `isDarkTheme` | `boolean` | `true` | Dark/light theme toggle |
| `defaultOpen` | `boolean` | `false` | Initial open state |

### Usage Example

```typescript
import { FlatSidebar } from './FlatSidebar';

const MY_FEATURE_ITEMS = [
  { id: 'create', label: 'Create', icon: '🗄️', route: '/feature/create' },
  { id: 'manage', label: 'Manage', icon: '📂', route: '/feature/manage' },
];

// In your component:
<FlatSidebar items={MY_FEATURE_ITEMS} title="My Feature" isDarkTheme={isDarkTheme} />
```

### Pattern

- **Floating**: Positioned absolute at `top: 55px` (just below Header), `left: 3px`
- **Toggle button**: ☰ Menu (closed) / ✕ Close (open)
- **When open**: Menu floats above page content, fixed position
- **Content area**: Parent page should add `paddingLeft: '240px'` to avoid being covered
- **Non-tabbed**: Simple flat list of menu items, no tab switching
- **Theme-aware**: Respects `isDarkTheme` prop for dark/light mode


---

## Template for New RefDb Components

Copy this template when creating a new RefDb component:

```typescript
// File: RefDb<Feature>Control.tsx
// Purpose: <one-line description>
// Lines: <expected count, must be < 500>

import React, { useState, useEffect } from 'react';
import { CollapsibleGroupBox } from '../CollapsibleGroupBox/CollapsibleGroupBox';
import { <types> } from '../../api';
import { getThemeColors } from '../../theme';

const colors = getThemeColors('dark');

// Interface for props
interface RefDb<Feature>ControlProps {
  <prop1>: <type1>;
  <prop2>: <type2>;
  // ...
}

export function RefDb<Feature>Control({
  <prop1>,
  <prop2>,
  // ...
}: RefDb<Feature>ControlProps) {
  // Local state
  const [localState, setLocalState] = useState<...>(...);

  // Event handlers
  const handle<Action> = async () => {
    // ...
  };

  // Render
  return (
    <CollapsibleGroupBox title="<Feature>" icon="<emoji>" width="95%">
      {/* JSX content */}
    </CollapsibleGroupBox>
  );
}
```

---

## Applying the Pattern to Future Features

### Profile Database (Future)

When Profile Database components are implemented, use the `ProfDb*` prefix:

| Component | File | Responsibility |
|-----------|------|---------------|
| `ProfDbCreateControl` | `ProfDbCreateControl.tsx` | Profile database creation |
| `ProfDbManageControl` | `ProfDbManageControl.tsx` | Profile database open/close/enable/disable |
| `ProfDbBackupRestoreControl` | `ProfDbBackupRestoreControl.tsx` | Profile DB backup/restore |

### Game Config Database (Future)

Use the `GameDb*` prefix:

| Component | File | Responsibility |
|-----------|------|---------------|
| `GameDbCreateControl` | `GameDbCreateControl.tsx` | Game config DB creation |
| `GameDbManageControl` | `GameDbManageControl.tsx` | Game config DB management |

---

## Verification Checklist

Before considering a RefDb component complete:

- [ ] File is under 500 lines
- [ ] File name uses `RefDb*` prefix
- [ ] Component has a single, clear responsibility
- [ ] Props interface is defined and exported
- [ ] Uses `getThemeColors(isDarkTheme ? 'dark' : 'light')` for all colors (NOT hardcoded `'dark'`)
- [ ] Uses `CollapsibleGroupBox` for section grouping
- [ ] State is passed via props (not global)
- [ ] Callbacks are passed via handler props
- [ ] Component is imported and used in `ReferenceDbControl.tsx`
- [ ] Landing page (`/control`) has NO sidebar (card menu only)
- [ ] Child pages have flat sidebar (non-tabbed) floating top-left under Header
- [ ] Documentation updated in `docs/components/ReferenceDbControl.md`

---

## Related Documentation

- `docs/components/ReferenceDbControl.md` — Component documentation with current structure
- `docs/architecture/feature-mapping.md` — Frontend/Backend/Container feature mapping
- `AGENTS.md` — Global agent instructions (file size limit, naming conventions)
