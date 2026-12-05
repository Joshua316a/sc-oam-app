# FeatureGrid Component Documentation

**Version:** 1.0  
**Date:** 2026-11-20  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

FeatureGrid is a React component that renders a responsive grid of feature cards. Each card represents a feature in the sc-oam-app system.

## Component Details

| Property | Value |
|----------|-------|
| File | `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| Type | React Component |
| Dependencies | FeatureCard, useApi hook |
| Renders | Grid of FeatureCard components |

## Component Structure

```
FeatureGrid
├── Container (flex grid, flex-wrap, gap-1rem)
│   └── FeatureGrid items (mapped from API data)
│       └── FeatureCard components
│           ├── Icon
│           ├── Title (h3)
│           └── Description (p)
```

## Data Flow

```
API (GET /api/features)
    ↓
useApi hook (fetches and caches data)
    ↓
FeatureGrid component
    ↓
    Extracts features array from response
    ↓
    Maps features to FeatureGrid components
    ↓
    Renders FeatureCards in responsive grid
```

## Feature Data Format

```json
{
  "features": [
    {
      "id": "fleet",
      "name": "Fleet",
      "description": "Operations endpoint for Fleet",
      "route": "/dev/fleet",
      "icon": "🚢"
    },
    {
      "id": "inventory",
      "name": "Inventory",
      "description": "Operations endpoint for Inventory",
      "icon": "📦",
      "route": "/dev/inventory"
    },
    {
      "id": "blueprints",
      "name": "Blueprints",
      "description": "Operations endpoint for Blueprints",
      "icon": "📐",
      "route": "/dev/blueprints"
    },
    {
      "id": "extraction",
      "name": "Extraction",
      "description": "Operations endpoint for Extraction",
      "icon": "⛏️",
      "route": "/dev/extraction"
    }
  ]
}
```

## Component Structure

```
FeatureGrid (container)
├── div (flex, flex-wrap, gap-8, justify-center)
    └── map(featureList → FeatureGrid item)
        └── div (flex-1, min-w-[240px], max-width: 200px)
            └── FeatureCard component
                ├── FeatureCard component
                │   ├── span (icon)
                │   ├── h3 (name)
                │   └── p (description)
```

## Data Flow

1. `useApi("features")` hook fetches data from `/api/features`
2. API returns `{"features":[...]}` object
3. FeatureGrid extracts `features.features` array
4. Maps each feature to a FeatureGrid component
5. Each FeatureGrid renders feature card with icon, name, description
6. Cards rendered in responsive grid (auto-fill columns)

## Responsive Design

- **Desktop:** 4 columns (gap-8, gap-8)
- **Medium:** 2 columns (md-grid-cols-2)
- **Small:** 1 column (default)

Each card is 170px × 160px with flex-1 to fill available space.

---

## Related Documentation

- [FeatureCard Component](../FeatureCard/FeatureCard.md)
- [FeatureCard Data Flow](../FeatureCard/FeatureCard.md)
- [API Documentation](../api/features.md)

---

## Last Updated

2026-11-20