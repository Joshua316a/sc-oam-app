# SettingsCanvas Module — Tabbed Settings UI

## Overview

The SettingsCanvas is a modular tabbed configuration panel that follows a consistent layout pattern reusable across all future page canvases in the sc-oam-app web application. The animation depicts a textured planet (Nyx I) rotating on its Y-axis with a Day/Night terminator, viewed from an L1 Observatory position.

## Layout Structure

```
SettingsCanvas (full height, flex column)
├── Tab Bar                    ← Fixed height, top edge aligned
│   └── Tab [General | Reference DB | Authentication]
├── Settings Panel             ← flex: 1, scrollable (overflowY: auto)
│   └── Outline box (white bg, rounded corners)
│       └── CollapsibleGroupBox components
│           └── Form fields (inputs, selects, checkboxes)
└── Sidebar                      ← Fixed width (220px), right edge aligned
    ├── [Import Settings]
    ├── [Export Settings]
    ├── [Cancel]        ← Always enabled
    └── [Apply]         ← Disabled when no changes
```

### Architecture Layers

| Layer | Purpose | Behavior |
|-------|---------|----------|
| **Tab Bar** | Tab selection control | Fixed height at top; clicking a tab switches the visible panel content |
| **Settings Panel** | Scrollable content area | `flex: 1` with `overflowY: auto`; contains all form fields wrapped in CollapsibleGroupBox components |
| **Sidebar** | Action controls | Fixed width (220px) at right edge; contains Import/Export/Cancel/Apply buttons |

### Animation/Scrolling Behavior

- The Settings Panel scrolls independently when content exceeds viewable height
- Tab Bar and Sidebar remain fixed in position
- Tab switching preserves each tab's independent scroll position

## Tab Definitions

| Tab | Icon | Access | Contents |
|-----|------|--------|----------|
| General | ⚙️ | All users | Site Name, Default Language, Items Per Page, Date Format, Notifications, Auto-Logout |
| Network | 🌐 | All users | Remote Host IP/DNS, Remote Port, Connect/Disconnect button |
| Reference DB | 🗄️ | All users | Host, Port, Database Name, Username, Password, Auto-Sync, Sync Interval |
| Authentication | 🔐 | Admins only | Google OAuth Client ID/Secret/Redirect URI, Session Timeout, Max Sessions, Admin Account Management |

## State Management

### Dirty Tracking
- Any change to any input field sets `dirty = true`
- Cancel restores all fields to their default values (always available)
- Apply saves settings to backend API and clears dirty flag

### Persistence
Settings are stored via backend API at `/api/settings` (GET/PUT). Settings are also cached in `localStorage` under key `oam-settings` as a fallback.

## Import/Export

| Action | Behavior |
|--------|----------|
| Import Settings | Opens file picker; reads JSON file; populates all form fields; sets dirty=true |
| Export Settings | Serializes current state to JSON; downloads as `sc-oam-settings.json` |

## Backend API

| Endpoint | Method | Description | Access |
|----------|--------|-------------|--------|
| `GET /api/settings` | GET | Get all settings | All (read-only) |
| `PUT /api/settings` | PUT | Save all settings | Authenticated |
| `GET /api/settings/{section}` | GET | Get specific settings section | All (read-only) |

## Adding a New Tab

1. Add tab definition to `TABS` array with `id`, `label`, `icon`, optional `adminOnly`
2. Add case to `renderTabContent()` switch statement
3. Add corresponding state variables and `onChange` handlers calling `setDirty(true)`
4. Tab automatically appears in Tab Bar with appropriate access control

## Access Control

Tabs with `adminOnly: true` are hidden from unauthenticated users. If the currently active tab becomes inaccessible (e.g., user logs out), the active tab automatically falls back to the first visible tab.

## Future Reuse — New Feature Canvas

To create a new feature page canvas (e.g., FleetCanvas, InventoryCanvas):

1. Copy `SettingsCanvas.tsx` to `FeatureCanvas.tsx`
2. Replace tab definitions with feature-specific tabs
3. Replace form fields with feature-specific configuration
4. Add route in `App.tsx`: `<Route path="/feature-name" element={<FeatureCanvas />} />`
5. Add navigation link in `Header.tsx`

---
*Documentation last updated: Nov 22, 2026*