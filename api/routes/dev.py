from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["development"])


# Helper: render a simple HTML page with Star Citizen theming
def _render_html(title: str, body: str) -> HTMLResponse:
    # Build the style block as a regular string
    style = """<link rel="stylesheet" href="/static/combined.css">"""

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <meta name="description" content="Org Asset Manager - Star Citizen Edition">
        {style}
    </head>
    <body>
        {body}
    </body>
    </html>
    """
    return HTMLResponse(content=html)


# ── Runtime settings (read from env at startup) ──────
from core_lib import get_env_str

DEV_ROLE = get_env_str("DEV_ROLE", "core")  # core|gameagnt|web
DEV_FEATURES_STR = get_env_str("DEV_FEATURES", "fleet,inventory,blueprints,extraction")
DEV_FEATURES = [f.strip() for f in DEV_FEATURES_STR.split(",") if f.strip()]
DEV_DEFAULT_FEATURE = get_env_str("DEV_DEFAULT_FEATURE", "fleet")
ENVIRONMENT = get_env_str("ENVIRONMENT", "production")  # dev|qa|prod


# ── /dev/ roles ──────────────────────────────────────────────────────────
@router.get("/roles", include_in_schema=False)
async def dev_roles(request: Request):
    """List all available development roles and their features."""
    valid_roles = {"core": "core operations", "gameagnt": "game agent operations", "web": "web UI operations"}

    features_list = "".join(
        f'<li><div class="feature-card"><h3>{f.capitalize()}</h3><p>Operations endpoint for {f.capitalize()}</p></div></li>'
        for f in DEV_FEATURES
    )

    body = f"""
    <h1>OAM Development Roles</h1>
    <p>Current Role: {DEV_ROLE}</p>
    <h2>Available Features</h2>
    <ul>
    {features_list}
    </ul>
    <p>Available roles: {', '.join(valid_roles.keys())}</p>
    """
    return _render_html("OAM Development Roles", body)


# ── /dev/ landing page ──────────────────────────────────────────────────
@router.get("/", include_in_schema=False)
async def dev_landing(request: Request):
    """Landing page for the /dev/ route prefix, listing available roles and features."""
    role = DEV_ROLE
    default_feature = DEV_DEFAULT_FEATURE

    # Build feature structure with proper h3/p tags
    features = DEV_FEATURES
    features_html = "".join(
        f'<li><div class="feature-card"><h3>{f.capitalize()}</h3><p>Operations endpoint for {f.capitalize()}</p></div></li>'
        for f in features
    )

    body = f"""
    <h1>OAM Development Interface v0.1.0</h1>
    <p>Environment: {ENVIRONMENT}</p>
    <p>Current Role: {role}</p>
    <h2>Available Features</h2>
    <ul>
    {features_html}
    </ul>
    <p><strong>Default Feature:</strong> {default_feature}</p>
    <hr>
    <p>Use the /dev/{{role}}/{{feature-slug}} routes to access specific feature endpoints.</p>
    """
    return _render_html("OAM Development Interface", body)


# ── /dev/<feature-slug> ─────────────────────────────────────────────────
@router.get("/{feature}", include_in_schema=False)
async def dev_feature(request: Request, feature: str):
    """Dynamic route for /dev/<feature-slug>.

    Maps to: /dev/<role>/<feature-slug>
    Role is taken from DEV_ROLE env var (core|gameagnt|web).
    Valid features: fleet, inventory, blueprints, extraction
    """
    role = DEV_ROLE

    # Validate the feature slug
    valid_features = DEV_FEATURES
    if feature not in valid_features:
        raise HTTPException(status_code=404, detail=f"Feature '{feature}' not available. Available: {', '.join(valid_features)}")

    # Return a simple confirmation page
    body = f"""
    <h1>OAM Development Interface</h1>
    <p>Environment: {ENVIRONMENT}</p>
    <p>Current Role: {role}</p>
    <p>Feature: {feature.capitalize()}</p>
    <div class="success">This feature endpoint is active.</div>
    <p class="back-link"><a href="/dev/{role}">← Back to feature list</a></p>
    """
    return _render_html("OAM Feature", body)


# ── /dev/ roles ──────────────────────────────────────────────────────────
@router.get("/roles", include_in_schema=False)
async def dev_roles(request: Request):
    """List all available development roles and their features."""
    valid_roles = {"core": "core operations", "gameagnt": "game agent operations", "web": "web UI operations"}

    features_list = "".join(
        f'<li><div class="feature-card"><h3>{f.capitalize()}</h3><p>Operations endpoint for {f.capitalize()}</p></div></li>'
        for f in DEV_FEATURES
    )

    body = f"""
    <h1>OAM Development Roles</h1>
    <p>Current Role: {DEV_ROLE}</p>
    <h2>Available Features</h2>
    <ul>
    {features_list}
    </ul>
    <p>Available roles: {', '.join(valid_roles.keys())}</p>
    """
    return _render_html("OAM Development Roles", body)
