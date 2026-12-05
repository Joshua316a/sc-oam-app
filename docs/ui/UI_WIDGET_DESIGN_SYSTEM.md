# sc-oam-app Widget Design System

**Version:** 1.0  
**Date:** 2026-11-19  
**Project:** sc-oam-app — Org Asset Manager Frontend  
**Status:** Complete  
**Companion Documents:** `UI_DESIGN_AND_IMPLEMENTATION.md`, `UI_STYLE_GUIDE.md`

---

## Table of Contents

1. [Purpose & Scope](#purpose--scope)
2. [Widget Taxonomy](#widget-taxonomy)
3. [Widget Family: Navigation](#widget-family-navigation)
   - [3.1 Sidebar Toggle](#31-sidebar-toggle)
   - [3.2 Sidebar Panel](#32-sidebar-panel)
   - [3.3 Tab Switcher](#33-tab-switcher)
4. [Widget Family: Data Display](#widget-family-data-display)
   - [4.1 Feature Grid](#41-feature-grid)
   - [4.2 Feature Card](#42-feature-card)
   - [4.3 Catalogue List](#43-catalogue-list)
   - [4.4 Catalogue Item](#44-catalogue-item)
5. [Widget Family: Data Input & Filtering](#widget-family-data-input--filtering)
   - [5.1 Filter Selection List](#51-filter-selection-list)
   - [5.2 Filter Action Buttons](#52-filter-action-buttons)
   - [5.3 Catalogue Search Control](#53-catalogue-search-control)
6. [Widget Family: Branding & Identity](#widget-family-branding--identity)
   - [6.1 Header Brand Icon (House)](#61-header-brand-icon-house)
   - [6.2 Header Sign-In Button](#62-header-sign-in-button)
   - [6.3 Header Theme Toggle](#63-header-theme-toggle)
   - [6.4 Header Settings Icon](#64-header-settings-icon)
   - [6.5 Header Center Menu Bar](#65-header-center-menu-bar)
   - [6.6 Footer Status Line](#66-footer-status-line)
   - [6.7 Logo Coin](#67-logo-coin)
7. [Widget Family: Layout & Structure](#widget-family-layout--structure)
   - [7.1 Page Container](#71-page-container)
   - [7.2 Main Canvas](#72-main-canvas)
8. [Widget Composition Patterns](#widget-composition-patterns)
9. [Widget Lifecycle & State Management](#widget-lifecycle--state-management)
10. [Framework-Agnostic Migration Guide](#framework-agnostic-migration-guide)
11. [Accessibility Requirements](#accessibility-requirements)
12. [Widget Registry](#widget-registry)

---

## Purpose & Scope

This document specifies every custom widget and widget family used in the sc-oam-app UI that is **not** a standard library-provided control. These widgets define the unique look, feel, and operation of the OAM interface and must be preserved when migrating to any alternate framework.

**Standard controls NOT documented here** (use native framework equivalents):
- `<button>`, `<input>`, `<select>`, `<textarea>` — native HTML elements
- `<div>`, `<span>`, `<header>`, `<footer>`, `<main>` — semantic HTML
- CSS Flexbox/Grid — native CSS layout

**Custom widgets DOCUMENTED here** — all look, feel, and operation must be preserved:
- Sidebar Toggle + Sidebar Panel
- Tab Switcher (Filter/Catalogue)
- Feature Grid + Feature Card
- Catalogue List + Catalogue Item
- Filter Selection List
- Filter Action Buttons (All/None)
- Catalogue Search Control
- Header Brand Block
- Footer Status Line (cycling)
- Logo Coin (3D rotating disc)
- Page Container + Main Canvas

---

## Widget Taxonomy

Widgets are organized into **families** — groups of related widgets that share visual language, interaction patterns, or data flow.

```
Widget Design System
├── Navigation Family
│   ├── Sidebar Toggle (button)
│   ├── Sidebar Panel (overlay)
│   └── Tab Switcher (Filter/Catalogue)
├── Data Display Family
│   ├── Feature Grid (container)
│   ├── Feature Card (item)
│   ├── Catalogue List (container)
│   └── Catalogue Item (item)
├── Data Input & Filtering Family
│   ├── Filter Selection List
│   ├── Filter Action Buttons (All/None)
│   └── Catalogue Search Control
├── Branding & Identity Family
│   ├── Header Brand Block
│   ├── Footer Status Line (cycling)
│   └── Logo Coin (3D disc)
└── Layout & Structure Family
    ├── Page Container
    └── Main Canvas
```

---

## Widget Family: Navigation

### 3.1 Sidebar Toggle

**Purpose:** Primary navigation control that opens/closes the Sidebar Panel. Always visible in the top-left corner of the Main Canvas.

**Visual Specification:**
- Shape: Rectangular button with rounded corners (0.5rem / 8px radius)
- Background: `#ff6b2c` (orange accent)
- Text color: `#0a0a0f` (navy)
- Font: 0.875rem, weight 600
- Minimum width: 70px
- Height: Auto (fits content + padding: 0.5rem top/bottom, 1rem left/right)
- Box shadow: `0 4px 6px -1px rgba(0,0,0,0.5)`
- Transition: all 0.2s ease

**States:**

| State | Visual Change |
|-------|---------------|
| Default | Orange background, navy text, `#ff6b2c` |
| Hover | Scale to 1.05x, shadow unchanged |
| Active (pressed) | Scale to 1.0, text unchanged |
| Sidebar Open | Text: `✕ Close` |
| Sidebar Closed | Text: `☰ Menu` |

**Interaction:**
- Click: Toggle sidebar panel open/closed
- Hover: Scale up slightly (visual feedback)
- No keyboard shortcut (mouse/touch only)

**Migration Notes:** This is a custom compound widget — button + state text + positioning logic. In alternate frameworks, implement as a button component with state-bound text and absolute positioning within the Main Canvas boundary box.

---

### 3.2 Sidebar Panel

**Purpose:** Expandable overlay panel that groups navigation controls and data filtering in one place, eliminating the need to return to the Landing page to switch sections.

**Visual Specification:**
- Position: `absolute`, top: ~49px (below toggle), left: 3px (within Main Canvas)
- Width: 300px (fixed)
- Max height: `calc(100vh - 110px)` (fills from below toggle to above Footer)
- Background: `#12121a` (surface)
- Border: `1px solid #ff6b2c` (accent color)
- Border radius: 0.5rem
- Box shadow: `0 10px 25px -5px rgba(0,0,0,0.5)`
- Z-index: 301 (above all other content)
- Overflow: hidden (internal scrolling for content)

**Internal Structure:**
```
Sidebar Panel (300px wide)
├── Tab Switcher (flex row, full width)
│   ├── Tab: Filter
│   └── Tab: Catalogue
├── Tab Content Area (flex column, scrollable)
│   ├── Filter Tab Content OR Catalogue Tab Content
│   └── (mutually exclusive)
└── (no footer within panel)
```

**Interaction:**
- Open: Slide/fade in from toggle button click
- Close: Click toggle button again, or click outside panel (if implemented)
- Tab switch: Instant content swap, no animation

**Migration Notes:** This is a composite widget (button + panel + tabs + content). Requires: absolute positioning, z-index management, state binding (open/closed, active tab), and content conditional rendering.

---

### 3.3 Tab Switcher

**Purpose:** Allows switching between two content modes within the Sidebar Panel: Filter (data filtering) and Catalogue (item browsing).

**Visual Specification:**
- Layout: Horizontal flex row, full width of panel
- Border bottom: `1px solid #ff6b2c`
- Flex shrink: 0 (fixed height)

**Tab Button Specification:**

| Property | Active Tab | Inactive Tab |
|----------|------------|--------------|
| Background | `#ff6b2c` (orange) | Transparent |
| Text color | `#0a0a0f` (navy) | `#e0e0e8` (white) |
| Border | None | None |
| Padding | 0.5rem (top/bottom) | 0.5rem (top/bottom) |
| Flex | 1 (equal width) | 1 (equal width) |
| Font size | 0.75rem | 0.75rem |
| Font weight | 500 | 500 |
| Cursor | Pointer | Pointer |

**Tabs:**
1. **Filter** — Data filtering controls
2. **Catalogue** — Item browsing and search

**Interaction:** Click tab → switch content area instantly. No animation. Active tab visually distinguished by background color.

**Migration Notes:** Custom segmented control. Implement as two buttons with shared styling, state-bound active index, and conditional content rendering.

---

## Widget Family: Data Display

### 4.1 Feature Grid

**Purpose:** Displays feature cards in a responsive grid on the Landing page Main Canvas.

**Visual Specification:**
- Layout: CSS Grid, `repeat(auto-fill, minmax(240px, 1fr))`
- Gap: 1rem between cards
- Max width: 280px
- Horizontal alignment: Centered (via MainCanvas `align-items: center`)
- Items: Feature Card components (4 items: Fleet, Inventory, Blueprints, Extraction)

**Data Handling:**
- Source: `GET /api/features` API endpoint
- Response format: `{"features":[...]}`
- Extraction: If data is object, extract `data.features`; if array, use directly

**Migration Notes:** Custom grid container. Requires responsive grid layout, data extraction from nested API response, and child component rendering.

---

### 4.2 Feature Card

**Purpose:** Displays a single feature as a clickable card on the Landing page.

**Visual Specification:**
- Height: 200px (fixed)
- Border radius: 0.75rem (12px)
- Border: `1px solid #2a2a3a`
- Background: `#12121a` (surface)
- Padding: 1rem
- Box shadow: `0 4px 6px -1px rgba(0,0,0,0.3)`
- Transition: all 0.2s ease
- Cursor: Pointer

**Interactions:**

| Event | Visual Change |
|-------|---------------|
| Mouse enter | Box shadow: `0 8px 12px -1px rgba(0,0,0,0.4)`, transform: `translateY(-2px)` |
| Mouse leave | Returns to normal shadow and position |
| Click | Navigates to `feature.route` |

**Content Structure:**
```
Feature Card (200px height)
├── Icon (emoji, 2rem, centered top)
├── Title (h3, font-medium, 1.125rem)
└── Description (p, text-sm, 0.875rem, line-height 1.4)
```

**Migration Notes:** Custom card component with hover lift effect. Requires: fixed height, border, shadow, hover transition, click navigation.

---

### 4.3 Catalogue List

**Purpose:** Displays a scrollable list of catalogue items within the Sidebar Panel Catalogue tab.

**Visual Specification:**
- Layout: Flex column, gap 0.4rem
- Overflow: auto (scrollable)
- Flex: 1 (fills remaining tab content height)
- Items: Catalogue Item components

**Data Handling:**
- Source: Context-dependent (page-specific catalogue)
- Items: Array of objects with `id`, `name`, `description`, `route`, `icon`

**Migration Notes:** Custom scrollable list container. Requires: flex column layout, overflow handling, child item rendering.

---

### 4.4 Catalogue Item

**Purpose:** Represents a single navigable item in the Catalogue list.

**Visual Specification:**
- Height: Auto (fits content + padding: 0.4rem top/bottom, 0.5rem left/right)
- Background: `#0a0a0f` (navy)
- Border: `1px solid #2a2a3a`
- Border radius: 0.3rem
- Color: `#e0e0e8` (white)
- Cursor: Pointer
- Transition: all 0.15s ease
- Display: flex, items-center, justify-content: space-between
- Width: 100%

**Interactions:**

| Event | Visual Change |
|-------|---------------|
| Mouse enter | Background: `#1a1a2a`, Border: `#ff6b2c` |
| Mouse leave | Background: `#0a0a0f`, Border: `#2a2a3a` |
| Click | Navigates to `item.route` |

**Content Structure:**
```
Catalogue Item
├── Label (left, font-size 0.75rem)
└── Route (right, font-size 0.6rem, color #7a7a8a)
```

**Migration Notes:** Custom list item with hover state and click navigation. Requires: flex layout, hover state management, click handler.

---

## Widget Family: Data Input & Filtering

### 5.1 Filter Selection List

**Purpose:** Displays filterable items within the Sidebar Panel Filter tab, organized by context.

**Visual Specification:**
- Layout: Flex column, gap 0.3rem
- Items: Filter items with optional tier indicator

**Filter Item Specification:**
- Display: flex, align-items: center, justify-content: space-between
- Padding: 0.3rem top/bottom, 0.5rem left/right
- Background: Transparent
- Color: `#e0e0e8` (white)
- Border: none
- Border radius: 0.3rem
- Cursor: Pointer
- Font size: 0.75rem
- Width: 100%

**Filter Item Structure:**
```
Filter Item
├── Label (left)
└── Tier indicator (right, ▸ for tier 2, ⬚ for tier 1)
```

**Tier Indicator:**
- Tier 1 (top-level): `⬚` (empty square)
- Tier 2 (sub-item): `▸` (right-pointing triangle)
- Color: `#ff6b2c` (orange accent)
- Font size: 0.6rem, font-weight: bold

**Context-Sensitive Content:**

| Page Context | Filter Items | Hierarchy Type |
|--------------|--------------|----------------|
| Landing | Fleet, Inventory, Blueprints, Extraction | Flat (all tier 1) |
| Inventory/Warehouse | Two-tier hierarchy from Reference DB | Two-tier (parent + child) |
| Fleet/Hangar | Flat list of Manufacturers | Flat (all tier 1) |

**Migration Notes:** Custom selectable list with tier indicators. Requires: context-aware data, tier-based icons, click selection state.

---

### 5.2 Filter Action Buttons

**Purpose:** Bulk actions for the Filter Selection List — select all or deselect all.

**Visual Specification:**
- Layout: Horizontal flex row, gap 0.5rem
- Margin top: 0.75rem
- Padding top: 0.5rem
- Border top: `1px solid #2a2a3a`

**Button 1: "All"**
- Background: `#ff6b2c` (orange accent)
- Text color: `#0a0a0f` (navy)
- Border: none
- Border radius: 0.3rem
- Padding: 0.3rem
- Flex: 1 (equal width)
- Font size: 0.7rem, font-weight: 600
- Cursor: Pointer

**Button 2: "None"**
- Background: Transparent
- Text color: `#e0e0e8` (white)
- Border: `1px solid #ff6b2c` (accent)
- Border radius: 0.3rem
- Padding: 0.3rem
- Flex: 1 (equal width)
- Font size: 0.7rem
- Cursor: Pointer

**Migration Notes:** Two-button action group with contrasting styles. Requires: flex row layout, distinct visual states, click handlers.

---

### 5.3 Catalogue Search Control

**Purpose:** Text input for filtering catalogue items within the Sidebar Panel Catalogue tab.

**Visual Specification:**
- Width: 100%
- Padding: 0.35rem
- Font size: 0.7rem
- Background: `#0a0a0f` (navy)
- Border: `1px solid #ff6b2c` (accent)
- Color: `#e0e0e8` (white)
- Border radius: 0.3rem
- Box sizing: border-box
- Margin bottom: 0.75rem

**Interaction:**
- Type: Filter catalogue items in real-time
- Empty: Show all catalogue items

**Migration Notes:** Custom styled text input. Requires: styled input element, real-time filtering logic.

---

## Widget Family: Collapsible Group Boxes

### 6.1 CollapsibleGroupBox

**Purpose:** Groups related feature cards into collapsible sections within the Main Canvas, allowing users to organize and collapse/expand groups of controls by category.

**Visual Specification:**
- Container: `position: relative`
- Background: `#12121a` (surface)
- Border: `1px solid #2a2a3a` (closed), `1px solid #ff6b2c` (open)
- Border radius: `0.75rem` (12px)
- Margin bottom: `1rem`
- Width: Fixed width (e.g., 420px)
- Overflow: hidden

**Group Items (inside collapsed section):**
- Display: flex, flex-wrap: wrap, gap: 1rem, justify-content: center
- Items: Feature buttons (150px × 200px minimum)

**Feature Item Specification:**
- Background: `#12121a` (surface)
- Border: `1px solid #2a2a3a`
- Border radius: 0.5rem
- Padding: 1rem
- Height: auto (fits content)
- Color: `#e0e0e8` (white)
- Cursor: pointer
- Transition: all 0.2s ease

**Feature Item Interactions:**

| Event | Visual Change |
|-------|---------------|
| Mouse enter | Background: `#1a1a2a`, Border: `#ff6b2c` |
| Mouse leave | Background: `#12121a`, Border: `#2a2a3a` |
| Click | Navigates to item route |

**Group Categories (ordered by OAM core purpose):**

| Group | Icon | Items | Purpose Priority |
|-------|------|-------|------------------|
| Asset Management | 📦 | Fleet, Inventory, Hangar, Blueprints, Extraction | Core asset management |
| Navigation & Career Tools | 🌌 | Star Map, Planetary Map, Mining Calculator, Refining Calculator, Crafting Management | Core gameplay |
| Support Tools | 🛠️ | Reference DB, Profile DB, Game Log Analysis, Game Configuration | Supporting infrastructure |
| Organisation Tools | 🏢 | Org Structure, Event Planning, Fleet Management | Org-level management |
| Knowledge Base | 📖 | Career Guide, Game Lore, Item Database, Vehicle Database | Reference information |

**Migration Notes:** Custom collapsible container component. Requires: state management for open/closed, flex/grid layout for child items, chevron rotation animation, max-height animation for content area. All group boxes have equal fixed width.

---

## Widget Family: Branding & Identity

### 6.1 Header Brand Icon (House)

**Purpose:** Navigation icon in the Header left area that brings the user back to the Landing page from anywhere in the UI. Monopoly-style house icon.

**Visual Specification:**
- Position: Left area of Header
- Size: 24 × 24 px
- Background: Transparent
- Color: `#ff6b2c` (orange accent) when not hovered, `#e0e0e8` (white) on hover
- Cursor: Pointer
- Border: none
- Border radius: 0.25rem

**Icon Design:**
- Monopoly-style house: Simple house silhouette with a triangular roof and rectangular base
- Line weight: 2px
- Filled: No (outline style)
- Color matches: Header accent color

**Interaction:**
- Click: Navigate to Landing page (`/`)
- Hover: Color shifts to `#e0e0e8` (white)

**Migration Notes:** Custom icon button. Requires: SVG or icon font, click handler, hover state styling.

---

### 6.2 Header Sign-In Button

**Purpose:** Authentication control in the Header right area. Brings up the login dialog for Local Admin and Google OAuth authentication.

**Visual Specification:**
- Position: Right area of Header (left of Settings Icon)
- Size: Auto (fits text + padding)
- Background: Transparent (logged out), `#ff6b2c` (logged in)
- Text color: `#e0e0e8` (white) logged out, `#0a0a0f` (navy) logged in
- Border: `1px solid #ff6b2c` (logged out), none (logged in)
- Border radius: 0.375rem
- Padding: 0.25rem 0.75rem
- Font size: 0.75rem
- Font weight: 500
- Cursor: Pointer

**States:**

| State | Background | Text | Border | Label |
|-------|------------|------|--------|-------|
| Not logged in | Transparent | `#e0e0e8` | `1px solid #ff6b2c` | "Sign In" |
| Logged in | `#ff6b2c` | `#0a0a0f` | None | User's name or "Profile" |

**Interaction:**
- Click (not logged in): Open authentication dialog (Local Admin + Google OAuth)
- Click (logged in): Show user profile dropdown/menu
- Hover: Slight background opacity change

**Authentication Dialog Contents:**
- Local Admin login form (username + password)
- Google OAuth button
- Close button (X)

**Migration Notes:** Custom button with state-aware styling. Requires: auth state binding, dialog/modal component, click handler.

---

### 6.3 Header Theme Toggle

**Purpose:** Theme switching control in the Header right area. Toggles between Light and Dark UI themes.

**Visual Specification:**
- Position: Right area of Header (right of Settings Icon, far right)
- Size: 24 × 24 px
- Background: Transparent
- Color: `#e0e0e8` (white)
- Cursor: Pointer
- Border: none
- Border radius: 0.25rem

**Icon Design:**
- Dark theme active: Sun icon (☀) - indicates switch to Light
- Light theme active: Moon icon (🌙) - indicates switch to Dark
- Line weight: 2px
- Color: `#e0e0e8` (white)

**Interaction:**
- Click: Toggle theme (Dark ↔ Light)
- Hover: Slight scale or opacity change

**Theme Persistence:**
- Selected theme stored in localStorage
- Applied on page load
- Affects all UI components (Header, Main Canvas, Footer, Sidebar, buttons, cards)

**Migration Notes:** Custom toggle button with icon. Requires: theme state management, localStorage persistence, CSS variable or class switching.

---

### 6.4 Header Settings Icon

**Purpose:** Settings access control in the Header right area. Opens OAM's own settings dialog.

**Visual Specification:**
- Position: Right area of Header (left of Theme Toggle)
- Size: 24 × 24 px
- Background: Transparent
- Color: `#e0e0e8` (white)
- Cursor: Pointer
- Border: none
- Border radius: 0.25rem

**Icon Design:**
- Gear/Cog icon
- Line weight: 2px
- Color: `#e0e0e8` (white)

**Interaction:**
- Click: Open settings dialog/modal
- Hover: Slight scale or opacity change

**Settings Dialog Contents:**
- Application settings (API endpoints, refresh intervals)
- Display settings (density, font size)
- Notification settings
- Export/Import configuration

**Migration Notes:** Custom icon button. Requires: icon, click handler, settings dialog/modal component.

---

### 6.5 Header Center Menu Bar

**Purpose:** Context-specific navigation menus in the Header center area, with application name displayed above the menus.

**Visual Specification:**
- Position: Center area of Header
- Layout: Vertical stack (App Name above, Menus below)
- Horizontal alignment: Centered

**App Name Section:**
```
sc-oam-app          (h1, font-size: 1.5rem, font-weight: bold, color: #e0e0e8)
Org Asset Manager   (p, font-size: 0.875rem, color: #7a7a8a)
```

**Menu Bar:**
- Layout: Horizontal flex row
- Gap: 1rem between menu items
- Items: Context-specific navigation links (page-dependent)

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

**Migration Notes:** Custom menu bar with context-aware items. Requires: context-aware data, hover/active states, click navigation.

---

### 6.6 Footer Status Line

**Purpose:** Displays cycling status information at the bottom of the page.

**Visual Specification:**
- Position: `fixed`, bottom: 0, left: 0, right: 0
- Height: 24px
- Background: `#0a0a0f` (navy)
- Border top: `1px solid #2a2a3a`
- Color: `#e0e0e8` (white)
- Font size: 0.75rem
- Line height: 24px
- Padding: 0 1.5rem
- Display: flex, align-items: center
- Z-index: 200
- Overflow: hidden (text ellipsis for long lines)

**Status Lines (cycle every 30 seconds each):**

| Line | Content Template | Source | Update Frequency |
|------|-----------------|--------|-----------------|
| 0 | `OAM v{version} — Status: {status.toUpperCase()}` | `GET /health` API | On mount only |
| 1 | `Reference DB: None \| Profile DB: None` | Static | Never |
| 2 | `Made by the Community — Fan work, not affiliated with CIG/RSI` | Static | Never |

**Migration Notes:** Custom cycling text component. Requires: setInterval timer, API fetch on mount, array of status strings, index cycling.

---

### 6.7 Logo Coin

**Purpose:** 3D rotating coin branding element at the top of Main Canvas, displaying Star Citizen logo (front) and Community logo (back).

**Visual Specification:**
- Container: 357 × 357 px (centered horizontally in Main Canvas)
- Coin disc: 355 × 355 px (radius 177)
- Coin thickness: 8 px
- Disc material: Gradient canvas texture (silver/chrome)
- Edge material: `#707070` (darker silver)

**Disc Gradient Texture (radial canvas):**
- Stop 0 (center): `#FFFFFF`
- Stop 0.4: `#E0E0E0`
- Stop 0.7: `#B0B0B0`
- Stop 1 (edge): `#808080`
- Brushed-metal streaks: Horizontal semi-transparent lines

**Lighting (3-point chrome):**

| Light | Position | Intensity | Purpose |
|-------|----------|-----------|---------|
| Key light | (3, 3, 4) | 1.2 | Top-right-front main illumination |
| Fill light | (-2, 2, 2) | 0.5 | Top-left shadow softening |
| Rim light | (2, 4, -3) | 0.8 | Top-right-behind edge highlight |
| Ambient light | — | 0.3 | Subtle base fill |

**Logo Faces:**

| Face | Image | Native Dimensions | Scaled Size | Gap from Edge |
|------|-------|-------------------|-------------|---------------|
| Front | Star Citizen logo | 588 × 717 | 147 × 179 px | ~3px |
| Back | Community logo | 1418 × 1418 | 349 × 349 px | ~3px |

**Animation Cycle (90 seconds total):**

| State | Duration | Rotation | Texture |
|-------|----------|----------|---------|
| HOLD_FRONT | 30 seconds | 0 (static) | Star Citizen logo |
| SPIN_TO_BACK | 2 seconds | Y-axis 0→360° | Swap at 50% |
| HOLD_BACK | 30 seconds | 0 (static) | Community logo |
| SPIN_TO_FRONT | 2 seconds | Y-axis 0→360° | Swap at 50% |

**Rotation Axis:** Y-axis (up/down) — coin flips like a real coin toss, never goes edge-invisible.

**Camera:** OrthographicCamera (1 unit = 1 pixel), position Z = 100.

**Migration Notes:** Custom Three.js WebGL component. Requires: WebGL context, 3D geometry (cylinder + planes), texture loading, animation loop, resize handling, texture swap logic.

---

---

## Widget Family: Layout & Structure

### 7.1 Page Container

**File:** `web/src/App.tsx`

**Purpose:** Root container that fills the entire viewport and establishes the base layer.

**Visual Specification:**
- Position: `absolute`, top: 0, left: 0, right: 0, bottom: 0
- Background: `#0a0a0f` (navy)
- Color: `#e0e0e8` (white)
- Overflow: hidden (page cannot scroll)
- Margins: 0, Padding: 0

**Children (in order):**
1. Header (Level 2, fixed top)
2. Main Canvas (Level 1, fills gap)
3. Footer (Level 2, fixed bottom)

**Migration Notes:** Root layout container. Requires: absolute positioning to fill viewport, overflow hidden to prevent page scroll.

---

### 7.2 Main Canvas

**File:** `web/src/components/Layout/MainCanvas.tsx`

**Purpose:** Primary content area between Header and Footer. All primary content renders here.

**Visual Specification:**
- Position: `absolute`, top: 48px, left: 0, right: 0, bottom: 24px
- Background: `#0a0a0f` (navy)
- Color: `#e0e0e8` (white)
- Margins: 0, Padding: 0
- Overflow: `overflowY: auto; overflowX: hidden`
- Display: `flex`, `flex-direction: column`, `align-items: center`

**Children (in order):**
1. Sidebar Panel (absolute positioned at top:3px, left:3px)
2. Logo Coin (centered, py-12)
3. Button Grid (centered, responsive grid)

**Migration Notes:** Layout container with absolute positioning to fill exact gap between Header and Footer. Requires: calculated height, flex column layout, centered alignment.

---

## Widget Composition Patterns

### Pattern: Sidebar → Tab Switcher → Tab Content

```
Sidebar Panel
└── Tab Switcher (Filter/Catalogue)
    ├── Filter Tab
    │   ├── Filter Selection List
    │   └── Filter Action Buttons (All/None)
    └── Catalogue Tab
        ├── Catalogue Search Control
        └── Catalogue List
            └── Catalogue Items
```

### Pattern: Feature Grid → Feature Cards

```
Feature Grid
└── Feature Cards (4 items: Fleet, Inventory, Blueprints, Extraction)
```

### Pattern: Page → Header → Main Canvas → Footer

```
Page Container
├── Header
├── Main Canvas
│   ├── Sidebar Panel
   │       └── (toggle + panel + tabs + content)
   ├── Logo Coin
   └── Button Grid
       └── Feature Buttons
└── Footer
```

---

## Widget Lifecycle & State Management

### State Chart: Sidebar Panel

```
Closed ──click toggle──→ Open ──click toggle──→ Closed
                          │
                          └──click tab──→ Switch tab content
```

### State Chart: Feature Button

```
Normal ──mouseenter──→ Hover ──click──→ Depressed (150ms) ──→ Navigate
       │                  │
       │                  └──mouseleave──→ Normal
       └──mouseleave──────→ Normal
```

### State Chart: Logo Coin

```
HOLD_FRONT ──30s──→ SPIN_TO_BACK ──2s──→ HOLD_BACK ──30s──→ SPIN_TO_FRONT ──2s──→ HOLD_FRONT
```

### State Persistence

| Widget | Persists State? | Storage |
|--------|----------------|---------|
| Sidebar Toggle | Yes (open/closed) | React component state |
| Sidebar Panel Tab | Yes (active tab) | React component state |
| Feature Button | No (transient) | Component state |
| Filter Selection | No (transient) | Component state |
| Catalogue Search | No (transient) | Component state |
| Logo Coin | Yes (animation state) | Component state (animation loop) |

---

## Framework-Agnostic Migration Guide

This section describes how to migrate each widget to an alternate framework while preserving look, feel, and operation.

### Migration Principles

1. **Visual fidelity first:** Colors, dimensions, spacing, borders must match exactly
2. **Interaction parity:** Hover, click, toggle behaviors must be identical
3. **Layout preservation:** Absolute positioning, flex/grid layouts must produce identical results
4. **Animation timing:** 0.2s transitions, 30s holds, 2s spins must be preserved
5. **Accessibility:** Keyboard navigation, screen reader support, color contrast must be maintained

### Migration Checklist per Widget

| Widget | HTML/CSS | JS Logic | State | Assets |
|--------|----------|----------|-------|--------|
| Sidebar Toggle | Button styling, absolute positioning | Click handler, state text | Open/closed bool | None |
| Sidebar Panel | Absolute positioning, flex column, z-index | Conditional render, tab state | Open bool, active tab | None |
| Tab Switcher | Flex row, border bottom | Click handler, active index | Active tab index | None |
| Feature Grid | CSS Grid, auto-fill | Data mapping, child render | None | Feature data |
| Feature Card | Fixed height, border, shadow | Click handler, hover state | None | Feature data |
| Catalogue List | Flex column, overflow auto | Item mapping | None | Catalogue data |
| Catalogue Item | Flex row, hover state | Click handler | None | Item data |
| Filter Selection List | Flex column, gap | Item mapping, selection state | Selection state | Filter data |
| Filter Action Buttons | Flex row, contrasting styles | Click handlers | None | None |
| Catalogue Search | Styled input, real-time filter | Input handler, filter logic | Search string | Catalogue data |
| Header Brand Block | Flex row, typography | None | None | None |
| Footer Status Line | Fixed positioning, text cycling | setInterval, API fetch | Line index, status text | None |
| Logo Coin | WebGL canvas, 3D geometry | Animation loop, texture swap | Rotation state, face state | Logo images |
| Page Container | Absolute positioning, overflow hidden | None | None | None |
| Main Canvas | Absolute positioning, flex column | None | None | None |

### Framework-Specific Notes

**React (current implementation):**
- Functional components with hooks (useState, useEffect)
- Inline styles + Tailwind CSS classes
- JSX templating

**Vue.js:**
- Single File Components (.vue)
- Composition API (ref, reactive)
- v-if/v-for for conditional/iterative rendering
- CSS scoped classes

**Angular:**
- Components with templates and styles
- @Input/@Output for data binding
- RxJS for async operations
- Component encapsulation

**Svelte:**
- Svelte components (.svelte)
- Reactive declarations ($:)
- Built-in transitions
- CSS scoping

**Vanilla JavaScript:**
- document.createElement / DOM manipulation
- addEventListener for interactions
- requestAnimationFrame for LogoCoin animation
- CSS classes in external stylesheet

---

## Accessibility Requirements

### Keyboard Navigation

| Widget | Keyboard Support |
|--------|-----------------|
| Sidebar Toggle | Tab focusable, Enter/Space to toggle |
| Sidebar Panel | Tab through contents when open |
| Tab Switcher | Tab between tabs, Arrow keys optional |
| Feature Button | Tab focusable, Enter/Space to activate |
| Feature Card | Tab focusable, Enter/Space to navigate |
| Catalogue Item | Tab focusable, Enter/Space to navigate |
| Filter Items | Tab focusable, Enter/Space to select |
| Filter Buttons (All/None) | Tab focusable, Enter/Space to activate |
| Catalogue Search | Tab focusable, type to filter |
| Logo Coin | Not interactive (decorative) |

### Color Contrast

| Combination | Ratio | Requirement |
|-------------|-------|-------------|
| White text on navy (#0a0a0f) | ~15.6:1 | Passes WCAG AAA |
| White text on surface (#12121a) | ~12.7:1 | Passes WCAG AAA |
| Orange text on navy (#ff6b2c on #0a0a0f) | ~5.8:1 | Passes WCAG AA |
| Navy text on orange (#0a0a0f on #ff6b2c) | ~5.8:1 | Passes WCAG AA |
| White text on orange (#e0e0e8 on #ff6b2c) | ~2.1:1 | **FAIL** — avoid |

### Screen Reader

| Widget | ARIA Role | ARIA Label |
|--------|-----------|------------|
| Sidebar Toggle | button | "Toggle sidebar menu" |
| Sidebar Panel | region | "Sidebar navigation" |
| Tab Switcher | tablist | "View options" |
| Tab Button | tab | "Filter" / "Catalogue" |
| Feature Button | button | Feature name + "button" |
| Feature Card | button | Feature name + "button" |
| Catalogue Item | button | Item name + "button" |
| Filter Items | button | Filter name + "button" |
| Catalogue Search | search | "Search catalogue" |

---

## Widget Registry

| Widget ID | File | Family | Framework Dependencies | Custom Assets |
|-----------|------|--------|----------------------|---------------|
| sidebar-toggle | SidebarPanel.tsx | Navigation | React | None |
| sidebar-panel | SidebarPanel.tsx | Navigation | React | None |
| tab-switcher | SidebarPanel.tsx | Navigation | React | None |
| feature-grid | FeatureGrid.tsx | Data Display | React, useApi hook | None |
| feature-card | FeatureCard.tsx | Data Display | React | None |
| catalogue-list | SidebarPanel.tsx | Data Display | React | None |
| catalogue-item | SidebarPanel.tsx | Data Display | React | None |
| filter-selection-list | SidebarPanel.tsx | Data Input | React | None |
| filter-buttons | SidebarPanel.tsx | Data Input | React | None |
| catalogue-search | SidebarPanel.tsx | Data Input | React | None |
| header-brand-icon | Header.tsx | Branding | React | House icon SVG |
| header-signin | Header.tsx | Branding | React | None |
| header-theme-toggle | Header.tsx | Branding | React | Sun/Moon icon SVG |
| header-settings | Header.tsx | Branding | React | Gear icon SVG |
| header-center-menu | Header.tsx | Branding | React | None |
| footer-status | Footer.tsx | Branding | React | None |
| logo-coin | LogoCoin.tsx | Branding | React, Three.js | Logo images |
| collapsible-group-box | CollapsibleGroupBox.tsx | Collapsible Group Boxes | React | None |
| page-container | App.tsx | Layout | React | None |
| main-canvas | MainCanvas.tsx | Layout | React | None |

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.1 | 2026-11-19 | Development Team | Added CollapsibleGroupBox widget; added Header sidebar, sign-in, theme toggle, settings icons; updated header branding to "Star Citizen ORG Asset Management"; added collapsible group boxes for Feature Grid and Button Grid; updated environment naming with project-specific prefixes |

---

## Appendices

### Appendix A: Complete Widget Inventory

All 20 custom widgets are cataloged in the Widget Registry (Section 12). No standard library controls are documented here as they use native framework equivalents.

### Appendix B: Migration Priority

| Priority | Widget | Complexity | Reason |
|----------|--------|------------|--------|
| 1 | Sidebar Panel | High | Most complex composite widget (toggle + panel + tabs + content) |
| 2 | Logo Coin | High | Requires WebGL/Three.js equivalent |
| 3 | Header Center Menu Bar | High | Context-aware menu items, state binding |
| 4 | Header Sign-In Button | High | Auth state binding, dialog/modal, OAuth integration |
| 5 | Header Theme Toggle | Medium | Theme state, localStorage persistence, CSS switching |
| 6 | CollapsibleGroupBox | Medium | Collapsible container with state management and child item rendering |
| 7 | Feature Grid/Card | Medium | Core landing page UI |
| 8 | Button Grid | Medium | Primary navigation with admin gating |
| 9 | Sidebar Toggle | Medium | Simple button + state toggle |
| 10 | Header Brand Icon | Low | Simple icon button with click navigation |
| 11 | Header Settings Icon | Low | Simple icon button + settings dialog |
| 12 | Header/Footer | Low | Structural layout |
| 13 | Main Canvas | Low | Layout container |

---

**End of Widget Design System**
