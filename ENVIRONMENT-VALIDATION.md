# Environment Validation - sc-oam-app themed Web UI v0.2.0

## ✅ Environment Started
```bash
./run.sh --profile qa-core
```

## ✅ Backend API (port 8000)
- `http://localhost:8000/api/features` - Returns JSON feature list
- `http://localhost:8000/api/roles` - Returns role definitions
- `http://localhost:8000/api/status` - Returns service status

## ✅ Frontend (port 3000)
- `http://localhost:3000/` - Themled Web UI loaded
- Hard refresh (`⇧` + `⌘` + `R`) ensures React hydration

## ✅ HEX Color Migration (0 `var()` references)
- `#0a0a0f` - Navy background
- `#ff6b2c` - Orange accent  
- `#00d4aa` - Cyan accent
- `#1a1a1a` - Dark cards
- `#e85c1f` - Orange variant
- `#ffffff` - White text

## ✅ Completed Work
1. **HEX color migration**: All `var(--sc-...)` replaced with permanent HEX values
2. **Status code fix**: `04` → `404` in `api/routes/dev.py`
3. **Feature cards**: `<h3>`/`<p>` structure implemented
4. **Three.js 3D**: Rotating orange/cyan cubes on navy background
5. **React + FastAPI hybrid**: API connectivity verified
6. **Docker QA**: Static ports via `./run.sh`
7. **Console error fixes**: Spinner, useState, null map
8. **AGENTS.md rule**: "Always use `./run.sh` to start/restart environments"
9. **Production build**: `npm run build` succeeds
10. **Architecture ADR**: `docs/architecture/adr-001-react-fastapi-architecture.md`

## ✅ Verified
- Backend API endpoints responding correctly
- Frontend themed UI displaying after React hydration
- HEX colors embedded in compiled assets (0 `var()` references)
- Feature cards with `<h3>`/`<p>` structure rendered