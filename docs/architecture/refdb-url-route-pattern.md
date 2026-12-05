# sc-oam-app URL Route Patterns — Control Plane Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Companion Documents:** `docs/ui/UI_DESIGN_AND_IMPLEMENTATION.md`, `docs/frontend/layout-presentation-addendum.md`, `docs/architecture/reference-db-multi-schema-pattern.md`

---

## 1. Overview

sc-oam-app uses **Control Plane URL namespaces** to separate management domains. Each Control Plane owns a URL prefix and provides a landing page plus sub-feature views.

The naming convention is:

```
/<control-plane>/          → Landing page (card menu grid, no sidebar)
/<control-plane>/<feature> → Individual management view (with sidebar)
```

Using **Reference Database** as the concrete example:

```
/refdb/          → Reference DB landing page
/refdb/create    → Create Database view
/refdb/manage    → Manage Database view
...
```

This separates each Control Plane from others (Profile Database, Fleet Management, Game Log Analysis, Game Configuration) that may use their own namespace under a broader `/control` umbrella in the future.

---

## 2. Route Pattern Template

| Element | Pattern | Description |
|---------|---------|-------------|
| **Namespace prefix** | `/{domain}/` | Short kebab-case identifier for the control plane (e.g., `refdb`, `profile-db`, `fleet-mgmt`) |
| **Landing page** | `/{domain}/` | Card menu grid, no sidebar, full-width content |
| **Sub-feature** | `/{domain}/{feature}` | Individual view, includes sidebar for cross-navigation |
| **Feature slug** | kebab-case | Multi-word features use hyphens (e.g., `backup-restore`, `table-viewer`) |

---

## 3. Reference Database Example

### Route Table

| Route | Component | Sidebar | Purpose |
|-------|-----------|---------|---------|
| `/refdb` | `ReferenceDbControl` | ❌ No | **Landing page** — Entry point. Full-width card menu grid. Content extends into sidebar area with 3% left/right gaps. |
| `/refdb/create` | `RefDbCreateControl` | ✅ Yes | **Create Database** — Initiate extraction and register a new reference database from .p4k archives. |
| `/refdb/manage` | `RefDbManageControl` | ✅ Yes | **Manage Database** — Open, close, enable/disable existing databases. View database availability and agent filtering. |
| `/refdb/backup-restore` | `RefDbBackupRestoreControl` | ✅ Yes | **Backup & Restore** — Backup an extracted database to SQLite file, or restore from a backup file. |
| `/refdb/table-viewer` | `RefDbTableViewerControl` | ✅ Yes | **Table Viewer** — Browse table content of an opened database. Read-only paginated table browser. |
| `/refdb/log-viewer` | `RefDbLogViewerControl` | ✅ Yes | **Log Viewer** — View extraction job logs. |
| `/refdb/phase-status` | `RefDbPhaseStatusControl` | ✅ Yes | **Phase Status** — View extraction phase status per database (section-by-section progress). |
| `/refdb/jobs` | `JobHistoryControl` | ✅ Yes | **Job History** — View extraction job history and status across all builds. |

### Route Structure

```
/refdb/
├── (landing page — card menu grid, no sidebar)
├── create            (Create Database — with sidebar)
├── manage            (Manage Database — with sidebar)
├── backup-restore    (Backup & Restore — with sidebar)
├── table-viewer      (Table Viewer — with sidebar)
├── log-viewer        (Log Viewer — with sidebar)
├── phase-status      (Phase Status — with sidebar)
└── jobs              (Job History — with sidebar)
```

---

## 4. Layout Patterns

### 4.1 Landing Page (`/{domain}/`)

The landing page uses a **full-width card layout** with no sidebar:

| Property | Value |
|----------|-------|
| Container | `position: absolute; top: 48px; left: 3%; right: 3%; bottom: 48px` |
| Scroll | `overflowY: auto; overflowX: hidden` |
| Display | `flex column` |
| Content width | Extends into sidebar area (3% gaps on all sides) |
| Top edge | Pinned to Header bottom (48px) |
| Bottom edge | Pinned to Footer top (48px) |

Cards use CSS Grid: `repeat(auto-fit, minmax(280px, 1fr))` with `gap: 0.5rem`.

### 4.2 Sub-Feature Pages (`/{domain}/{feature}`)

All sub-feature pages use a **sidebar + content** layout:

| Property | Value |
|----------|-------|
| Sidebar | `{Domain}Sidebar` — fixed width (220px), positioned at left |
| Content container | `position: absolute; top: 48px; left: 240px; right: 0; bottom: 48px` |
| Sidebar gap | 20px (220px sidebar + 20px = 240px content start) |
| Scroll | `overflowY: auto; overflowX: hidden` |

---

## 5. Navigation Flow

```
Main Landing Page (/)
    └─ {Domain} card ─────────────→ /{domain}/ (landing page cards)
                                     ├─ Feature 1 ────→ /{domain}/feature-1
                                     ├─ Feature 2 ────→ /{domain}/feature-2
                                     ├─ Feature 3 ────→ /{domain}/feature-3
                                     └─ …etc.
```

Each sub-feature page includes its `{Domain}Sidebar` component for cross-navigation between all `/{domain}/*` views.

---

## 6. Files

| File | Purpose |
|------|---------|
| `web/src/App.tsx` | Route definitions for all `/{domain}/*` paths |
| `web/src/components/Layout/{Domain}Control.tsx` | Landing page component with card `navigate()` calls |
| `web/src/components/Layout/{Domain}Sidebar.tsx` | Sidebar navigation link definitions |
| `web/src/components/Layout/SupportToolsCards.tsx` | Main landing page domain card route reference |
| `web/src/components/SidebarPanel/SidebarPanel.tsx` | Sidebar navigation item `page` references |

Using Reference Database as the example:

| File | Routes Defined |
|------|---------------|
| `web/src/App.tsx` | All `/refdb/*` route definitions |
| `web/src/components/Layout/ReferenceDbControl.tsx` | Landing page card `navigate()` calls |
| `web/src/components/Layout/RefDbSidebar.tsx` | Sidebar navigation link definitions |
| `web/src/components/Layout/SupportToolsCards.tsx` | Main landing page "Reference DB" card route |
| `web/src/components/SidebarPanel/SidebarPanel.tsx` | Sidebar navigation item `page` references |

---

## 7. Why Dedicated Namespaces Instead of `/control`

| Reason | Explanation |
|--------|-------------|
| **Namespace separation** | `/control` is too generic — each control plane needs its own prefix to avoid collisions |
| **Feature clarity** | `/refdb` immediately communicates the domain (Reference Database) |
| **Future-proofing** | Enables `/profile-db/*`, `/fleet-mgmt/*`, `/game-logs/*`, etc. without namespace conflicts |
| **Component naming consistency** | Matches `RefDb*` component naming convention (`RefDbCreateControl`, `RefDbManageControl`, etc.) |
| **Independent evolution** | Each control plane can add/remove sub-features without affecting others |

---

## 8. Adding a New Control Plane

To add a new control plane (e.g., Profile Database):

1. **Choose a namespace prefix**: `profile-db`
2. **Add routes in `App.tsx`**:
   ```tsx
   <Route path="/profile-db" element={<ProfileDbControl isDarkTheme={isDarkTheme} />} />
   <Route path="/profile-db/create" element={<>…</>} />
   ```
3. **Create `{Domain}Control.tsx`** — Landing page with card grid
4. **Create `{Domain}Sidebar.tsx`** — Sidebar with cross-navigation links
5. **Register in main landing page** — Add card to `SupportToolsCards.tsx`
6. **Register in sidebar** — Add items to `SidebarPanel.tsx`
7. **Document routes** — Add route table to this document

---

## 8. Related Documentation

- `docs/ui/UI_DESIGN_AND_IMPLEMENTATION.md` — Layout architecture, layer system, coordinate model
- `docs/frontend/layout-presentation-addendum.md` — Responsive breakpoints, design tokens, z-index scale
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
- `docs/frontend/widget-library-design.md` — Widget library components used in Control Plane UIs
