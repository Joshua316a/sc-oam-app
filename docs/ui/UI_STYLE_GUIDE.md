# sc-oam-app UI Style Guide

**Version:** 1.0  
**Date:** 2026-11-19  
**Project:** sc-oam-app — Org Asset Manager Frontend  
**Companion Document:** `UI_DESIGN_AND_IMPLEMENTATION.md`

---

## Table of Contents

1. [Color Palette](#color-palette)
2. [Typography](#typography)
3. [Spacing & Layout](#spacing--layout)
4. [Component Styling Rules](#component-styling-rules)
5. [Border & Margin Rules](#border--margin-rules)
6. [Component Specifications](#component-specifications)
7. [Animation & Transitions](#animation--transitions)
8. [Theme Variants](#theme-variants)

---

## Color Palette

### Primary Colors

| Name | Hex | RGB | Usage |
|------|-----|-----|-------|
| Navy (background) | `#0a0a0f` | 10, 10, 15 | Page background, Main Canvas, Header, Footer |
| Surface | `#12121a` | 18, 18, 26 | Cards, sidebar panel |
| Border (subtle) | `#2a2a3a` | 42, 42, 58 | Subtle borders, dividers |
| Border (accent) | `#ff6b2c` | 255, 107, 44 | Primary actions, sidebar toggle, hover states |
| Orange (accent) | `#ff6b2c` | 255, 107, 44 | Fleet button, sidebar toggle, active tabs |
| Cyan (accent) | `#00d4aa` | 0, 212, 170 | Inventory button |
| Purple (accent) | `#8b5cf6` | 139, 92, 246 | Blueprints button |
| Amber (accent) | `#fbbf24` | 251, 191, 36 | Extraction button |

### Text Colors

| Name | Hex | Usage |
|------|-----|-------|
| Text primary | `#e0e0e8` | Primary text, high contrast |
| Text secondary | `#7a7a8a` | Secondary text, muted descriptions |
| Text on accent | `#0a0a0f` | Navy text on orange/accent backgrounds |

### Coin Colors

| Name | Hex | Usage |
|------|-----|-------|
| Silver (disc base) | `#E0E0E0` | Logo coin disc face |
| Silver (disc edge) | `#707070` | Logo coin side edge |
| Silver (center highlight) | `#FFFFFF` | Gradient center |
| Silver (mid-tone) | `#B0B0B0` | Gradient mid-tone |
| Silver (dark edge) | `#808080` | Gradient outer edge |

---

## Typography

### Font Family

| Context | Font Family | Fallback | Usage |
|---------|-------------|----------|-------|
| Sans (primary) | "Orbitron", "Rajdhani", "system-ui", "sans-serif" | System UI | All UI text - futuristic sci-fi font |
| Mono | "SF Mono", "Fira Mono", "monospace" | Monospace | Code/technical text |

**Font Source:** Google Fonts (loaded via `<link>` in `index.html`)
- Orbitron: Weights 400, 500, 600, 700, 900 — Primary display font, geometric sci-fi style
- Rajdhani: Weights 400, 500, 600, 700 — Secondary sans-serif fallback

**Font Character:** Orbitron is a geometric, futuristic typeface inspired by sci-fi cinema and technology interfaces. It features sharp angles, uniform stroke weights, and a distinctively space-age aesthetic that matches the Star Citizen theme.

### Font Sizes

| Element | Size | Usage |
|---------|------|-------|
| App title | 1.5rem | Header branding |
| Subtitle | 0.875rem | Header subtitle |
| Button text | 0.875rem - 1rem | Buttons, controls |
| Feature card title | 1.125rem | Feature card headings |
| Feature card description | 0.875rem | Feature card body text |
| Sidebar text | 0.7rem - 0.75rem | Sidebar panel text |
| Footer | 0.75rem | Footer status text |

### Font Weights

| Weight | Usage |
|--------|-------|
| 400 | Regular body text |
| 500 | Standard text, tab labels |
| 600 | Button text, important labels |
| 700 | Headings, emphasized text |
| 900 | Display text, logos |

---

## Spacing & Layout

### Spacing Scale

| Value | px | Usage |
|-------|-----|-------|
| 0.25rem | 4px | Tight spacing, icon margins |
| 0.3rem | ~5px | Small padding |
| 0.5rem | 8px | Standard small padding |
| 0.75rem | 12px | Standard padding |
| 1rem | 16px | Standard padding, card padding |
| 1.5rem | 24px | Larger padding, header side padding |
| 2rem | 32px | Section spacing |

### Layout Constraints

| Element | Max Width | Alignment |
|---------|-----------|-----------|
| Feature Grid | 280px | Centered |
| Button Grid | 900px | Centered |
| Sidebar Panel | 300px | Left-aligned within Main Canvas |
| Logo Coin Container | 357px | Centered |

---

## Component Styling Rules

### Border Rule (Critical)

**No margins or borders on `<div>` tags unless required.** When required, maximum 2px, preferably 1px or smaller.

**Exceptions (allowed borders/margins):**
- Buttons (need distinct boundary)
- Cards (need distinct boundary)
- Controls/tables (need distinct boundary)
- Header/Footer borders (structural)

### Border Widths

| Element | Width | Color |
|---------|-------|-------|
| Header bottom border | 1px | `#2a2a3a` |
| Footer top border | 1px | `#2a2a3a` |
| Feature card border | 1px | `#2a2a3a` |
| Sidebar panel border | 1px | `#ff6b2c` |
| Button border | 2px | `#2a2a3a` (normal), `#ff6b2c` (hover) |
| Catalogue item border | 1px | `#2a2a3a` |

### Border Radii

| Element | Radius | Usage |
|---------|--------|-------|
| Header/Footer | none | Full-width elements |
| Main Canvas | none | Full-width element |
| Sidebar toggle | 0.5rem | Rounded button |
| Sidebar panel | 0.5rem | Panel container |
| Feature card | 0.75rem | Card container |
| Feature button | 1rem | Button container |
| Catalogue item | 0.3rem | List item |
| Filter buttons | 0.3rem | Small buttons |

---

## Component Specifications

### Header (Three-Area Layout)

```
Position: fixed, top: 0, left: 0, right: 0
Height: 48px
Background: #0a0a0f
Text color: #e0e0e8
Bottom border: 1px solid #2a2a3a
Padding: 0 1.5rem
Z-index: 200
Display: flex, align-items: center, justify-content: space-between
```

#### Header — Left Area: Brand Icon (House)

```
Position: Left area of Header
Size: 24 × 24 px
Background: Transparent
Color: #ff6b2c (orange accent), #e0e0e8 (white on hover)
Cursor: Pointer
Border: none
Border radius: 0.25rem

Icon Design: Monopoly-style house silhouette (triangular roof, rectangular base)
Line weight: 2px, outline style (not filled)
Color matches: Header accent color

Interaction:
  Click: Navigate to Landing page (/)
  Hover: Color shifts to #e0e0e8 (white)
```

#### Header — Center Area: App Name + Context Menu Bar

```
Layout: Vertical stack — App Name above, Menu Bar below
Horizontal alignment: Centered

App Name Section:
  sc-oam-app          (h1, font-size: 1.5rem, font-weight: bold, margin: 0)
                      Color: #e0e0e8
  Org Asset Manager   (p, font-size: 0.875rem, margin: 4px top)
                      Color: #7a7a8a

Menu Bar:
  Layout: Horizontal flex row
  Gap: 1rem between menu items

Menu Item Specification:
  Background: Transparent
  Color: #e0e0e8 (white)
  Border: none
  Border radius: 0.25rem
  Padding: 0.25rem 0.75rem
  Font size: 0.875rem
  Cursor: Pointer

Menu Item States:
  Normal:   Transparent bg, #e0e0e8 text, None border
  Hover:    #1a1a2a bg, #e0e0e8 text, None border
  Active:   #ff6b2c bg, #0a0a0f text, None border

Context-Specific Menu Items:
  Landing:      Fleet, Inventory, Blueprints, Extraction
  Fleet:        Ships, Hangar, Manufacturers, Missions
  Inventory:    Items, Warehouse, Categories, Search
  Blueprints:   Designs, Templates, Components, Materials
  Extraction:   Sites, Operations, Yields, Resources
```

#### Header — Right Area: Account & User Controls

**Settings Icon:**
```
Position: Right area of Header (left of Theme Toggle)
Size: 24 × 24 px
Background: Transparent
Color: #e0e0e8 (white)
Cursor: Pointer
Border: none
Border radius: 0.25rem

Icon Design: Gear/Cog icon, line weight 2px

Interaction:
  Click: Open settings dialog/modal
  Hover: Slight scale or opacity change

Settings Dialog Contents:
  Application settings (API endpoints, refresh intervals)
  Display settings (density, font size)
  Notification settings
  Export/Import configuration
```

**Theme Toggle:**
```
Position: Right area of Header (right of Settings Icon)
Size: 24 × 24 px
Background: Transparent
Color: #e0e0e8 (white)
Cursor: Pointer
Border: none
Border radius: 0.25rem

Icon Design:
  Dark theme active: Sun icon (☀) — indicates switch to Light
  Light theme active: Moon icon (🌙) — indicates switch to Dark
Line weight: 2px

Interaction:
  Click: Toggle theme (Dark ↔ Light)
  Hover: Slight scale or opacity change

Theme Persistence:
  Selected theme stored in localStorage
  Applied on page load
  Affects all UI components (Header, Main Canvas, Footer, Sidebar, buttons, cards)
```

**Sign-In Button:**

| State | Background | Text | Border | Label |
|-------|------------|------|--------|-------|
| Not logged in | Transparent | #e0e0e8 | 1px solid #ff6b2c | "Sign In" |
| Logged in | #ff6b2c | #0a0a0f | None | User's name or "Profile" |

```
Padding: 0.25rem 0.75rem
Border radius: 0.375rem
Font size: 0.75rem
Font weight: 500
Cursor: Pointer

Interaction:
  Click (not logged in): Open authentication dialog (Local Admin + Google OAuth)
  Click (logged in): Show user profile dropdown/menu
  Hover: Slight background opacity change

Authentication Dialog Contents:
  Local Admin login form (username + password)
  Google OAuth button
  Close button (X)
```

---

### Main Canvas

```
Position: absolute, top: 48px, left: 0, right: 0, bottom: 24px
Background: #0a0a0f
Text color: #e0e0e8
Margins: 0
Padding: 0
Overflow: overflowY: auto, overflowX: hidden
Display: flex column, align-items: center
```

---

### Footer

```
Position: fixed, bottom: 0, left: 0, right: 0
Height: 24px
Background: #0a0a0f
Text color: #e0e0e8
Top border: 1px solid #2a2a3a
Padding: 0 1.5rem
Z-index: 200
Font size: 0.75rem
```

### Sidebar Toggle Button

```
Position: absolute, top: 3px, left: 3px (within Main Canvas)
Background: #ff6b2c
Color: #0a0a0f
Border: none
Border radius: 0.5rem
Padding: 0.5rem 1rem
Font: 0.875rem, weight 600
Box shadow: 0 4px 6px -1px rgba(0,0,0,0.5)
Min width: 70px
```

### Sidebar Panel

```
Position: absolute, top: ~49px (below toggle), left: 3px
Width: 300px
Max height: calc(100vh - 110px)
Background: #12121a
Border: 1px solid #ff6b2c
Border radius: 0.5rem
Box shadow: 0 10px 25px -5px rgba(0,0,0,0.5)
Z-index: 301
Overflow: hidden
```

### Feature Button

```
Dimensions: 180 × 160px
Background: #12121a
Border: 2px solid #2a2a3a (normal), #ff6b2c (hover)
Border radius: 1rem
Padding: 1rem
Color: #e0e0e8
Box shadow: 0 10px 15px -3px rgba(0,0,0,0.3)

Hover:
  transform: translateY(-4px)
  box-shadow: 0 20px 25px -5px rgba(0,0,0,0.5), 0 8px 10px -6px rgba(0,0,0,0.5)
  border-color: #ff6b2c

Click (depressed):
  transform: translateY(2px)
  box-shadow: 0 4px 6px -1px rgba(0,0,0,0.5)

Disabled (not admin):
  opacity: 0.5
  filter: grayscale(100%)
  cursor: not-allowed
```

### Feature Card

```
Height: 200px
Background: #12121a
Border: 1px solid #2a2a3a
Border radius: 0.75rem
Padding: 1rem
Box shadow: 0 4px 6px -1px rgba(0,0,0,0.3)
Display: flex column, justify-content: center

Hover:
  box-shadow: 0 8px 12px -1px rgba(0,0,0,0.4)
  transform: translateY(-2px)
```

### Logo Coin

```
Container: 357 × 357 px
Coin disc: 355 × 355 px (radius 177)
Coin thickness: 8 px
Disc material: Gradient canvas texture (silver/chrome)
Edge material: #707070
```

**Gradient Texture (radial):**
- Stop 0 (center): `#FFFFFF`
- Stop 0.4: `#E0E0E0`
- Stop 0.7: `#B0B0B0`
- Stop 1 (edge): `#808080`
- Brushed-metal streaks: Horizontal semi-transparent lines

**Lighting:**
- Key light: position (3, 3, 4), intensity 1.2
- Fill light: position (-2, 2, 2), intensity 0.5
- Rim light: position (2, 4, -3), intensity 0.8
- Ambient light: intensity 0.3

---

## Animation & Transitions

### Transition Durations

| Element | Duration | Property |
|---------|----------|----------|
| Button hover | 0.2s | all |
| Card hover | 0.2s | all |
| Sidebar toggle scale | 0.2s | all |
| Logo coin spin | 2s | rotation.y |
| Logo coin hold | 30s | static |
| Full coin cycle | 90s | all states |

### Animation Curves

| Element | Curve | Usage |
|---------|-------|-------|
| Button hover | ease | All hover states |
| Card hover | ease | All hover states |
| Logo coin spin | linear | Y-axis rotation |

---

## Theme Variants

### Dark Theme (Current - Default)

| Property | Value |
|----------|-------|
| Background | `#0a0a0f` |
| Surface | `#12121a` |
| Text primary | `#e0e0e8` |
| Text secondary | `#7a7a8a` |
| Accent | `#ff6b2c` |

### Light Theme (Future - Not Implemented)

*To be implemented when light mode is required. Would use:*
- Background: `#ffffff` or light gray
- Surface: `#f5f5f5`
- Text primary: `#1a1a1a`
- Accent: `#ff6b2c` (retained for brand consistency)

---

## Do's and Don'ts

### Do ✅

- Use `#0a0a0f` for page/Main Canvas/Header/Footer background
- Use `position: fixed` for Header (top) and Footer (bottom)
- Use `position: absolute` for Main Canvas (fills gap between Header/Footer)
- Use `overflowY: auto` only on Main Canvas (page is static)
- Keep `<div>` margins at 0 unless required for buttons/cards/controls
- Use 1px borders for structural elements, 2px max for buttons
- Center content horizontally in Main Canvas using `align-items: center`
- Use `padding: 0 1.5rem` for Header/Footer side padding
- Make logo images transparent-background (black background versions) for navy theme

### Don't ❌

- Don't add margins to `<div>` tags unless required for buttons/cards/controls
- Don't exceed 2px borders on any element
- Don't use 3D transforms (`rotateX`, `rotateY`, `perspective`) on FeatureCards
- Don't add `overflow: scroll` to page wrapper
- Don't use fixed heights that don't account for Header (48px) + Footer (24px)
- Don't resize CIG/RSI logo images — use at native resolution

---

## References

- Companion document: `UI_DESIGN_AND_IMPLEMENTATION.md` — detailed implementation architecture
- CIG/RSI Authorised Fan Kit — logo usage guidelines for Star Citizen and Community logos
