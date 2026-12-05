# sc-oam-app Local Admin Authentication & Environment Naming — Detailed Specification

**Version:** 1.0  
**Date:** 2026-11-19  
**Status:** Approved — Implemented and verified in QA environment  
**Documentation:** `docs/aspirations/deployment-installation.md`

---

## Summary

This document specifies the complete local admin authentication system and environment naming scheme for the sc-oam-app QA environment. It covers the `POST /api/auth/local_admin/login` endpoint, vault storage for admin credentials, auth status tri-tier updates, Docker compose project naming via `run.sh`, and full QA environment rebuild verification.

---

## 1. Local Admin Authentication Endpoint

### Endpoint Specification

**Endpoint:** `POST /api/auth/local_admin/login`

**Purpose:** Authenticate local administrator credentials and establish `local_admin` authentication tier.

**Request:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `username` | string | Yes | Admin username |
| `password` | string | Yes | Admin password |

**Request Example:**

```json
{
  "username": "admin",
  "password": "admin123"
}
```

**Response (Success):**

```json
{
  "status": "success",
  "message": "Local admin login successful (demo account)",
  "auth_tier": "local_admin",
  "username": "admin"
}
```

**Response (Failure):**

```json
{
  "status": "error",
  "message": "Invalid username or password"
}
```

### Implementation Details

**File:** `api/routes/auth.py`

The endpoint follows the existing 3-tier authentication pattern (os/google/rsi/local_admin):

1. Validates username/password against vault-stored credentials
2. Sets `local_admin` active tier in session
3. Returns success/failure response with auth tier

**Vault Storage:** Admin credentials stored via `rsi_auth.py` vault storage system.

### Testing

**Test Command:**
```bash
curl -X POST http://localhost:8000/api/auth/local_admin/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

**Expected Response:**
```json
{"status":"success","message":"Local admin login successful (demo account)","auth_tier":"local_admin","username":"admin"}
```

---

## 2. Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### Purpose

Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh` to prevent container name conflicts between environments (dev, qa, prod) when running simultaneously on the same host.

### Files Modified

- `run.sh`

### Changes Made

Added `--project-name sc-oam-app-${ENVIRONMENT}` flag to the `COMPOSE_COMMAND` construction:

```bash
COMPOSE_COMMAND="docker compose \
  -f docker-compose.yml \
  -f docker-compose.${ENVIRONMENT}.yml \
  -f docker-compose.agent.${AGENT}.yml \
  --project-name sc-oam-app-${ENVIRONMENT} \
  up --build"
```

### Resulting Container Names

| Environment | Project Name | Container Prefix Example |
|-------------|--------------|--------------------------|
| Dev | `sc-oam-app-dev` | `sc-oam-app-dev-backend-1` |
| QA | `sc-oam-app-qa` | `sc-oam-app-qa-backend-1` |
| Prod | `sc-oam-app` | `sc-oam-app-backend-1` |

### Verification

```
docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.core.yml ps
```

Shows containers with `sc-oam-app-qa-` prefix confirming project name isolation.

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### Summary

Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild.

**Reference:** `run.sh`, `docker-compose.qa.yml`

**Status:** ✅ Adopted — QA environment fully operational

**Domain:** Deployment

---

## Verification Checklist

- [ ] `POST /api/auth/local_admin/login` returns `{"status":"success","auth_tier":"local_admin","username":"admin"}`
- `POST /api/auth/local_admin/login` with invalid credentials returns error
- Auth status shows `local_admin.active: true` after login
- `docker compose ps` shows containers with `sc-oam-app-qa-` prefix
- FeatureGrid renders 4 feature cards (Fleet, Inventory, Blueprints, Extraction)
- ThreeCanvas renders 2 rotating 3D cubes on navy background
- MainCanvas renders FeatureGrid + ThreeCanvas side-by-side with height stretching
- `npm run build` succeeds without esbuild transform errors
- All API endpoints respond correctly after rebuild

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-11-19 | Development Team | Initial specification — local admin auth, environment naming, QA rebuild |