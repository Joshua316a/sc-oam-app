# sc-oam-app UI Design & Implementation Document Pack

**Version:** 1.0  
**Date:** 2026-11-19  
**Project:** sc-oam-app — Org Asset Manager Frontend  
**Status:** Complete — Landing Bay UI Implementation  
**Companion Document:** `UI_STYLE_GUIDE.md`

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Layer System Architecture](#layer-system-architecture)
3. [Coordinate System & Layout Rules](#coordinate-system--layout-rules)
4. [Component Specifications](#component-specifications)
   - [4.1 Header](#header)
   - [4.2 Main Canvas](#main-canvas)
   - [4.3 Footer](#footer)
   - [4.4 Sidebar Panel](#sidebar-panel)
   - [4.5 Logo Coin](#logo-coin)
   - [4.6 Button Grid](#button-grid)
   - [4.7 Feature Grid](#feature-grid)
   - [4.8 Feature Card](#feature-card)
5. [Interaction Behaviors](#interaction-behaviors)
6. [File Structure](#file-structure)
7. [Backend Integration](#backend-integration)
8. [Environment Configuration](#environment-configuration)
9. [QA Verification Status](#qa-verification-status)

---

## Executive Summary

The sc-oam-app frontend landing bay implements a four-layer UI architecture with a navy theme (#0a0a0f), featuring a fixed header, scrollable main canvas, fixed footer, and an expandable sidebar panel. Key visual elements include a rotating 3D chrome/silver logo coin, responsive button grid with admin gating, and context-sensitive filter/catalogue sidebar.

---

## Layer System Architecture

The UI is organized into four visual layers (z-stack):

| Level | Element | Z-Index | Positioning | Purpose |
|-------|---------|---------|-------------|---------|
| **Level 0** | Page Background | N/A | `position: absolute; top:0; left:0; right:0; bottom:0` | Base viewport fill with theme background color |
| **Level 1** | Main Canvas | N/A | `position: absolute; top: 48px; left: 0; right: 0; bottom: 24px` | Scrollable content area between header and footer |
| **Level 2** | Header | 200 | `position: fixed; top: 0; left: 0; right: 0` | Bound to top edge, app branding |
| **Level 2** | Footer | 200 | `position: fixed; bottom: 0; left: 0; right: 0` | Bound to bottom edge, status cycling |
| **Level 3** | Sidebar Panel | 300-301 | `position: absolute; top: 3px; left: 3px` | Top-most overlay panel (toggle button + expandable panel) |

### Coordinate Model (per specification)

```
Browser viewport (e.g., 1000 × 500px, origin top-left):

Header:     y = 0    to y = 47   (height: 48px)
Main Canvas: y = 48  to y = 475  (height: viewport - 72px)
Footer:     y = 476  to y = 499  (height: 24px)
```

**Key constraint:** Main Canvas immediately follows the bottom edge of the Header (48px) and its bottom edge meets the top edge of the Footer (24px from bottom).

---

## Component Specifications

### 4.1 Header

**File:** `web/src/components/Layout/Header.tsx`

| Property | Value |
|----------|-------|
| Position | `fixed; top: 0; left: 0; right: 0` |
| Height | 48px |
| Background | `#0a0a0f` (navy) |
| Border | `1px solid #2a2a3a` (bottom) |
| Z-index | 200 |
| Margins/Padding | `margin: 0; padding: 0 1.5rem` |
| Display | `flex`, `align-items: center`, `justify-content: space-between` |

**Behavior:** Fixed at top edge during scroll. No scrolling behavior of its own.

#### Header Layout — Three Areas

The Header is divided into three horizontal zones:

| Area | Position | Contents | Alignment |
|------|----------|----------|-----------|
| **Left** | `flex: 1` | Brand Icon (House) | Flex start |
| **Center** | `flex: 1` | App Name + Context Menu Bar | Center |
| **Right** | `flex: 1` | Sign-In Button, Settings Icon, Theme Toggle | Flex end |

#### 4.1.1 Left Area — Brand Icon (House)

| Property | Value |
|----------|-------|
| Position | Left area of Header |
| Size | 24 × 24 px |
| Background | Transparent |
| Color | `#ff6b2c` (orange accent), `#e0e0e8` (white on hover) |
| Cursor | Pointer |
| Border | none |
| Border radius | 0.25rem |

**Icon Design:** Monopoly-style house silhouette — triangular roof, rectangular base, outline style, 2px line weight.

**Interaction:**
- Click: Navigate to Landing page (`/`)
- Hover: Color shifts to `#e0e0e8` (white)

---

#### 4.1.2 Center Area — App Name + Context Menu Bar

**Layout:** Vertical stack — App Name above, Menu Bar below. Horizontally centered.

**App Name Section:**
```
sc-oam-app          (h1, font-size: 1.5rem, font-weight: bold, color: #e0e0e8)
Org Asset Manager   (p, font-size: 0.875rem, color: #7a7a8a)
```

**Menu Bar:**
- Layout: Horizontal flex row
- Gap: 1rem between menu items

**Menu Item Specification:**
- Background: Transparent
- Color: `#e0e0e8` (white)
- Border: none
- Border radius: 0.25rem
- Padding: 0.25rem 0.75rem
- Font size: 0.875rem
- Cursor: Pointer

**Menu Item States:**

| State | Background | Text Color | Border |
|-------|------------|------------|--------|
| Normal | Transparent | `#e0e0e8` | None |
| Hover | `#1a1a2a` | `#e0e0e8` | None |
| Active | `#ff6b2c` | `#0a0a0f` | None |

**Context-Specific Menu Items:**

| Page Context | Menu Items |
|--------------|------------|
| Landing | Fleet, Inventory, Blueprints, Extraction |
| Fleet | Ships, Hangar, Manufacturers, Missions |
| Inventory | Items, Warehouse, Categories, Search |
| Blueprints | Designs, Templates, Components, Materials |
| Extraction | Sites, Operations, Yields, Resources |

---

#### 4.1.3 Right Area — Account & User Controls

**Layout:** Horizontal flex row, three controls from left to right:

| Position | Control | Icon | Purpose |
|----------|---------|------|---------|
| Right-1 | Settings Icon | Gear (⚙) | Open OAM settings dialog |
| Right-2 | Theme Toggle | Sun/Moon (☀/🌙) | Toggle Dark/Light theme |
| Right-3 | Sign-In Button | Text | Open auth dialog / show profile |

**Settings Icon:**
- Size: 24 × 24 px
- Background: Transparent
- Color: `#e0e0e8` (white)
- Cursor: Pointer
- Border: none, Border radius: 0.25rem
- Click: Open settings dialog/modal
- Hover: Slight scale or opacity change

**Settings Dialog Contents:**
- Application settings (API endpoints, refresh intervals)
- Display settings (density, font size)
- Notification settings
- Export/Import configuration

**Theme Toggle:**
- Size: 24 × 24 px
- Background: Transparent
- Color: `#e0e0e8` (white)
- Cursor: Pointer
- Border: none, Border radius: 0.25rem

**Icon Design:**
- Dark theme active: Sun icon (☀) — switch to Light
- Light theme active: Moon icon (🌙) — switch to Dark

**Interaction:**
- Click: Toggle theme (Dark ↔ Light)
- Hover: Slight scale or opacity change

**Theme Persistence:**
- Selected theme stored in localStorage
- Applied on page load
- Affects all UI components (Header, Main Canvas, Footer, Sidebar, buttons, cards)

**Sign-In Button:**

| Property | Not Logged In | Logged In |
|----------|---------------|-----------|
| Background | Transparent | `#ff6b2c` (orange) |
| Text color | `#e0e0e8` (white) | `#0a0a0f` (navy) |
| Border | `1px solid #ff6b2c` | None |
| Border radius | 0.375rem | None |
| Padding | 0.25rem 0.75rem | None |
| Font size | 0.75rem | 0.75rem |
| Font weight | 500 | 500 |
| Cursor | Pointer | Pointer |
| Label | "Sign In" | User's name or "Profile" |

**Interaction:**
- Click (not logged in): Open authentication dialog (Local Admin + Google OAuth)
- Click (logged in): Show user profile dropdown/menu
- Hover: Slight background opacity change

**Authentication Dialog Contents:**
- Local Admin login form (username + password)
- Google OAuth button
- Close button (X)

---

### 4.2 Main Canvas

**File:** `web/src/components/Layout/MainCanvas.tsx`

| Property | Value |
|----------|-------|
| Position | `absolute; top: 48px; left: 0; right: 0; bottom: 24px` |
| Background | `#0a0a0f` (navy) |
| Text color | `#e0e0e8` (white) |
| Margins/Padding | `margin: 0; padding: 0` |
| Overflow | `overflowY: auto; overflowX: hidden` |
| Display | `flex; flex-direction: column; align-items: center` |

**Behavior:** Scrollable content area. Fills the entire gap between Header and Footer. All child elements are centered horizontally.

---

### 4.3 Footer

**File:** `web/src/components/Layout/Footer.tsx`

| Property | Value |
|----------|-------|
| Position | `fixed; bottom: 0; left: 0; right: 0` |
| Height | 24px |
| Background | `#0a0a0f` (navy) |
| Border | `1px solid #2a2a3a` (top) |
| Z-index | 200 |
| Font size | 0.75rem |
| Margins/Padding | `margin: 0; padding: 0 1.5rem` |

**Status Cycling (30 seconds per line):**

| Line Index | Content | Source |
|------------|---------|--------|
| 0 | `OAM v{version} — Status: {status}` | `GET /health` API endpoint |
| 1 | `Reference DB: None \| Profile DB: None` | Static (no DB endpoint available) |
| 2 | `Made by the Community — Fan work, not affiliated with CIG/RSI` | Static compliance text |

**Behavior:** Cycles automatically every 30 seconds via `setInterval`. Fetches health status on mount.

---

### 4.4 Sidebar Panel

**File:** `web/src/components/SidebarPanel/SidebarPanel.tsx`

| Property | Value |
|----------|-------|
| Toggle position | `top: 3px; left: 3px` (within Main Canvas footprint) |
| Toggle background | `#ff6b2c` (orange theme color) |
| Toggle text color | `#0a0a0f` (navy) |
| Panel width | 300px |
| Panel position | Below toggle button (top: ~49px), left: 3px |
| Panel max-height | `calc(100vh - 110px)` |
| Panel background | `#12121a` |
| Panel border | `1px solid #ff6b2c` |
| Panel z-index | 301 |

**Toggle Button States:**
- Closed: `☰ Menu`
- Open: `✕ Close`

**Tab System:**

| Tab | Label | Active State | Inactive State |
|-----|-------|--------------|----------------|
| Filter | "Filter" | Orange background (`#ff6b2c`), navy text | Transparent background, white text |
| Catalogue | "Catalogue" | Orange background (`#ff6b2c`), navy text | Transparent background, white text |

**Filter Tab Contents:**
- Context-sensitive filter selection list (tiered hierarchy)
- "All" button (selects all filters) — orange background
- "None" button (deselects all) — transparent with orange border

**Catalogue Tab Contents:**
- Search input field
- Filtered item list with clickable navigation

**Page Context Behavior:**

| Page Context | Filter Hierarchy | Catalogue Data Source |
|--------------|-----------------|----------------------|
| Landing | Sections (Fleet, Inventory, Blueprints, Extraction) | Feature cards on landing page |
| Inventory/Warehouse | Two-tier hierarchy from Reference DB | Associated catalogue items |
| Fleet/Hangar | Flat manufacturer list | Fleet/Hangar catalogue items |

---

### 4.5 Logo Coin

**File:** `web/src/components/LogoCoin/LogoCoin.tsx`

| Property | Value |
|----------|-------|
| Container size | 357 × 357 px |
| Coin disc diameter | 355 px (radius 177) |
| Coin thickness | 8 px |
| Disc material | Gradient canvas texture (silver/chrome) |
| Edge material | Darker silver (`#707070`) |

**Gradient Texture (radial):**
- Stop 0 (center): `#FFFFFF`
- Stop 0.4: `#E0E0E0`
- Stop 0.7: `#B0B0B0`
- Stop 1 (edge): `#808080`
- Brushed-metal streaks: Horizontal semi-transparent lines

**Lighting (3-point chrome):**

| Light | Position | Intensity |
|-------|----------|-----------|
| Key light | `(3, 3, 4)` | 1.2 (top-right-front) |
| Fill light | `(-2, 2, 2)` | 0.5 (top-left) |
| Rim light | `(2, 4, -3)` | 0.8 (top-right-behind) |
| Ambient | — | 0.3 |

**Animation Cycle (90 seconds total):**

| State | Duration | Behavior |
|-------|----------|----------|
| HOLD_FRONT | 30 seconds | Static, Star Citizen logo face visible |
| SPIN_TO_BACK | 2 seconds | Y-axis rotation, texture swap at 50% |
| HOLD_BACK | 30 seconds | Static, Community logo face visible |
| SPIN_TO_FRONT | 2 seconds | Y-axis rotation, texture swap at 50% |

**Logo Faces:**

| Face | Image | Native Dimensions | Scaled Size |
|------|-------|-------------------|-------------|
| Front | Star Citizen logo | 588 × 717 | 147 × 179 px |
| Back | Community logo | 1418 × 1418 | 349 × 349 px |

**Constraint:** Logo images scaled to fit within 349px (3px gap from circle edge of 355px). Logo backgrounds are transparent (black background versions used).

---

### 4.6 Button Grid

**File:** `web/src/components/ButtonGrid/ButtonGrid.tsx`

| Property | Value |
|----------|-------|
| Layout | CSS Grid: `repeat(auto-fill, minmax(180px, 1fr))` |
| Gap | 1rem |
| Max width | 900px |
| Horizontal alignment | Centered (via MainCanvas `align-items: center`) |

**Button Dimensions:** 180 × 160px

**Feature Categories:**

| Category | Features | Admin Required |
|----------|----------|----------------|
| Public | Fleet (orange #ff6b2c), Inventory (cyan #00d4aa) | No |
| Admin-only | Blueprints (purple #8b5cf6), Extraction (amber #fbbf24) | Yes |

**Button Interactions:**

| State | Visual Effect |
|-------|---------------|
| Normal | Box shadow: `0 10px 15px -3px rgba(0,0,0,0.3)` |
| Hover | Raised: `translateY(-4px)`, deeper shadow, orange border |
| Click | Depressed: `translateY(2px)`, reduced shadow |
| Disabled (not admin) | Grayscale filter, 50% opacity, `not-allowed` cursor |

**Click Flow:** On click → show depressed state for 150ms → navigate to feature route.

**Admin Gating:** Fetches `GET /api/auth/status`. If `local_admin.active === false`, admin buttons are disabled.

---

### 4.7 Feature Grid

**File:** `web/src/components/FeatureGrid/FeatureGrid.tsx`

| Property | Value |
|----------|-------|
| Layout | CSS Grid: `repeat(auto-fill, minmax(240px, 1fr))` |
| Gap | 1rem |
| Max width | 280px |
| Horizontal alignment | Centered |

**Data Handling:** API returns `{"features":[...]}`; component extracts `features.features` array when data is an object.

---

### 4.8 Feature Card

**File:** `web/src/components/FeatureCard/FeatureCard.tsx`

| Property | Value |
|----------|-------|
| Height | 200px |
| Border radius | 0.75rem |
| Border | `1px solid #2a2a3a` |
| Background | `#12121a` |
| Padding | 1rem |
| Box shadow | `0 4px 6px -1px rgba(0,0,0,0.3)` |

**Interactions:**

| Event | Effect |
|-------|--------|
| Mouse enter | Shadow deepens, `translateY(-2px)` |
| Mouse leave | Returns to normal shadow and position |
| Click | Navigates to `feature.route` |

**No 3D transforms** applied (removed to eliminate slanted appearance).

---

### 4.9 CollapsibleGroupBox

**File:** `web/src/components/CollapsibleGroupBox/CollapsibleGroupBox.tsx`

**Purpose:** Groups related feature cards into collapsible sections within Main Canvas, allowing users to organize and collapse/expand groups of controls by category.

**Visual Specification:**
- Container: `position: relative`
- Background: `#12121a` (surface)
- Border: `1px solid #2a2a3a` (closed), `1px solid #ff6b2c` (open)
- Border radius: `0.75rem` (12px)
- Margin bottom: `1rem`
- Overflow: hidden
- Width: Fixed width (e.g., 420px) - all group boxes have equal width

**Header (Clickable Toggle):**
- Display: flex row, align-items: center, justify-content: space-between
- Background: transparent
- Color: `#e0e0e8` (white)
- Padding: 0.75rem 1rem
- Font size: 0.875rem, font-weight: 600
- Cursor: pointer
- No border

**Group Content:**
- Display: flex grid wrapping
- Gap: 1rem between cards
- Max width: Card container width
- Horizontal alignment: Centered

**Item Groups:**

| Group | Icon | Items | Order Priority |
|-------|------|-------|----------------|
| Asset Management | 📦 | Fleet, Inventory, Hangar, Blueprints, Extraction | 1 (Core asset management) |
| Navigation & Career Tools | 🌌 | Star Map, Planetary Map, Mining Calculator, Refining Calculator, Crafting Management | 2 (Core gameplay) |
| Support Tools | 🛠️ | Reference DB, Profile DB, Game Log Analysis, Game Configuration | 3 (Supporting infrastructure) |
| Organisation Tools | 🏢 | Org Structure, Event Planning, Fleet Management | 4 (Org-level management) |
| Knowledge Base | 📖 | Career Guide, Game Lore, Item Database, Vehicle Database | 5 (Reference information) |

**Interaction:**

| Event | Effect |
|-------|--------|
| Header click | Toggle group open/closed |
| Item click | Navigate to item route |
| Header hover | Scale up slightly |

**Migration Notes:** Custom collapsible container component. Requires state management for open/closed state, flex/grid layout for child items, chevron rotation animation, max-height transition for content area. All group boxes have equal fixed width.
---

## Interaction Behaviors

### Scroll Behavior
- **Page (`<div>` wrapper):** `overflow: hidden` — page is static, cannot scroll
- **Main Canvas:** `overflowY: auto` — only Main Canvas content scrolls vertically
- **Header/Footer:** Fixed at edges, do not scroll
- **Sidebar Panel:** Scrollable internally when content exceeds panel height

### Click Navigation
- Feature buttons: `window.location.href = route` after 150ms depressed state
- Feature cards: `window.location.href = feature.route` on click
- Catalogue items: `window.location.href = item.page` on click

### Admin Gating Flow
1. On mount, fetch `GET /api/auth/status`
2. Check `data.tiers.local_admin.active`
3. If false: admin-only buttons are grayscale, 50% opacity, disabled
4. If true: full interactivity enabled

### Authentication Endpoint
- `POST /api/auth/local_admin/login` with body `{"username":"admin","password":"admin123"}`
- Response: `{"status":"success","auth_tier":"local_admin","username":"admin"}`

---

## File Structure

```
web/src/
├── App.tsx                          # Root component, layer layout
├── components/
│   ├── Layout/
│   │   ├── Header.tsx               # Fixed header (Level 2)
│   │   ├── MainCanvas.tsx           # Scrollable main content (Level 1)
│   │   └── Footer.tsx               # Fixed footer with cycling status (Level 2)
│   ├── SidebarPanel/
│   │   └── SidebarPanel.tsx         # Expandable sidebar with Filter/Catalogue tabs (Level 3)
│   ├── LogoCoin/
│   │   └── LogoCoin.tsx             # 3D rotating silver coin (Three.js)
│   ├── ButtonGrid/
│   │   └── ButtonGrid.tsx           # Responsive feature buttons with admin gating
│   ├── FeatureGrid/
│   │   └── FeatureGrid.tsx          # Feature cards grid
│   ├── FeatureCard/
│   │   └── FeatureCard.tsx          # Individual feature card (no 3D slant)
│   ├── CollapsibleGroupBox/
│   │   └── CollapsibleGroupBox.tsx   # Collapsible feature group boxes
│   ├── Spinner/
│   ├── Dashboard/
│   ├── BlueprintList/
│   ├── FleetTable/
│   ├── InventoryTable/
│   └── QualityCalculator/
├── hooks/
│   └── useApi.ts                    # API fetch hook with VITE_API_BASE
├── types/
│   └── index.ts                     # TypeScript type definitions
└── public/
    └── logos/
        ├── star-citizen-black.png   # Star Citizen logo (588×717, white on black)
        └── community-black.png      # Community logo (1418×1418, white on black)
```

### Images Required (CIG Fan Kit)

| Filename | Dimensions | Purpose | Location |
|----------|------------|---------|----------|
| `star-citizen-black.png` | 588 × 717 | Coin front face | `web/public/logos/` |
| `community-black.png` | 1418 × 1418 | Coin back face | `web/public/logos/` |

**Note:** Both images must have black backgrounds with white/colored logos for visibility on the navy theme. Images are used at native resolution — no resizing per CIG fan kit requirements.

---

## Backend Integration

### Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `GET /health` | GET | App status, version, name (Footer line 1) |
| `GET /api/features` | GET | Feature list for FeatureGrid |
| `GET /api/auth/status` | GET | Authentication tier status (admin gating) |
| `POST /api/auth/local_admin/login` | POST | Local admin login demo |

### API Base URL
- Configured via `VITE_API_BASE` environment variable
- Fallback: `http://127.0.0.1:8000/api`
- Set via `docker-compose.qa.yml`: `VITE_API_BASE=http://localhost:8000/api`

---

## Environment Configuration

### QA Environment (`./run.sh qa core`)

| Parameter | Value |
|-----------|-------|
| Project name | `sc-oam-app-qa` |
| Backend port | 8000 |
| Frontend port | 3000 |
| Backend URL | `http://localhost:8000` |
| Frontend URL | `http://localhost:3000` |
| API base | `http://localhost:8000/api` |

### Other Environments

| Environment | Project Name | Default Ports |
|-------------|-------------|---------------|
| Dev | `sc-oam-app-dev` | 8001/3001 |
| QA | `sc-oam-app-qa` | 8002/3002 |
| Prod | `sc-oam-app` | 8000/3000 |

**Command:** `./run.sh <env> core --base-port <PORT> --frontend-port <PORT>`

---

## QA Verification Status

| Endpoint | Result |
|----------|--------|
| `http://localhost:8000/health` | `{"status":"ok"}` ✅ |
| `http://localhost:8000/api/auth/status` | `local_admin.active: false` ✅ |
| `http://localhost:3000/` | HTTP 200 ✅ |
| Environment | `sc-oam-app-qa` ✅ |

---

## Known Limitations
- Database names in Footer show "None" — no dedicated DB endpoint available
- Filter tab context sensitivity is page-aware but page context detection needs routing integration
- Catalogue search control is UI-only (no backend search endpoint implemented)

---

## References
- Companion document: `UI_STYLE_GUIDE.md` — detailed style guide with color palette, typography, and component styling rules
- CIG/RSI Authorised Fan Kit — logo usage guidelines for Star Citizen and Community logos
