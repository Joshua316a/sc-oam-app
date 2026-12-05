# Fleet Feature Documentation

**Version:** 1.0  
**Date:** 2026-11-20  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The Fleet feature provides operations endpoint access for Fleet management in the sc-oam-app. Users can view, manage, and track fleet operations through the frontend interface.

## Feature Details

| Property | Value |
|----------|-------|
| ID | fleet |
| Name | Fleet |
| Description | Operations endpoint for Fleet |
| Route | `/dev/fleet` |
| Icon | 🚢 |
| Category | Asset Management |

## API Endpoint

**GET /dev/fleet**

Returns Fleet operations data.

**Response Format:**

```json
{
  "features": [...],
  "metadata": {
    "timestamp": "2026-11-20T08:00:00Z",
    "version": "0.1.0"
  }
}
```

## Feature Card

The Fleet feature is rendered as a card in the FeatureGrid with:
- **Icon:** 🚢 (Ship)
- **Name:** Fleet
- **Description:** Operations endpoint for Fleet
- **Route:** /dev/fleet

## Feature Grid Placement

The Fleet feature card is rendered in the FeatureGrid component with:
- 4 columns on medium+ screens
- 2 columns on small screens
- Equal width cards
- Hover effects (lift and shadow)
- Click navigation to route

---

## Related Documentation

- [FeatureGrid Component](../FeatureGrid/FeatureGrid.md)
- [FeatureCard Component](../FeatureCard/FeatureCard.md)
- [FeatureGrid Data Flow](../FeatureGrid/FeatureGrid.md)

---

## Last Updated

2026-11-20