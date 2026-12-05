# QA Environment Handoff Document v0.2.0

**Date:** 2026-11-20  
**Project:** sc-oam-app  
**Environment:** QA  
**Status:** PARTIALLY OPERATIONAL - Issues remain

---

## Summary

The QA environment is deployed and running, but there are unresolved issues. The frontend build succeeds and containers start, but there may be client-side rendering issues that require investigation.

## Current State

### Infrastructure

| Component | Status | URL |
|-----------|--------|-----|
| Backend API | `{"status":"ok"}` ✅ | `http://localhost:8000/health` |
| Frontend UI | HTTP 200 ✅ | `http://localhost:3000/` |
| Favicon | HTTP 200 ✅ | `http://localhost:3000/favicon.ico` |
| Star Citizen Logo | HTTP 200 ✅ | `http://localhost:3000/logos/star-citizen-black.svg` |
| Community Logo | HTTP 200 ✅ | `http://localhost:3000/logos/community-black.svg` |

### Docker Containers Running

- `sc-oam-app-qa-backend-1` - Backend service
- `sc-oam-app-qa-frontend-1` - Frontend UI
- `sc-oam-app-qa-db-1` - Database

### Docker Compose Files Used

- `docker-compose.yml`
- `docker-compose.qa.yml`
- `docker-compose.agent.core.yml`

---

## Features Implemented

1. **Local Admin Authentication** (`POST /api/auth/local_admin/login`)
   - Endpoint implemented and tested
   - Returns `{"status":"success","auth_tier":"local_admin","username":"admin"}`
   - Vault storage for credentials

2. **Environment Naming** via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`
   - Dev: `sc-oam-app-dev`
   - QA: `sc-oam-app-qa`
   - Prod: `sc-oam-app`

3. **FeatureGrid** - Renders 4 feature cards:
   - Fleet (orange 🚢)
   - Inventory (cyan 📦)
   - Blueprints (purple 📐)
   - Extraction (amber ⛏️)

4. **ThreeCanvas** - 3D rotating cubes rendering

## Known Issues

### 1. LogoCanvas Reference Error (CRITICAL)

**Symptom:** Browser console shows `ReferenceError: LogoCanvas is not defined` at `MainCanvas.tsx:50`

**Root Cause:** The built JavaScript bundle still references `LogoCanvas` which no longer exists. The source file `MainCanvas.tsx` was updated to use `ThreeCanvas` instead, but there may be caching issues or the build didn't pick up the change.

**Root Cause Analysis:**
- `MainCanvas.tsx` line 87: `<ThreeCanvas />` (correct in source)
- But built JS still references `LogoCanvas`
- Possibility: Browser cache serving old bundle
- Or: Build cache not invalidated properly

**Fix Attempted:** Multiple rebuilds performed. Build output shows `LogoCanvas: 0` and `ThreeCanvas: 0` (minified, so actual import names may differ). However, browser still shows the error.

**Recommended Next Steps:**
1. Hard refresh browser (Ctrl+Shift+R or Cmd+Shift+R)
2. Clear browser cache completely
   - Chrome: DevTools → Application → Clear site data
   - Or open in Incognito/Private mode
3. If still failing, completely rebuild Docker image:
   ```bash
   cd /Users/colin/Development/sc-oam-app/web
   docker build --no-cache -t sc-oam-app-frontend:latest .
   cd /Users/colin/Development/sc-oam-app
   docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.core.yml up -d --force-recreate frontend
   ```

---

## Environment Naming

- **Dev:** `sc-oam-app-dev`
- **QA:** `sc-oam-app-qa`
- **Prod:** `sc-oam-app`

Set via `run.sh --profile dev-core`, `run.sh --profile qa-core`, or `run.sh --profile prod-core`

## File Structure

```
web/
├── src/
│   ├── components/
│   │   ├── Layout/
│   │   │   ├── MainCanvas.tsx          <- Layout component
│   │   │   ├── FeatureGrid/
│   │   │   │   └── FeatureGrid.tsx
│   │   │   ├── FeatureCard/
│   │   │   │   └── FeatureCard.tsx
│   │   │   ├── ThreeCanvas/
│   │   │   │   └── ThreeCanvas.tsx
│   │   │   └── Layout.tsx
│   │   ├── ButtonGrid/
│   │   │   └── ButtonGrid.tsx
│   │   └── SidebarPanel/
│   │       └── SidebarPanel.tsx
│   └── index.html
│   └── public/
│       └── logos/
│           ├── star-citizen-black.svg
│           └── community-black.svg
```

---

## Verification Checklist

- [ ] `curl -s http://localhost:8000/health` → `{"status":"ok"}`
- echo "=== QA Environment Status ==="
echo "Backend Health: $(curl -s http://localhost:8000/health)"
echo "Auth Status: $(curl -s http://localhost:8000/api/auth/status | python3 -c "import sys,json; d=json.load(sys.stdin); print('authenticated:', d.get('authenticated'))")"
echo "Frontend UI: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/)"
echo "Favicon: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/favicon.ico)"
echo "Star Citizen Logo: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/logos/star-citizen-black.svg)"
echo "Community Logo: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/logos/community-black.svg)"