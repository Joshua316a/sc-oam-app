# Production Environment Deployment

**Version:** 1.0  
**Date:** 2026-11-20  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The Production environment is the self-contained deployment for live usage. It uses static ports and pre-built frontend assets for stability.

## Environment Configuration

| Component | URL | Port |
|-----------|-------|------|
| Backend API | http://localhost:8000 | 8000 |
| Frontend UI | http://localhost:3000 | 3000 |
| Database | PostgreSQL | 5432 (internal) |

## Agent Identity

Each Game Agent receives a dedicated PostgreSQL role and schema at registration:
- **Role:** `agent_<last-8-chars-of-agent-GUID>` with LOGIN + derived password
- **Schema:** `agent_<last-8-chars-of-GUID>` owned by that role

Credentials are deterministic — same host/machine-id always gets the same role/schema/password. Returned in `POST /api/agents/{agent_id}/config` and `GET /api/agents/{agent_id}/config`.

## Starting Production Environment

```bash
cd /Users/colin/Development/sc-oam-app
./run.sh prod core --base-port 8000 --frontend-port 3000
```

## Stopping Production Environment

```bash
cd /Users/colin/Development/sc-oam-app
docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.agent.core.yml down
```

## Production Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| SERVICE_BASE_PORT | 8000 | Backend port |
| SERVICE_FRONTEND_PORT | 3000 | Frontend port |
| ENVIRONMENT | prod | Environment name |
| VITE_API_BASE | http://localhost:8000/api | Frontend API URL |

## Production Deployment Steps

1. Build frontend: `cd web && npm run build`
2. Build Docker image: `docker build -t sc-oam-app-frontend:latest .`
3. Deploy: `docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.agent.core.yml up -d`
4. Verify: `curl http://localhost:8000/health`

## Production Checklist

- [ ] Backend health check passes
- Frontend loads at port 3000
- All API endpoints respond
- Local admin login works
- OAuth redirect URI configured
- Database migrations applied
- SSL/TLS configured (if public-facing)
- Backup strategy in place
- Monitoring configured

---

## Production Security

- Change SECRET_KEY in .env
- Use strong database passwords
- Enable HTTPS in production
- Restrict database access to application only
- Regular security updates

---

**Last Updated:** 2026-11-20