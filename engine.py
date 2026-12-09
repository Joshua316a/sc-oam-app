#!/usr/bin/env python3
"""
OAM Engine - Cross-platform launch engine for sc-oam-app.

Reads profile JSON files from the profiles/ directory.
Profile name matches the filename stem (without .json).

Usage:
    python engine.py --profile qa-core       <- launches qa-core profile
    python engine.py --profile qa-gameagent  <- launches qa-gameagent profile
    python engine.py --profile oam-complete  <- launches oam-complete profile

Profile JSON format (sectional structure):
{
    "general": {
        "identify_components": ["core", "game-agent"],
        "platform": "qa",
        "description": "QA platform profile"
    },
    "components": [
        {
            "id": "core",
            "active": true,
            "settings": {
                "environment": "qa",
                "agent": "core",
                "base_port": 8000,
                "frontend_port": 3000,
                "game_data": ""
            }
        },
        {
            "id": "game-agent",
            "active": true,
            "settings": {
                "environment": "qa",
                "agent": "gameagnt",
                "base_port": 8000,
                "frontend_port": 3000,
                "game_data": "/path/to/game"
            }
        }
    ]
}
"""
import json
import os
import subprocess
import sys

# ── Constants ──────────────────────────────────────────────────────────────
PROFILES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profiles")
DEFAULT_BASE_PORT = "8000"
DEFAULT_FRONTEND_PORT = "3000"

# ── Profile Discovery ─────────────────────────────────────────────────────

def discover_profiles():
    """
    Discover all profiles in the profiles/ directory.

    Returns list of profile dicts, each with:
        - general: dict with platform, description, identify_components
        - components: list of {id, active, settings}
    """
    profiles = []
    if not os.path.isdir(PROFILES_DIR):
        return profiles

    for fname in sorted(os.listdir(PROFILES_DIR)):
        if not fname.endswith(".json"):
            continue
        profile_path = os.path.join(PROFILES_DIR, fname)
        try:
            with open(profile_path) as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            continue

        general = data.get("general", {})
        components = data.get("components", [])

        profiles.append({
            "filename": fname,
            "general": general,
            "components": components,
            "platform": general.get("platform", ""),
            "description": general.get("description", "")
        })

    return profiles


# ── Profile Selection ─────────────────────────────────────────────────────

def select_profile(profile_name):
    """
    Select a profile by name (matches filename stem without .json).

    Returns the profile dict, or None if not found.
    """
    profiles = discover_profiles()
    for profile in profiles:
        # Match by filename stem (remove .json)
        profile_stem = profile["filename"][:-5]  # remove .json
        if profile_name == profile_stem:
            return profile
    return None


# ── Apply Profile Settings ────────────────────────────────────────────────

def apply_profile(profile):
    """
    Apply profile settings and return (environment, agent, base_port, frontend_port, game_data).
    """
    general = profile.get("general", {})
    components = profile.get("components", [])

    # Start with defaults
    environment = general.get("platform", "")
    agent = ""
    base_port = DEFAULT_BASE_PORT
    frontend_port = DEFAULT_FRONTEND_PORT
    game_data = ""

    # Apply each active component's settings
    for comp in components:
        comp_id = comp.get("id", "")
        comp_active = comp.get("active", False)
        comp_settings = comp.get("settings", {})

        if comp_active:
            environment = comp_settings.get("environment", environment)
            agent = comp_settings.get("agent", agent)
            base_port = comp_settings.get("base_port", base_port)
            frontend_port = comp_settings.get("frontend_port", frontend_port)
            game_data = comp_settings.get("game_data", game_data)

    # Normalize agent type aliases: "gameagent" → "gameagnt" (consistent with CLI mode)
    if agent == "gameagent":
        agent = "gameagnt"

    return environment, agent, base_port, frontend_port, game_data


# ── Docker Network Management ─────────────────────────────────────────────

def ensure_shared_network():
    """Ensure the oam-shared Docker network exists (attachable)."""
    try:
        result = subprocess.run(
            ["docker", "network", "ls", "--format", "{{.Name}}"],
            capture_output=True, text=True, check=True
        )
        networks = result.stdout.strip().split("\n")
        if "oam-shared" not in networks:
            subprocess.run(
                ["docker", "network", "create", "oam-shared", "--attachable"],
                capture_output=True, check=True,
            )
            return True
        return False
    except subprocess.CalledProcessError:
        print("⚠️  Warning: Docker not available or network check failed", file=sys.stderr)
        return False


def _provision_oauth_credentials(env_vars: dict) -> None:
    """Auto-provision Google OAuth credentials from config/client_secret.json.

    If GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are not already available
    (from shell env or .env file), check config/client_secret.json and
    auto-generate .env from it so `./run.sh` works end-to-end without
    manually running scripts/setup_oauth_env.py.

    Never overwrites existing OAuth values already in .env.
    """
    import json

    client_secret_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "config", "client_secret.json"
    )
    if not os.path.isfile(client_secret_path):
        return

    try:
        with open(client_secret_path, "r") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return

    # Google OAuth client secret JSON can be "web" or "installed" type
    client_data = data.get("web") or data.get("installed")
    if not client_data:
        return

    client_id = client_data.get("client_id")
    client_secret = client_data.get("client_secret")

    if not client_id or not client_secret:
        return

    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

    # Read existing .env content if it exists
    existing_lines = []
    if os.path.isfile(env_path):
        with open(env_path, "r") as f:
            existing_lines = f.readlines()

    # Remove any existing OAuth lines so we don't duplicate them
    existing_lines = [
        l
        for l in existing_lines
        if not l.strip().startswith("GOOGLE_CLIENT_ID=")
        and not l.strip().startswith("GOOGLE_CLIENT_SECRET=")
    ]

    # Add OAuth credentials
    oauth_section = [
        "",
        "# Google OAuth credentials - auto-provisioned from config/client_secret.json",
        f"GOOGLE_CLIENT_ID={client_id}",
        f"GOOGLE_CLIENT_SECRET={client_secret}",
    ]

    with open(env_path, "w") as f:
        f.writelines(existing_lines)
        f.write("\n".join(oauth_section) + "\n")

    print(f"🔑 Auto-provisioned OAuth credentials from {client_secret_path}")
    print(f"   Written GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to {env_path}")

    env_vars["GOOGLE_CLIENT_ID"] = client_id
    env_vars["GOOGLE_CLIENT_SECRET"] = client_secret


# ── Docker Compose Command Builder ─────────────────────────────────────────

def build_compose_files(env, agent, profile_name="", profile=None):
    """
    Build the list of docker compose file arguments based on agent type and env.

    Returns a list of "--file=..." strings.
    """
    compose_files = ["--file=docker-compose.yml"]
    env_yml = os.path.join(".", f"docker-compose.{env}.yml")
    if os.path.isfile(env_yml):
        compose_files.append(f"--file={env_yml}")
    else:
        print(f"⚠️  Warning: {env_yml} not found", file=sys.stderr)

    # Determine which agent compose files to load.
    # Prefer all active agents from the profile; fall back to the single agent param.
    agents_to_load = set()
    if profile:
        for comp in profile.get("components", []):
            if comp.get("active", False):
                comp_agent = comp.get("settings", {}).get("agent", "")
                if comp_agent:
                    agents_to_load.add(comp_agent)
    if not agents_to_load and agent:
        agents_to_load.add(agent)

    # Load agent-specific compose files
    for agent_type in sorted(agents_to_load):
        if agent_type == "core":
            # Core stack: backend + web frontend
            for agent_file in ["docker-compose.agent.core.yml", "docker-compose.agent.web.yml"]:
                agent_yml = os.path.join(".", agent_file)
                if os.path.isfile(agent_yml):
                    compose_files.append(f"--file={agent_yml}")
            # Add database for qa/prod environments (dev uses SQLite)
            if env in ("qa", "prod"):
                db_yml = os.path.join(".", "docker-compose.agent.db.yml")
                if os.path.isfile(db_yml):
                    compose_files.append(f"--file={db_yml}")
        elif agent_type == "web":
            # Standalone web UI
            web_yml = os.path.join(".", "docker-compose.agent.web.yml")
            if os.path.isfile(web_yml):
                compose_files.append(f"--file={web_yml}")
        elif agent_type == "gameagnt":
            # Standalone game extraction agent ONLY — no Core or DB services.
            # Core must be started separately (qa-core profile). The Game Agent
            # connects to Core via OAM_CORE_BACKEND_URL over the shared network.
            game_yml = os.path.join(".", "docker-compose.agent.game.yml")
            if os.path.isfile(game_yml):
                compose_files.append(f"--file={game_yml}")

    return compose_files


def stop_existing_environment(env, agent, profile_name="", profile=None):
    """
    Stop and remove existing containers for the given environment/agent.

    Ensures a clean slate before starting new containers, preventing
    issues where old containers are in a bad state (e.g., restart loops)
    and docker compose up --remove-orphans doesn't fully clean them up.
    Works for both Core (backend + web frontend + db) and Game Agent stacks.
    """
    compose_files = build_compose_files(env, agent, profile_name, profile)

    # Determine compose project name (same logic as build_compose_command)
    if profile_name and profile_name.startswith("oam-"):
        profile_filename = profile_name[4:]  # Remove "oam-" prefix (4 chars)
    elif profile_name:
        profile_filename = profile_name
    else:
        profile_filename = f"{env}-{agent}"
    project_name = f"sc-oam-app-{profile_filename}"

    # Stop existing containers
    try:
        down_cmd = ["docker", "compose"] + compose_files + ["--project-name", project_name, "down"]
        result = subprocess.run(down_cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"🛑 Stopped existing {agent} environment ({project_name})")
        # If return code is non-zero, it might mean nothing was running — that's OK
    except Exception as exc:
        print(f"⚠️  Warning: Could not stop existing {agent} environment: {exc}", file=sys.stderr)


def build_compose_command(env, agent, base_port, frontend_port, game_data, profile_name="", profile=None):
    """
    Build the docker compose up --build command based on agent type and env.

    Environment compose files (dev/qa/prod.yml) are thin composition wrappers
    — they define networks/volumes only, not services. Services come from
    agent-specific compose files:

    - agent.core.yml → backend service
    - agent.web.yml → frontend service
    - agent.game.yml → game agent service

    Returns the command as a list of strings (for subprocess).
    """
    # Determine compose project name
    # Use the profile filename stem
    # Strip "oam-" prefix if the stem starts with it
    # e.g., qa-core -> sc-oam-app-qa-core, oam-qa-complete -> sc-oam-app-qa-complete
    if profile_name and profile_name.startswith("oam-"):
        profile_filename = profile_name[4:]  # Remove "oam-" prefix (4 chars)
    elif profile_name:
        profile_filename = profile_name
    else:
        profile_filename = f"{env}-{agent}"
    project_name = f"sc-oam-app-{profile_filename}"

    # Build compose file list
    compose_files = build_compose_files(env, agent, profile_name, profile)

    # Game data env var for gameagnt
    env_vars = {}
    if agent == "gameagnt":
        env_vars["GAME_ROOT_PATH"] = "/game/data"
        if game_data:
            env_vars["GAME_DATA_HOST_PATH"] = game_data
        else:
            # Fallback: read GAME_DATA_HOST_PATH from .env.gameagent
            _game_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env.gameagent")
            if os.path.isfile(_game_env_path):
                with open(_game_env_path, "r") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("GAME_DATA_HOST_PATH="):
                            env_vars["GAME_DATA_HOST_PATH"] = line.split("=", 1)[1].strip().strip('"').strip("'")
                            break

    # Base port / frontend port
    if base_port:
        env_vars["SERVICE_BASE_PORT"] = base_port
    if frontend_port:
        env_vars["SERVICE_FRONTEND_PORT"] = frontend_port

    # Database environment variables for qa/prod (dev uses SQLite)
    if env == "qa":
        env_vars["POSTGRES_DB"] = "sc_oam_qa"
        env_vars["POSTGRES_USER"] = "oam_user"
        env_vars["POSTGRES_PASSWORD"] = "password"
        env_vars["DATABASE_URL"] = "postgresql+psycopg2://oam_user:password@db:5432/sc_oam_qa"
    elif env == "prod":
        env_vars["POSTGRES_DB"] = "sc_oam_prod"
        env_vars["POSTGRES_USER"] = "oam_user"
        env_vars["POSTGRES_PASSWORD"] = "changed_at_deployment"
        env_vars["DATABASE_URL"] = "postgresql+psycopg2://oam_user:changed_at_deployment@db:5432/sc_oam_prod"

    # OAuth credentials for Google authentication
    # These come from environment variables set by the host (e.g., via .env file)
    # and are passed through to Docker Compose. Never hardcode secrets here.
    # If not available from shell env or .env, auto-provision from
    # config/client_secret.json (Google Cloud Console download).
    _env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    for env_var in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"):
        value = os.environ.get(env_var)
        if value is None and os.path.isfile(_env_path):
            # Manually read .env as a fallback (engine.py doesn't use dotenv)
            with open(_env_path, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith(f"{env_var}="):
                        value = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
        if value:
            env_vars[env_var] = value

    # Auto-provision from config/client_secret.json if credentials still missing
    if not env_vars.get("GOOGLE_CLIENT_ID") or not env_vars.get("GOOGLE_CLIENT_SECRET"):
        _provision_oauth_credentials(env_vars)

    # Build the up command
    cmd = ["docker", "compose"] + compose_files + ["--project-name", project_name, "up", "--build", "--remove-orphans", "--detach"]

    return cmd, env_vars


# ── Duplicate Project Detection ───────────────────────────────────────────

def check_existing_game_agent(environment: str) -> str | None:
    """Check if a Game Agent compose project is already running.

    Returns the name of the running container if found, otherwise None.
    This prevents launching two Game Agent projects that would share
    the same Docker Compose project name space but with different names
    (e.g. sc-oam-app-qa-gameagent vs sc-oam-app-qa-gameagnt).
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}"],
            capture_output=True, text=True, check=True,
        )
        running = result.stdout.strip().split("\n")
        game_agents = [n for n in running if "game-agent" in n and environment in n]
        if game_agents:
            return game_agents[0]
    except subprocess.CalledProcessError:
        pass
    return None


# ── Main Entry Point ──────────────────────────────────────────────────────

def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(
        add_help=False,
        description="sc-oam-app launch engine",
    )
    parser.add_argument(
        "--profile",
        metavar="NAME",
        help="Launch profile by name (matches profiles/ NAME.json)",
    )
    parser.add_argument(
        "--game-data",
        metavar="PATH",
        help="Path to Star Citizen game data directory",
    )
    parser.add_argument(
        "--base-port",
        metavar="N",
        help="Base service port (default: 8000)",
    )
    parser.add_argument(
        "--frontend-port",
        metavar="N",
        help="Frontend service port (default: 3000)",
    )
    parser.add_argument(
        "positional",
        metavar="",
        nargs="*",
        help="Environment and agent (e.g., qa gameagnt)",
    )
    args = parser.parse_args(argv)

    profile_name = args.profile
    profile = None

    # ── Determine mode and check exclusivity ──────────────────────────────
    if profile_name:
        # Profile mode: if any CLI args also provided, error
        if args.positional or args.game_data or args.base_port or args.frontend_port:
            print("❌ Error: Profile mode and CLI arguments cannot be used together.", file=sys.stderr)
            print("Usage: engine.py --profile <name> [env agent]  OR  engine.py <env> <agent> [options]")
            sys.exit(1)
        mode = "profile"
    elif len(args.positional) >= 2:
        mode = "cli"
    else:
        print("❌ Error: Either --profile <name> or <env> <agent> must be specified.", file=sys.stderr)
        sys.exit(1)

    # ── Select profile or use CLI mode ────────────────────────────────────
    if mode == "profile":
        # ── Select profile ────────────────────────────────────────────────
        profile = select_profile(profile_name)
        if profile is None:
            print(f"❌ Error: Profile '{profile_name}' not found in profiles/ directory.", file=sys.stderr)
            print("Available profiles:")
            for p in discover_profiles():
                print(f"  --profile {p['filename'][:-5]}: {p.get('general', {}).get('description', '')}")
            sys.exit(1)

        # ── Apply profile settings ────────────────────────────────────────
        environment, agent, base_port, frontend_port, game_data = apply_profile(profile)
    else:
        # ── CLI mode ──────────────────────────────────────────────────────
        environment = args.positional[0].lower()
        agent = args.positional[1].lower()
        base_port = args.base_port or DEFAULT_BASE_PORT
        frontend_port = args.frontend_port or DEFAULT_FRONTEND_PORT
        game_data = args.game_data

        # Normalize agent type aliases: "gameagent" → "gameagnt"
        if agent == "gameagent":
            agent = "gameagnt"

    # ── Ensure Docker network ────────────────────────────────────────────
    ensured = ensure_shared_network()

    # ── Ensure stable machine-id file exists on host ─────────────────────
    # The Game Agent container mounts this file at /etc/machine-id so that
    # agent_id (UUID5 derived from machine-id) is stable across container
    # restarts. Creates it on first run if missing.
    try:
        from pathlib import Path
        import uuid
        machine_id_path = Path.home() / ".config" / "sc-oam-app" / "machine-id"
        if not machine_id_path.exists():
            machine_id_path.parent.mkdir(parents=True, exist_ok=True)
            machine_id_path.write_text(str(uuid.uuid4()) + "\n")
    except Exception:
        pass  # Non-fatal; agent will fall back to hostname if no machine-id

    # ── Stop any existing environment for this agent/environment ─────────
    stop_existing_environment(environment, agent, profile_name, profile)

    # ── Protection: Prevent duplicate Game Agent projects ----------------
    if agent == "gameagnt":
        existing = check_existing_game_agent(environment)
        if existing:
            print(
                f"❌ Error: Game Agent container already running: {existing}",
                file=sys.stderr,
            )
            print(
                f"   Stop it first or use the same compose project to manage it.",
                file=sys.stderr,
            )
            sys.exit(1)

    # ── Protection: Validate Game Data path exists on host ----------------
    if agent == "gameagnt" and game_data:
        if not os.path.isdir(game_data):
            print(
                f"❌ Error: GAME_DATA_HOST_PATH does not exist: {game_data}",
                file=sys.stderr,
            )
            print(
                "   Game Agent requires a valid Star Citizen installation directory.",
                file=sys.stderr,
            )
            sys.exit(1)
        # Check for Data.p4k in common subdirectories
        data_p4k_live = os.path.join(game_data, "LIVE", "Data.p4k")
        data_p4k_old = os.path.join(game_data, "OLD", "Data.p4k")
        if not os.path.isfile(data_p4k_live) and not os.path.isfile(data_p4k_old):
            print(
                f"⚠️  Warning: No Data.p4k found in {game_data}/LIVE or {game_data}/OLD.",
                file=sys.stderr,
            )
            print(
                "   Game Agent may not be able to register with Core.",
                file=sys.stderr,
            )

    # ── Protection: Verify Core backend is reachable before starting Game Agent
    if agent == "gameagnt":
        import urllib.request
        core_url = os.environ.get(
            "OAM_CORE_BACKEND_URL", "http://backend:8000/api"
        )
        # Check from host perspective (localhost instead of backend Docker hostname)
        host_url = core_url.replace("backend:8000", "localhost:8000").replace(
            "backend:8001", "localhost:8001"
        ).replace("backend:8002", "localhost:8002")
        try:
            urllib.request.urlopen(f"{host_url}/status", timeout=5)
        except Exception:
            print(
                f"❌ Error: Core backend not reachable at {host_url}",
                file=sys.stderr,
            )
            print(
                f"   Start Core first: ./run.sh {environment} core",
                file=sys.stderr,
            )
            sys.exit(1)

    # ── Build and run docker compose ─────────────────────────────────────
    try:
        compose_cmd, compose_env = build_compose_command(
            environment, agent, base_port, frontend_port, game_data,
            profile_name, profile,
        )
        # Merge compose environment variables with current environment
        full_env = os.environ.copy()
        full_env.update({k: str(v) for k, v in compose_env.items()})
        print(f"📦 Running: {' '.join(compose_cmd)}")
        if compose_env:
            print(f"🔧 Env: {compose_env}")
        subprocess.run(compose_cmd, check=True, env=full_env)
    except subprocess.CalledProcessError as e:
        print(f"❌ Docker compose failed with exit code {e.returncode}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("❌ Error: 'docker' command not found. Is Docker installed and in PATH?", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()