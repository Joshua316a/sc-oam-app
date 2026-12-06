"""sc-oam-app — FastAPI application for OAM API."""

import time
import logging
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load .env file so environment variables (e.g., GOOGLE_CLIENT_ID) are available
# to os.getenv() calls throughout the application.
load_dotenv()

# Version from single source of truth: _version.py
from _version import __version__

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("oam.app")

# Create app instance
app = FastAPI(
    title="sc-oam-app",
    version=__version__,
    description="Org Asset Manager API — headless engine for crafting, blueprints, warehouse & hangar management, replacing Tkinter UI with RESTful endpoints",
)


# ── Request Logging Middleware ─────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    logger.info(
        "%s %s %s %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        process_time,
    )
    return response


# ── Cache-Control Middleware ─────────────────────────────────────────────
# Prevent browsers from caching API responses so polling endpoints
# (e.g., GET /api/agents/jobs used by JobHistoryControl) always return
# fresh data without requiring a manual page refresh.
@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🎨 Branding: Health check endpoint
# Returns app name, version, and status for CI/CD and monitoring integrations
@app.get("/health", tags=["root"])
async def health_check():
    """Health check endpoint with branding information."""
    return {
        "status": "ok",
        "service": "sc-oam-app",
        "version": __version__,
        "name": "sc-oam-app",
    }

# ── Root landing page ───────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
async def dev_landing():
    """Landing page for the root URL, with buttons for DOCS and DEV."""
    from fastapi.responses import HTMLResponse

    html = """<!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>OAM - Org Asset Manager</title>
        <meta name="description" content="Org Asset Manager - Star Citizen Edition">
        <link rel="stylesheet" href="/static/combined.css">
    </head>
    <body>
        <div class="container">
            <header class="header">
                <h1>OAM</h1>
                <p>Org Asset Manager</p>
            </header>

            <main>
                <div style="text-align: center;">
                    <a class="btn btn-large" href="/dev/">
                        <span style="vertical-align: middle;">🛰️</span> DEV Interface
                    </a>
                    <a class="btn btn-large" href="/docs">
                        <span style="vertical-align: middle;">📚</span> DOCS
                    </a>
                </div>
            </main>

            <hr class="divider">

            <footer class="footer">
                <p style="font-size: 0.75rem; color: #7a7a8a;">
                    Org Asset Manager v0.1.0 • Star Citizen Edition
                </p>
            </footer>
        </div>
    </body>
    </html>"""

    return HTMLResponse(content=html)

# API routes will be included from api.routes
from api.routes.blueprints import router
app.include_router(router, prefix="/api")

from api.routes.extraction import router as extraction_router
app.include_router(extraction_router, prefix="/api")

# ── Module imports (lazy) ─────────────────────────────────────────────
# These are imported on-demand to avoid blocking startup
# from modules.data_access import query_records, catalogue_family
# from modules.oam_categories import OAM_ITEM_CATEGORIES
# from modules.catalogue_builder import read_catalogue, build_blueprint_catalogue
# from modules.blueprint_pool import import_blueprint_pools
# from modules.log_analytics import GameLogStore
# from modules.dc_missions_mixin import resolve_bp_display_name

# ── API routes ─────────────────────────────────────────────────────────
from api.routes.auth import router as auth_router
app.include_router(auth_router, prefix="/api", tags=["auth"])

from api.routes.dev import router as dev_router
app.include_router(dev_router, prefix="/dev", tags=["development"])

from api.routes.settings import router as settings_router
app.include_router(settings_router, prefix="/api", tags=["settings"])

from api.routes.agents import router as agents_router
app.include_router(agents_router, prefix="/api/agents", tags=["agents"])

# API endpoints
@app.get("/api/features", include_in_schema=False)
async def get_features():
    """Get all available features."""
    from core_lib import get_env_str
    features_str = get_env_str("DEV_FEATURES", "fleet,inventory,blueprints,extraction")
    features_list = [f.strip() for f in features_str.split(",") if f.strip()]
    return {"features": [{"id": f, "name": f.title(), "description": f"Operations endpoint for {f.title()}", "route": f"/dev/{f}"} for f in features_list]}

@app.get("/api/roles", include_in_schema=False)
async def get_roles():
    """Get role configurations."""
    # DEV_ROLE = "core"
    return {
        "core": {"id": "core", "name": "Core", "features": ["fleet", "inventory"], "permissions": ["read", "write"]},
        "gameagnt": {"id": "gameagnt", "name": "Game Agent", "features": ["fleet", "inventory", "blueprints"], "permissions": ["read", "execute"]},
        "web": {"id": "web", "name": "Web", "features": ["fleet", "inventory", "blueprints", "extraction"], "permissions": ["read", "manage"]}
    }

@app.get("/api/status", include_in_schema=False)
async def system_status():
    """System status check."""
    return {"status": "ok", "version": "0.1.0", "uptime": "running", "services": {"api": True, "database": True, "cache": True}}


print("✓ sc-oam-app FastAPI instance created")
