"""Agent Registration & Discovery API for OAM Core Backend.

Endpoints:
  POST   /api/agents/register        - Agent self-registers (autodiscovery)
  GET    /api/agents/list            - List all registered agents
  GET    /api/agents/{agent_id}      - Get agent details
  PUT    /api/agents/{agent_id}/heartbeat - Agent heartbeat (keep-alive)
  DELETE /api/agents/{agent_id}      - Deregister an agent
  GET    /api/agents/discover        - Manual discovery scan

  # Game Build / Version Tracking
  POST   /api/agents/builds/register         - Agent registers discovered game build
  DELETE /api/agents/builds/{build_number}   - Deregister a game build (removed/updated)
  GET    /api/agents/builds                  - List all registered game builds
  GET    /api/agents/builds/{build_number}   - Get details of a specific build
  POST   /api/agents/builds/{build_number}/assign   - Assign agent as extraction source
  GET    /api/agents/builds/{build_number}/databases      - List extracted databases
  POST   /api/agents/builds/{build_number}/databases      - Register extracted database metadata
  GET    /api/agents/builds/resolve/{build_number}   - Resolve build number to release version

Agents send heartbeats to stay registered. If an agent misses too many
heartbeats, its status is marked "stale" but the record is retained.

Game Build Tracking:
  Each Game Agent discovers the local Star Citizen installation and reports
  the build number. Core backend ensures only ONE agent is the active
  extraction source per build number. Extracted databases are tagged with
  build_number + game_version + release_version for grouping and lookup.
  Binary assets (textures, models, audio) remain on the Game Agent host
  filesystem; PostgreSQL stores only metadata + file path references.

Version Resolution (Star Citizen):
  - LIVE: Build >= 13165946 → release 4.10.3; builds below → previous releases
    (HOTFIXes are part of LIVE)
  - PTU/EPTU: Use overall game version directly (no build-to-release mapping)
  - TECH-PREVIEW: Bespoke version scheme
"""

from __future__ import annotations

import hashlib
import json
import os
import signal
import socket
import threading
import time
import uuid
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import ipaddress

import psycopg2
from psycopg2 import sql
from fastapi import APIRouter, Body, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from core.database import SessionLocal, engine
from datetime import datetime, timedelta
from api.models.agent_config import AgentConfig
from api.models.extraction_job import ExtractionJob
from api.models.extraction_database import ExtractionDatabase
from api.models.raw_entry import RawEntry, ParsedContent
from api.models.oam_record import OamRecord

from core_lib import get_env_str, get_env_int, get_env_bool, setup_logging, get_logger
logger = get_logger("api.routes.agents")
from core_lib.patch_notes import (
    resolve_build_to_release as _resolve_build_to_release,
    resolve_release_from_build,
    get_release_info,
    get_latest_live_release,
)
from core_lib.logging_manager import (
    log_operation,
    log_error,
    read_logs,
    get_log_summary as log_summary,
    _write_log_entry,
)

router = APIRouter(tags=["agents"])

# Create PostgreSQL tables on startup (agent_configs, extraction_jobs)
from core.database import Base as _CoreBase
_CoreBase.metadata.create_all(engine)

# ─── Constants ──────────────────────────────────────────────────────────

DEFAULT_HEARTBEAT_INTERVAL = 30
DEFAULT_HEARTBEAT_TIMEOUT = 10
DEFAULT_REGISTRATION_RETRY = 5
CONFIG_DIR = Path.home() / ".config" / "sc-oam-app" / "agents"

DISCOVERY_BROADCAST_PORT = 37020
DISCOVERY_BROADCAST_INTERVAL = 5
DISCOVERY_BROADCAST_TIMEOUT = 10

STALE_THRESHOLD_SECONDS = 90
STALE_PRUNE_THRESHOLD_SECONDS = int(os.getenv("STALE_PRUNE_THRESHOLD_SECONDS", "3600"))

# ─── Database Cap & Serial Extraction ───────────────────────────────────

# Maximum number of databases to keep across ALL environments.
# When a new database is registered and the cap is exceeded, the oldest
# (by extracted_at) database is pruned to make room.
MAX_DATABASES = int(os.getenv("OAM_MAX_DATABASES", "10"))

# Per-build extraction lock: only one agent can extract a given build at a time.
# Keyed by build_number -> agent_id that holds the lock.
_build_extraction_lock: Dict[int, str] = {}
_extraction_jobs: Dict[str, Any] = {}
_build_extraction_lock_lock = threading.RLock()
_extraction_jobs_lock = threading.RLock()

# ─── Agent Database Credentials ──────────────────────────────────────────
# Core creates a temporary PostgreSQL role + schema for each Game Agent
# at registration. Credentials are derived deterministically from the
# agent_id + machine_id so the same host always gets the same credentials.
# Other agents (Fleet Manager, Warehouse Manager, etc.) can query these
# schemas directly via PostgreSQL.

import hashlib
import psycopg2


def _derive_agent_db_suffix(agent_id: str) -> str:
    """Derive a short unique suffix from the agent_id for DB role/schema names."""
    if '-' in agent_id:
        return agent_id.rsplit('-', 1)[-1][:8]
    return agent_id[-8:]


def _derive_agent_db_password(machine_id: str, agent_id: str) -> str:
    """Derive a deterministic password from machine_id + agent_id."""
    password_input = f"{machine_id}:{agent_id}"
    return hashlib.sha256(password_input.encode()).hexdigest()[:32]


def _get_admin_db_url() -> str:
    """Get a PostgreSQL admin connection URL for creating roles/schemas."""
    database_url = os.getenv("DATABASE_URL", "")
    # Convert SQLAlchemy URL to psycopg2 format
    if database_url.startswith("postgresql+psycopg2://"):
        return database_url.replace("postgresql+psycopg2://", "postgresql://")
    elif database_url.startswith("postgresql://"):
        return database_url
    return "postgresql://oam_user:password@db:5432/sc_oam_qa"


def _create_agent_db_credentials(agent_id: str, machine_id: str) -> dict:
    """Create a temporary PostgreSQL role and schema for an agent.

    Creates:
    - Role: agent_<suffix> with LOGIN and derived password
    - Schema: agent_<suffix> owned by that role

    Returns dict with db_username, db_password, db_schema (or None values on failure).
    Agent can still operate via HTTP API even if DB credential creation fails.
    """
    suffix = _derive_agent_db_suffix(agent_id)
    username = f"agent_{suffix}"
    schema_name = f"agent_{suffix}"
    password = _derive_agent_db_password(machine_id, agent_id)

    try:
        conn = psycopg2.connect(_get_admin_db_url())
        conn.autocommit = True
        cur = conn.cursor()

        # Safely quote identifiers (role names, schema names can't be parameterized)
        username_id = sql.Identifier(username)
        schema_id = sql.Identifier(schema_name)
        password_lit = sql.Literal(password)

        # Create role if not exists
        cur.execute(
            sql.SQL(
                "DO $$ BEGIN "
                "IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = %s) THEN "
                "CREATE ROLE {} LOGIN PASSWORD {}; "
                "END IF; END $$;"
            ).format(username_id, password_lit),
            (username,),
        )

        # Create schema owned by the role
        cur.execute(
            sql.SQL(
                'CREATE SCHEMA IF NOT EXISTS {} AUTHORIZATION {}'
            ).format(schema_id, username_id)
        )
        cur.execute(
            sql.SQL('GRANT USAGE ON SCHEMA {} TO {}').format(schema_id, username_id)
        )
        cur.execute(
            sql.SQL('GRANT CREATE ON SCHEMA {} TO {}').format(schema_id, username_id)
        )

        cur.close()
        conn.close()

        logger.info(
            "Created DB credentials for agent %s: role=%s schema=%s",
            agent_id, username, schema_name,
        )
        return {
            "db_username": username,
            "db_password": password,
            "db_schema": schema_name,
        }
    except Exception as exc:
        logger.error(
            "Failed to create DB credentials for agent %s: %s", agent_id, exc,
            exc_info=True,
        )
        return {
            "db_username": None,
            "db_password": None,
            "db_schema": None,
        }

# ─── Star Citizen Version Resolution ────────────────────────────────────

# Build version resolution is handled by core_lib.patch_notes
# which uses data from https://starcitizen.tools/Patch_notes
# Only released versions are included (status = "released").
# Coverage starts from Star Citizen Alpha 4.0.0 (19th December 2024).

# Build numbers are incremental and never repeat, so a simple >= comparison
# can determine if a discovered build is newer, the same, or older than a
# known release.
#
# For PTU/EPTU environments: a build number greater than the latest LIVE
# release marks it as an upcoming release (e.g., PTU manifest with build
# number > 4.10.3 release = upcoming Star Citizen Alpha 5.0.0).


# ─── Agent Registry ──────────────────────────────────────────────────────────

_agents_lock = threading.RLock()
_agents: Dict[str, AgentInfo] = {}
_AGENT_REGISTRY_PATH = Path.home() / ".config" / "sc-oam-app" / "agents" / "registry.json"
_AGENT_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)

_known_agent_guids_lock = threading.RLock()


def _save_registry() -> None:
    try:
        data = {aid: info.model_dump() for aid, info in _agents.items()}
        _AGENT_REGISTRY_PATH.write_text(json.dumps(data, indent=2))
        logger.debug(
            "Registry saved: %d agent(s) persisted: %s",
            len(_agents),
            ", ".join(sorted(_agents.keys())),
        )
    except Exception:
        pass


def _load_registry() -> None:
    global _agents
    try:
        if _AGENT_REGISTRY_PATH.exists():
            data = json.loads(_AGENT_REGISTRY_PATH.read_text())
            loaded_count = 0
            for aid, info_dict in data.items():
                _agents[aid] = AgentInfo.model_validate(info_dict)
                loaded_count += 1
            logger.info(
                "Registry loaded: %d agent(s) from disk: %s",
                loaded_count,
                ", ".join(sorted(_agents.keys())),
            )
        else:
            logger.debug("Registry file does not exist, starting with empty _agents")
    except Exception as exc:
        logger.warning("Failed to load registry: %s", exc)


# Load any previously persisted agents on module import
_load_registry()


# ─── Known Agent GUID Registry (Core-Agent Identity Agreement) ─────────

# Tracks which agent GUIDs Core has agreed to. Maps agent_id -> {
#   machine_id: str,        # Hardware fingerprint from agent's /etc/machine-id
#   host: str,              # Agent's hostname/IP
#   agent_type: str,        # core | gameagnt | web | <custom>
#   first_seen: float,      # When Core first saw this GUID
#   last_seen: float,       # When Core last saw this GUID
# }
# Ensures each physical host maps to exactly one agent_id, and each agent_id
# maps to exactly one physical host. Core and Agent must reach agreement
# on the GUID before registration completes.
_known_agent_guids: Dict[str, Dict[str, Any]] = {}
_KNOWN_AGENT_GUIDS_PATH = Path.home() / ".config" / "sc-oam-app" / "agents" / "known_agent_guids.json"
_KNOWN_AGENT_GUIDS_PATH.parent.mkdir(parents=True, exist_ok=True)


def _save_known_agent_guids() -> None:
    try:
        _KNOWN_AGENT_GUIDS_PATH.write_text(json.dumps(_known_agent_guids, indent=2))
    except Exception:
        pass


def _load_known_agent_guids() -> None:
    global _known_agent_guids
    try:
        if _KNOWN_AGENT_GUIDS_PATH.exists():
            _known_agent_guids = json.loads(_KNOWN_AGENT_GUIDS_PATH.read_text())
    except Exception:
        pass


# Load any previously persisted known agent GUIDs on module import
_load_known_agent_guids()


def _generate_agent_short_name(agent_id: str) -> str:
    """Generate a short display name for an agent from its GUID.

    Format: GameAgent-{last segment of the agent_id GUID}.
    For agent_id like 'gameagnt-86610975-6969-50f6-b632-6910880732ef',
    returns 'GameAgent-6910880732ef'.
    """
    if '-' in agent_id:
        last_segment = agent_id.rsplit('-', 1)[-1]
    else:
        last_segment = agent_id[-8:]
    return f"GameAgent-{last_segment}"


# ─── Game Build Registry ───────────────────────────────────────────────
def resolve_build_to_release(build_number: int, environment: str = "LIVE") -> str:
    """Resolve a build number to a release version string.

    Delegates to core_lib.patch_notes.resolve_build_to_release.
    """
    return _resolve_build_to_release(build_number, environment)


def resolve_build_to_release_info(build_number: int, environment: str = "LIVE") -> dict:
    """Resolve a build number to full release info.

    Returns: {
        "build_number": int,
        "environment": str,
        "release_version": str,
        "release_date": str | None,
        "status": str,  # "released" | "upcoming" | "unknown"
        "is_newer_than_latest": bool,
    }
    """
    return get_release_info(build_number, environment)


# ─── Background Pruning ─────────────────────────────────────────────────

def _prune_stale_agents() -> int:
    global _agents
    now = time.time()
    to_remove: list[str] = []
    with _agents_lock:
        for agent_id, info in _agents.items():
            if info.status != "stale":
                continue
            if info.last_heartbeat is None:
                continue
            if now - info.last_heartbeat > STALE_PRUNE_THRESHOLD_SECONDS:
                to_remove.append(agent_id)
        for agent_id in to_remove:
            logger.warning(
                "Pruning stale agent %s from registry (status=%s, last_heartbeat=%s, age=%.1fs)",
                agent_id,
                info.status,
                info.last_heartbeat,
                now - info.last_heartbeat if info.last_heartbeat else None,
            )
            del _agents[agent_id]
            _save_registry()
    if to_remove:
        logger = logging.getLogger("oam.api.agents")
        logger.info("Pruned %d stale agent(s): %s", len(to_remove), ", ".join(to_remove))
    return len(to_remove)


def _prune_loop() -> None:
    while True:
        time.sleep(60)
        try:
            _prune_stale_agents()
        except Exception:
            pass


_prune_thread = threading.Thread(target=_prune_loop, daemon=True)
_prune_thread.start()


# ─── Game Build Registry ───────────────────────────────────────────────

_game_builds: Dict[int, "GameBuildInfo"] = {}
_game_builds_lock = threading.RLock()

_extraction_databases_lock = threading.RLock()
# NOTE: Extraction database registrations are stored in PostgreSQL
# (extraction_databases table) via SQLAlchemy. The in-memory dict is
# no longer used — PostgreSQL is the source of truth and survives
# container rebuilds via the production_db volume.

_build_extraction_source: Dict[int, str] = {}
_build_extraction_source_lock = threading.RLock()

# ─── Extraction Job Registry (PostgreSQL-backed) ──────────────────────────────
# Tracks extraction jobs initiated from the Frontend Control Pane.
# Jobs are stored in PostgreSQL (extraction_jobs table) so the UI can
# query progress and status in real time.
_EXTRACTION_JOBS_PATH = Path.home() / ".config" / "sc-oam-app" / "agents" / "extraction_jobs.json"
_EXTRACTION_JOBS_PATH.parent.mkdir(parents=True, exist_ok=True)


def _save_extraction_jobs() -> None:
    """No-op — extraction jobs are persisted to PostgreSQL, not JSON files."""
    pass


def _load_extraction_jobs() -> None:
    """No-op — extraction jobs are loaded from PostgreSQL on demand."""
    pass


# Keep the call for backward compatibility but it's now a no-op
_load_extraction_jobs()


# ─── Agent Configuration (PostgreSQL-backed) ─────────────────────────────
# Per-agent configuration (pause_at_transition, etc.) managed via
# GET/PUT /api/agents/{agent_id}/config. Stored in PostgreSQL
# (agent_configs table) so the UI and Agent share a single source of truth.

_AGENT_CONFIGS_PATH = Path.home() / ".config" / "sc-oam-app" / "agents" / "agent_configs.json"
_AGENT_CONFIGS_PATH.parent.mkdir(parents=True, exist_ok=True)


def _save_agent_configs() -> None:
    """No-op — agent configs are persisted to PostgreSQL, not JSON files."""
    pass


def _load_agent_configs() -> None:
    """No-op — agent configs are loaded from PostgreSQL on demand."""
    pass


# Keep the call for backward compatibility but it's now a no-op
_load_agent_configs()


def _db_session() -> Session:
    """Get a PostgreSQL database session."""
    return SessionLocal()


_GAME_BUILDS_PATH = Path.home() / ".config" / "sc-oam-app" / "agents" / "game_builds.json"
_EXTRACTION_DBS_PATH = Path.home() / ".config" / "sc-oam-app" / "agents" / "extraction_databases.json"
_GAME_BUILDS_PATH.parent.mkdir(parents=True, exist_ok=True)


def _save_game_builds() -> None:
    try:
        data = {str(bn): info.model_dump() for bn, info in _game_builds.items()}
        _GAME_BUILDS_PATH.write_text(json.dumps(data, indent=2))
    except Exception:
        pass


def _load_game_builds() -> None:
    global _game_builds
    try:
        if _GAME_BUILDS_PATH.exists():
            data = json.loads(_GAME_BUILDS_PATH.read_text())
            for bn_str, info_dict in data.items():
                _game_builds[int(bn_str)] = GameBuildInfo.model_validate(info_dict)
    except Exception:
        pass


def _save_extraction_databases() -> None:
    """No-op — extraction databases are persisted to PostgreSQL, not JSON files."""
    pass


def _load_extraction_databases() -> None:
    """No-op — extraction databases are loaded from PostgreSQL on demand."""
    pass


# Keep the call for backward compatibility but it's now a no-op
_load_game_builds()
_load_extraction_databases()


# ─── Request/Response Models ───────────────────────────────────────────

class AgentRegisterRequest(BaseModel):
    agent_id: Optional[str] = Field(None, description="Unique agent identifier (null for Core to assign)")
    agent_type: str = Field(..., description="core | gameagnt | web | <custom>")
    agent_role: str = Field(..., description="primary | extraction | frontend | <custom>")
    deploy_env: str = Field(..., description="dev | qa | prod")
    host: str = Field(..., description="Hostname or IP where agent runs")
    port: int = Field(..., description="Port the agent listens on")
    version: str = Field(default="0.1.0")
    status: str = Field(default="starting")
    capabilities: list = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    machine_id: str = Field(..., description="Hardware-level machine fingerprint (UUID5 GUID from /etc/machine-id)")


class AgentHeartbeatRequest(BaseModel):
    agent_id: str
    status: str = "running"
    capabilities: list = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentConfigRequest(BaseModel):
    pause_at_transition: Optional[bool] = Field(None, description="Pause extraction at each phase transition")
    pause_requested: Optional[bool] = Field(None, description="Request pause at next transition (UI sets this)")
    auto_extract: Optional[Dict[str, Any]] = Field(None, description="Auto-extract configuration per environment")
    game_root_path: Optional[str] = Field(None, description="Configured game root path")


class AgentConfigResponse(BaseModel):
    agent_id: str
    pause_at_transition: bool = False
    pause_requested: bool = False
    auto_extract: Dict[str, Any] = Field(default_factory=dict)
    game_root_path: Optional[str] = None
    db_username: Optional[str] = None
    db_password: Optional[str] = None
    db_schema: Optional[str] = None


class AgentListResponse(BaseModel):
    agents: list
    total: int


class AgentInfo(BaseModel):
    agent_id: str
    agent_type: str
    agent_role: str
    deploy_env: str
    host: str
    port: int
    version: str = "0.1.0"
    status: str = "starting"
    capabilities: list = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    registered_at: Optional[float] = None
    last_heartbeat: Optional[float] = None
    machine_id: Optional[str] = Field(None, description="Hardware-level machine fingerprint (UUID5 GUID from /etc/machine-id)")
    short_name: Optional[str] = Field(None, description="Short display name assigned by Core, e.g. GameAgent-<last GUID segment>")
    db_username: Optional[str] = Field(None, description="Temporary PostgreSQL role for direct DB access")
    db_password: Optional[str] = Field(None, description="Temporary PostgreSQL password for direct DB access")
    db_schema: Optional[str] = Field(None, description="Temporary PostgreSQL schema for this agent's data")


# ─── Game Build Models ─────────────────────────────────────────────────

class GameBuildInfo(BaseModel):
    build_number: int = Field(..., description="Star Citizen build number (e.g., 13165946)")
    game_version: str = Field(..., description="Game version string (e.g., '4.10.3.13165946')")
    environment: str = Field(..., description="LIVE | PTU | EPTU | TECH-PREVIEW")
    release_version: Optional[str] = Field(None, description="Resolved release version (e.g., '4.10.3')")
    release_date: Optional[str] = Field(None, description="Release date if known")
    release_status: Optional[str] = Field(None, description="Release status: released | upcoming | unknown")
    is_newer_than_latest: bool = Field(False, description="True if build is newer than latest known release")
    is_hotfix: bool = Field(False, description="HOTFIX builds are part of LIVE")
    discovered_by: str = Field(..., description="agent_id that discovered this build")
    discovered_at: float = Field(default_factory=time.time)
    last_seen: float = Field(default_factory=time.time)
    agent_count: int = Field(1, description="Number of agents reporting this build")


class BuildRegisterRequest(BaseModel):
    build_number: int = Field(..., description="Star Citizen build number")
    game_version: str = Field(..., description="Full game version string")
    environment: str = Field(..., description="LIVE | PTU | EPTU | TECH-PREVIEW")
    release_date: Optional[str] = Field(None, description="Release date if known")
    is_hotfix: bool = Field(False, description="HOTFIX builds are part of LIVE")


class BuildAssignRequest(BaseModel):
    agent_id: str = Field(..., description="Agent to assign as extraction source")
    role: str = Field("primary", description="primary | standby")


class ExtractionDatabaseRequest(BaseModel):
    agent_id: Optional[str] = Field(None, description="Agent ID that performed extraction")
    database_path: str = Field(..., description="Filesystem path to the extracted database")
    database_name: str = Field(..., description="Human-readable database name")
    database_tag: Optional[str] = Field(None, description="Database fingerprint tag: {release_version}-{environment}-{build_number}")
    job_id: Optional[str] = Field(None, description="Extraction job ID used for row partitioning")
    database_type: Optional[str] = Field("reference", description="Database type: reference, profile, log_analysis, game_config, management")
    record_counts: Dict[str, int] = Field(default_factory=dict)
    file_size_bytes: Optional[int] = Field(None)
    phase_status: Optional[List[Dict[str, Any]]] = Field(None, description="Phase status log entries from extraction")


class ExtractionDatabaseInfo(BaseModel):
    build_number: int = Field(..., description="Star Citizen build number")
    database_path: str = Field(..., description="Filesystem path to the extracted database")
    database_name: str = Field(..., description="Human-readable database name")
    environment: str = Field(..., description="LIVE | PTU | EPTU | TECH-PREVIEW")
    release_version: str = Field(..., description="Resolved release version")
    release_date: Optional[str] = Field(None, description="Release date if known")
    database_tag: str = Field(..., description="Database fingerprint tag: {release_version}-{environment}-{build_number}")
    job_id: Optional[str] = Field(None, description="Extraction job ID used for row partitioning")
    extracted_by: str = Field(..., description="agent_id that performed extraction")
    extracted_at: float = Field(default_factory=time.time)
    loaded_at: Optional[bool] = Field(None, description="Whether this database is the current Reference DB (true = open, false/null = not open)")
    record_counts: Dict[str, int] = Field(default_factory=dict, description="ships, items, blueprints, etc.")
    file_size_bytes: Optional[int] = Field(None, description="Size of the database file")
    phase_status: Optional[List[Dict[str, Any]]] = Field(None, description="Phase status log entries from extraction")
    database_type: str = Field("reference", description="Database type: reference, profile, log_analysis, game_config, management")
    is_read_only: bool = Field(True, description="Whether writes are allowed (False for reference, True for profile/log/config/management)")
    enabled: bool = Field(False, description="Whether this database is currently the active/open one")
    locked_by_agent_id: Optional[str] = Field(None, description="Which agent_id has this database open (for read-write profile/config/log dbs)")


# ─── Extraction Job Models (Control Pane) ───────────────────────────────

class ExtractionJobRequest(BaseModel):
    """Frontend request to initiate extraction on a specific agent/environment."""
    environment: str = Field(..., description="Game environment (LIVE, PTU, etc.)")
    build_number: Optional[int] = Field(None, description="Specific build number (optional, auto-resolved if omitted)")
    force: bool = Field(False, description="Force extraction even if cooldown hasn't elapsed")
    pause_at_transition: Optional[bool] = Field(None, description="Pause at each phase transition for this extraction only (overrides agent config)")
    # Phase configuration: which phases to run. Order is enforced: phase_0_dcb -> phase_1_metadata -> phase_2_content.
    # If not specified, defaults to phase_0_dcb + phase_1_metadata (metadata-only extraction).
    phase_config: Optional[Dict[str, bool]] = Field(
        None,
        description="Phase configuration dict. Keys: 'phase_0_dcb', 'phase_1_metadata', 'phase_2_content'. "
                    "If omitted, defaults to phase_0_dcb + phase_1_metadata. "
                    "Phase 2 requires phase_0_dcb and phase_1_metadata.",
    )
    # Restart mode: if True, skip phases already completed in a previous run of this job
    resume_from_completed: bool = Field(
        False,
        description="If True, skip phases already marked completed in a previous run of this job.",
    )
    # Content filter: cherry-pick which content files Phase 2 should parse.
    # Keys:
    #   path_patterns: list of glob patterns (e.g. ["*/Items/*", "*/Vehicles/*"])
    #   record_types: list of DCB record_type values (e.g. ["ItemTypeDefinition"])
    #   item_type_ids: list of SItemDefinition.Type integer values
    #   subtype_ids: list of SItemDefinition.SubType integer values
    content_filter: Optional[Dict[str, Any]] = Field(
        None,
        description="Phase 2 content filter for cherry-picking what to parse. "
                    "Keys: path_patterns, record_types, item_type_ids, subtype_ids.",
    )


class ExtractionJobInfo(BaseModel):
    """Extraction job status tracked by Core for the Control Pane."""
    job_id: str = Field(..., description="Unique job identifier")
    agent_id: str = Field(..., description="Target Game Agent ID")
    agent_type: str = Field(default="gameagnt", description="Agent type")
    environment: str = Field(..., description="Game environment being extracted")
    build_number: Optional[int] = Field(None, description="Build number being extracted")
    status: str = Field(default="pending", description="pending | running | completed | failed | cancelled")
    requested_by: str = Field(default="frontend", description="Who requested the extraction")
    requested_at: float = Field(default_factory=time.time)
    started_at: Optional[float] = Field(None, description="When extraction started")
    completed_at: Optional[float] = Field(None, description="When extraction completed")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    progress: float = Field(0.0, description="Extraction progress percentage (0-100)")
    current_phase: Optional[str] = Field(None, description="Current extraction phase")
    files_processed: int = Field(0, description="Number of p4k files processed")
    total_files: int = Field(0, description="Total p4k files to process")
    databases_created: List[str] = Field(default_factory=list, description="Database paths created")
    record_counts: Dict[str, int] = Field(default_factory=dict, description="Records per category")
    pause_at_transition: bool = Field(False, description="Pause at each phase transition for this job")
    phase_config: Optional[Dict[str, bool]] = Field(
        None,
        description="Phase configuration dict. Keys: 'phase_0_dcb', 'phase_1_metadata', 'phase_2_content'.",
    )
    completed_phases: List[str] = Field(default_factory=list, description="List of completed phase names")
    content_filter: Optional[Dict[str, Any]] = Field(
        None,
        description="Phase 2 content filter for cherry-picking what to parse.",
    )
    validate_correct: Optional[Dict[str, bool]] = Field(
        None,
        description="Validate/correct mode per phase for already-completed phases.",
    )


# ─── Agent Registration ──────────────────────────────────────────────

@router.post("/register", response_model=Dict[str, Any], summary="Register an agent (autodiscovery)")
async def register_agent(payload: AgentRegisterRequest) -> Dict[str, Any]:
    """Register an agent with Core backend.

    Core and Agent must reach agreement on the agent_id (GUID) before
    registration completes. Core tracks each agent_id -> machine_id mapping
    in the known_agent_guids registry:

    - New GUID: Core records the machine_id, host, agent_type and confirms.
    - Existing GUID with same machine_id: Core confirms and returns existing data.
    - Existing GUID with different machine_id: Core rejects with conflict —
      the agent must use a different agent_id (different host or regenerated ID).

    If agent_id is null (not provided), Core generates a UUID4 identifier,
    which the agent stores persistently for use across restarts.

    Only after agreement is reached is the agent added to the active _agents
    registry and allowed to send heartbeats.
    """
    # ── If agent_id is null, Core assigns a UUID4 identifier ───────────
    agent_id = payload.agent_id
    if agent_id is None:
        # Generate a unique ID, retrying on conflict
        max_attempts = 10
        for _ in range(max_attempts):
            candidate = str(uuid.uuid4())
            conflict = False
            with _known_agent_guids_lock:
                for existing_id, existing_info in _known_agent_guids.items():
                    if existing_info.get("machine_id") == payload.machine_id:
                        conflict = True
                        break
            if not conflict:
                agent_id = candidate
                break
        if agent_id is None:
            # All attempts conflicted — fall back to machine-id-based UUID
            agent_id = f"gameagnt-{uuid.uuid5(uuid.UUID('7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c'), payload.machine_id)}"
    payload.agent_id = agent_id

    with _known_agent_guids_lock:
        existing = _known_agent_guids.get(payload.agent_id)

        # Prevent multiple Game Agents on the same host (same machine_id)
        if payload.agent_type == "gameagnt":
            for existing_agent_id, existing_info in _known_agent_guids.items():
                if existing_agent_id != payload.agent_id and existing_info.get("machine_id") == payload.machine_id:
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "status": "conflict",
                            "agent_id": payload.agent_id,
                            "existing_agent_id": existing_agent_id,
                            "message": (
                                f"Agent ID '{payload.agent_id}' cannot be registered because "
                                f"another agent ('{existing_agent_id}') is already registered "
                                f"on this host (machine_id={payload.machine_id[:8]}...). "
                                f"Only one Game Agent per host is allowed."
                            ),
                        },
                    )

        if existing is None:
            # New GUID — record it
            _known_agent_guids[payload.agent_id] = {
                "machine_id": payload.machine_id,
                "host": payload.host,
                "agent_type": payload.agent_type,
                "first_seen": time.time(),
                "last_seen": time.time(),
            }
            _save_known_agent_guids()
            agreement = "confirmed_new"
        elif existing["machine_id"] == payload.machine_id:
            # Same GUID, same host — confirm existing agreement
            existing["last_seen"] = time.time()
            existing["host"] = payload.host
            _save_known_agent_guids()
            agreement = "confirmed_existing"
        else:
            # Same GUID, different host — conflict
            raise HTTPException(
                status_code=409,
                detail={
                    "status": "conflict",
                    "agent_id": payload.agent_id,
                    "message": (
                        f"Agent ID '{payload.agent_id}' is already registered to "
                        f"a different host (machine_id={existing['machine_id'][:8]}...). "
                        f"Your machine_id={payload.machine_id[:8]}... does not match. "
                        f"Use a different agent_id or OAM_AGENT_ID."
                    ),
                },
            )

    info = AgentInfo(
        agent_id=payload.agent_id,
        agent_type=payload.agent_type,
        agent_role=payload.agent_role,
        deploy_env=payload.deploy_env,
        host=payload.host,
        port=payload.port,
        version=payload.version,
        status=payload.status,
        capabilities=payload.capabilities,
        metadata=payload.metadata,
        registered_at=time.time(),
        last_heartbeat=time.time(),
        machine_id=payload.machine_id,
        short_name=_generate_agent_short_name(payload.agent_id),
    )

    # Create PostgreSQL credentials for Game Agents so they can write
    # extracted data directly to PostgreSQL (consumable by other agents)
    db_creds = {}
    if payload.agent_type == "gameagnt":
        logger.info(
            "Creating DB credentials for gameagnt agent_id=%s machine_id=%s",
            payload.agent_id, payload.machine_id,
        )
        db_creds = _create_agent_db_credentials(payload.agent_id, payload.machine_id)
        logger.info(
            "DB credentials result for %s: username=%s schema=%s",
            payload.agent_id,
            db_creds.get("db_username"),
            db_creds.get("db_schema"),
        )
        info.db_username = db_creds.get("db_username")
        info.db_password = db_creds.get("db_password")
        info.db_schema = db_creds.get("db_schema")

    with _agents_lock:
        _agents[payload.agent_id] = info
        _save_registry()
        logger.info(
            "Agent added to _agents registry: agent_id=%s type=%s role=%s host=%s port=%d machine_id=%s total_agents=%d",
            payload.agent_id,
            payload.agent_type,
            payload.agent_role,
            payload.host,
            payload.port,
            payload.machine_id[:8] if payload.machine_id else "unknown",
            len(_agents),
        )

    return {
        "status": "registered",
        "agreement": agreement,
        "agent_id": payload.agent_id,
        "message": f"Agent '{payload.agent_id}' ({payload.agent_type}) registered",
        "db_username": db_creds.get("db_username"),
        "db_password": db_creds.get("db_password"),
        "db_schema": db_creds.get("db_schema"),
    }


# ─── Game Build Endpoints ──────────────────────────────────────────────

@router.post("/builds/register", response_model=Dict[str, Any], summary="Register a discovered game build")
async def register_game_build(payload: BuildRegisterRequest, agent_id: Optional[str] = None) -> Dict[str, Any]:
    release_info = resolve_build_to_release_info(payload.build_number, payload.environment)
    with _game_builds_lock:
        existing = _game_builds.get(payload.build_number)
        if existing:
            existing.last_seen = time.time()
            existing.agent_count += 1
            existing.game_version = payload.game_version
            existing.environment = payload.environment
            existing.release_version = release_info["release_version"]
            existing.release_date = payload.release_date or release_info.get("release_date") or existing.release_date
            existing.release_status = release_info.get("status") or existing.release_status
            existing.is_newer_than_latest = release_info.get("is_newer_than_latest", False) or existing.is_newer_than_latest
            existing.is_hotfix = payload.is_hotfix or existing.is_hotfix
            _save_game_builds()
        else:
            build_info = GameBuildInfo(
                build_number=payload.build_number,
                game_version=payload.game_version,
                environment=payload.environment,
                release_version=release_info["release_version"],
                release_date=payload.release_date or release_info.get("release_date"),
                release_status=release_info.get("status"),
                is_newer_than_latest=release_info.get("is_newer_than_latest", False),
                is_hotfix=payload.is_hotfix,
                discovered_by=agent_id or "unknown",
            )
            _game_builds[payload.build_number] = build_info
            _save_game_builds()
    return {
        "status": "registered",
        "build_number": payload.build_number,
        "game_version": payload.game_version,
        "release_version": release_info["release_version"],
        "release_date": release_info.get("release_date"),
        "release_status": release_info.get("status"),
        "is_newer_than_latest": release_info.get("is_newer_than_latest", False),
        "environment": payload.environment,
        "message": f"Build {payload.build_number} registered as {release_info['release_version']}",
    }


@router.get("/builds", response_model=Dict[str, Any], summary="List all registered game builds")
async def list_game_builds() -> Dict[str, Any]:
    with _game_builds_lock:
        builds = [b.model_dump() for b in _game_builds.values()]
    return {"builds": builds, "total": len(builds)}


@router.get("/builds/{build_number}", response_model=Dict[str, Any], summary="Get details of a specific build")
async def get_game_build(build_number: int) -> Dict[str, Any]:
    with _game_builds_lock:
        build = _game_builds.get(build_number)
    if not build:
        raise HTTPException(status_code=404, detail=f"Build {build_number} not found")
    return build.model_dump()


@router.delete("/builds/{build_number}", response_model=Dict[str, Any], summary="Deregister a game build")
async def deregister_game_build(
    build_number: int,
    agent_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Deregister a game build from Core backend.

    Called by Game Agent when a build is no longer available on its host
    (e.g., after a game patch removed an environment, or the build number
    changed for an environment).

    Also unassigns any extraction source assignment for this build.
    """
    with _game_builds_lock:
        build = _game_builds.get(build_number)
        if not build:
            raise HTTPException(status_code=404, detail=f"Build {build_number} not found")

        # Optional: only allow the discovering agent to deregister
        # For now, allow any registered agent to deregister (simpler operational model)
        del _game_builds[build_number]
        _save_game_builds()

    # Unassign extraction source if this agent was assigned
    with _build_extraction_source_lock:
        if build_number in _build_extraction_source:
            del _build_extraction_source[build_number]

    return {
        "status": "deregistered",
        "build_number": build_number,
        "message": f"Build {build_number} deregistered from Core",
    }


@router.get("/builds/resolve/{build_number}", response_model=Dict[str, Any], summary="Resolve build number to release version")
async def resolve_build(build_number: int, environment: str = "LIVE") -> Dict[str, Any]:
    release_info = resolve_build_to_release_info(build_number, environment)
    return release_info


# ─── Database Management (Load / Switch / Delete) ──────────────────────

@router.delete("/builds/{build_number}/databases/{database_name}", response_model=Dict[str, Any], summary="Delete an extracted database")
async def delete_extracted_database(build_number: int, database_name: str) -> Dict[str, Any]:
    """Delete an extracted database for a build, including all its data rows.

    A delete job record is created in job history to track the deletion.
    """
    import uuid
    delete_job_id = f"delete-{uuid.uuid4().hex[:12]}"

    with _game_builds_lock:
        build = _game_builds.get(build_number)
    if not build:
        raise HTTPException(status_code=404, detail=f"Build {build_number} not found")

    db = _db_session()
    try:
        from sqlalchemy import text

        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
        if db_row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Database '{database_name}' not found for build {build_number}",
            )

        # ── Create the delete job record ──
        db_job = ExtractionJob(
            job_id=delete_job_id,
            agent_id="frontend",
            agent_type="web",
            environment=db_row.environment,
            build_number=build_number,
            status="running",
            requested_by="frontend",
            requested_at=time.time(),
            progress=0.0,
            files_processed=0,
            total_files=0,
            current_phase="deleting",
            databases_created=json.dumps([database_name]),
            record_counts=json.dumps({}),
        )
        db.add(db_job)
        db.flush()

        # Capture job_id for data row deletion
        job_id = db_row.job_id or db_row.database_tag

        # Delete all data rows matching this database's job_id across all data tables
        raw_count = 0
        parsed_count = 0
        oam_count = 0
        if job_id:
            raw_result = db.execute(text(f'DELETE FROM raw_entries WHERE COALESCE(job_id, database_tag) = :job_id'), {
                "job_id": job_id
            })
            raw_count = raw_result.rowcount
            parsed_result = db.execute(text(f'DELETE FROM parsed_content WHERE COALESCE(job_id, database_tag) = :job_id'), {
                "job_id": job_id
            })
            parsed_count = parsed_result.rowcount
            oam_result = db.execute(text(f'DELETE FROM oam_records WHERE COALESCE(job_id, database_tag) = :job_id'), {
                "job_id": job_id
            })
            oam_count = oam_result.rowcount

        # Delete the ExtractionDatabase registration
        db.delete(db_row)

        # Mark the delete job as completed
        db_job.status = "completed"
        db_job.completed_at = time.time()
        db_job.progress = 100.0
        db_job.current_phase = "delete_complete"
        db_job.record_counts = json.dumps({
            "raw_entries_deleted": raw_count,
            "parsed_content_deleted": parsed_count,
            "oam_records_deleted": oam_count,
        })

        db.commit()
    finally:
        db.close()

    return {
        "status": "deleted",
        "build_number": build_number,
        "database_name": database_name,
        "job_id": delete_job_id,
        "raw_entries_deleted": raw_count,
        "parsed_content_deleted": parsed_count,
        "oam_records_deleted": oam_count,
        "message": f"Database '{database_name}' deleted via job {delete_job_id}",
    }


@router.post("/database/purge-all", response_model=Dict[str, Any], summary="Purge all reference database tables")
async def purge_all_databases() -> Dict[str, Any]:
    """Delete ALL data rows from raw_entries, parsed_content, oam_records, all ExtractionDatabase registrations, and all extraction job history.
    
    Job history is purged as well since completed/failed jobs reference databases that no longer exist,
    leaving orphaned records with no data to back them up.
    
    A purge job record is created first so the purge operation itself is tracked in job history.
    """
    import uuid
    purge_job_id = f"purge-{uuid.uuid4().hex[:12]}"

    db = _db_session()
    try:
        from sqlalchemy import text

        # ── Create the purge job record BEFORE deleting all jobs ──
        # This ensures the purge operation itself appears in job history
        db_job = ExtractionJob(
            job_id=purge_job_id,
            agent_id="frontend",
            agent_type="web",
            environment="all",
            build_number=None,
            status="running",
            requested_by="frontend",
            requested_at=time.time(),
            progress=0.0,
            files_processed=0,
            total_files=0,
            current_phase="purging",
            databases_created=json.dumps([]),
            record_counts=json.dumps({}),
        )
        db.add(db_job)
        db.flush()

        # Delete all data rows from data tables
        raw_result = db.execute(text('DELETE FROM raw_entries'))
        parsed_result = db.execute(text('DELETE FROM parsed_content'))
        oam_result = db.execute(text('DELETE FROM oam_records'))

        # Delete all extraction job history (orphaned after database purge)
        # Note: the purge_job we just inserted will also be deleted here,
        # so we re-insert it after the deletion
        jobs_result = db.execute(text('DELETE FROM extraction_jobs'))

        # Re-insert the purge job record so it survives as the last job in history
        db.add(ExtractionJob(
            job_id=purge_job_id,
            agent_id="frontend",
            agent_type="web",
            environment="all",
            build_number=None,
            status="completed",
            requested_by="frontend",
            requested_at=time.time(),
            completed_at=time.time(),
            progress=100.0,
            files_processed=0,
            total_files=0,
            current_phase="purge_complete",
            databases_created=json.dumps([]),
            record_counts=json.dumps({
                "raw_entries_deleted": raw_result.rowcount,
                "parsed_content_deleted": parsed_result.rowcount,
                "oam_records_deleted": oam_result.rowcount,
                "jobs_deleted": jobs_result.rowcount,
            }),
        ))

        # Delete all ExtractionDatabase registrations
        db_count = db.query(ExtractionDatabase).delete()

        db.commit()
    finally:
        db.close()

    return {
        "status": "purged",
        "raw_entries_deleted": raw_result.rowcount,
        "parsed_content_deleted": parsed_result.rowcount,
        "oam_records_deleted": oam_result.rowcount,
        "jobs_deleted": jobs_result.rowcount,
        "databases_deleted": db_count,
        "purge_job_id": purge_job_id,
        "message": f"Purged all reference databases: {raw_result.rowcount} raw_entries, {parsed_result.rowcount} parsed_content, {oam_result.rowcount} oam_records, {jobs_result.rowcount} jobs, {db_count} database registrations (tracked as job {purge_job_id})",
    }


@router.get("/databases/compare", response_model=Dict[str, Any], summary="Compare two extracted databases")
async def compare_databases(
    build_number_a: int,
    database_name_a: str,
    build_number_b: int,
    database_name_b: str,
) -> Dict[str, Any]:
    """Compare two extracted databases table-by-table.

    Returns row counts, added/removed rows, and per-row differences for
    raw_entries, parsed_content, and oam_records tables.
    """
    from sqlalchemy import text

    db = _db_session()
    try:
        # Look up both databases
        db_a = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number_a,
            ExtractionDatabase.database_name == database_name_a,
        ).first()
        db_b = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number_b,
            ExtractionDatabase.database_name == database_name_b,
        ).first()

        if db_a is None:
            raise HTTPException(
                status_code=404,
                detail=f"Database '{database_name_a}' not found for build {build_number_a}",
            )
        if db_b is None:
            raise HTTPException(
                status_code=404,
                detail=f"Database '{database_name_b}' not found for build {build_number_b}",
            )

        job_id_a = db_a.job_id or db_a.database_tag
        job_id_b = db_b.job_id or db_b.database_tag

        tables = ["raw_entries", "parsed_content", "oam_records"]
        comparison = {}

        for table_name in tables:
            # Row counts per database
            count_a = db.execute(
                text(f'SELECT COUNT(*) FROM "{table_name}" WHERE COALESCE(job_id, database_tag) = :job_id'),
                {"job_id": job_id_a},
            ).scalar()
            count_b = db.execute(
                text(f'SELECT COUNT(*) FROM "{table_name}" WHERE COALESCE(job_id, database_tag) = :job_id'),
                {"job_id": job_id_b},
            ).scalar()

            # Get primary key columns for this table
            pk_cols = _get_primary_key_columns(db, table_name)

            # Find rows in A but not in B (added in A)
            pk_list_a = ", ".join(pk_cols)
            pk_list_b = ", ".join(pk_cols)
            where_a = " AND ".join([f"a.{c} = b.{c}" for c in pk_cols])
            where_a_filter = " AND ".join([f"a.{c} IS NOT NULL" for c in pk_cols])

            only_in_a = db.execute(
                text(f"""
                    SELECT COUNT(*) FROM "{table_name}" a
                    LEFT JOIN "{table_name}" b ON {where_a} AND b.job_id = :job_id_b
                    WHERE COALESCE(a.job_id, a.database_tag) = :job_id_a
                    AND b.job_id IS NULL
                """),
                {"job_id_a": job_id_a, "job_id_b": job_id_b},
            ).scalar()

            only_in_b = db.execute(
                text(f"""
                    SELECT COUNT(*) FROM "{table_name}" b
                    LEFT JOIN "{table_name}" a ON {where_a} AND a.job_id = :job_id_a
                    WHERE COALESCE(b.job_id, b.database_tag) = :job_id_b
                    AND a.job_id IS NULL
                """),
                {"job_id_a": job_id_a, "job_id_b": job_id_b},
            ).scalar()

            comparison[table_name] = {
                "count_a": count_a,
                "count_b": count_b,
                "count_diff": (count_b or 0) - (count_a or 0),
                "only_in_a": only_in_a or 0,
                "only_in_b": only_in_b or 0,
                "common": max(0, (count_a or 0) - (only_in_a or 0)),
            }

        return {
            "status": "compared",
            "database_a": {
                "build_number": build_number_a,
                "database_name": database_name_a,
                "job_id": job_id_a,
            },
            "database_b": {
                "build_number": build_number_b,
                "database_name": database_name_b,
                "job_id": job_id_b,
            },
            "tables": comparison,
        }
    finally:
        db.close()


def _get_primary_key_columns(db, table_name: str) -> list:
    """Get primary key column names for a table."""
    from sqlalchemy import text
    result = db.execute(
        text("""
            SELECT column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_name = kcu.table_name
            WHERE tc.table_name = :table_name
              AND tc.constraint_type = 'PRIMARY KEY'
            ORDER BY kcu.ordinal_position
        """),
        {"table_name": table_name},
    ).fetchall()
    return [row[0] for row in result]




@router.post("/builds/{build_number}/databases/{database_name}/load", response_model=Dict[str, Any], summary="Load/switch to an extracted database")
async def load_extracted_database(build_number: int, database_name: str) -> Dict[str, Any]:
    """Mark a database as the active/loaded database for a build.

    Only one database can be enabled/open at any given time across ALL
    environments and types. Loading a database disables any previously
    enabled database and records the requesting agent as the lock holder.
    """
    with _game_builds_lock:
        build = _game_builds.get(build_number)
    if not build:
        raise HTTPException(status_code=404, detail=f"Build {build_number} not found")

    db = _db_session()
    try:
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
        if db_row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Database '{database_name}' not found for build {build_number}",
            )

        # ── Mark this database as enabled/open FIRST ──
        # Set loaded_at = True on this database before disabling others, to
        # avoid any SQLAlchemy flush-order race where the bulk UPDATE below
        # could overwrite loaded_at back to None.
        db_row.loaded_at = True
        db_row.enabled = True
        db_row.locked_by_agent_id = None  # Will be set by the agent when it opens

        # ── Disable all OTHER databases (only one can be open at a time) ──
        # Exclude this database from the bulk UPDATE so its loaded_at = True
        # is preserved.
        db.query(ExtractionDatabase).filter(
            ExtractionDatabase.id != db_row.id,
            ExtractionDatabase.enabled == True  # noqa: E712
        ).update({
            ExtractionDatabase.enabled: False,
            ExtractionDatabase.loaded_at: None,
            ExtractionDatabase.locked_by_agent_id: None,
        })

        db.commit()
        db.refresh(db_row)
        database_path = db_row.database_path
    finally:
        db.close()

    return {
        "status": "loaded",
        "build_number": build_number,
        "database_name": database_name,
        "database_path": database_path,
        "message": f"Database '{database_name}' loaded for build {build_number}",
    }


@router.delete("/builds/{build_number}/databases/{database_name}/close", response_model=Dict[str, Any], summary="Close/unload an extracted database")
async def close_extracted_database(build_number: int, database_name: str) -> Dict[str, Any]:
    """Mark a database as closed/unloaded.

    Clears the loaded_at and enabled flags so the database is no longer
    considered the active/open database. Any previously-set lock holder
    is also cleared.
    """
    with _game_builds_lock:
        build = _game_builds.get(build_number)
    if not build:
        raise HTTPException(status_code=404, detail=f"Build {build_number} not found")

    db = _db_session()
    try:
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
        if db_row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Database '{database_name}' not found for build {build_number}",
            )

        # ── Clear the open/loaded state ──
        db_row.loaded_at = None
        db_row.enabled = False
        db_row.locked_by_agent_id = None
        db.commit()
        db.refresh(db_row)
    finally:
        db.close()

    return {
        "status": "closed",
        "build_number": build_number,
        "database_name": database_name,
        "message": f"Database '{database_name}' closed for build {build_number}",
    }


# ─── Database Backup / Restore ──────────────────────────────────────────

BACKUP_DIR = Path.home() / ".config" / "sc-oam-app" / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/builds/{build_number}/databases/{database_name}/backup", response_model=Dict[str, Any], summary="Backup a database to SQLite file")
async def backup_database(build_number: int, database_name: str) -> Dict[str, Any]:
    """Export a database's data from PostgreSQL to an SQLite file on the host filesystem."""
    db = _db_session()
    try:
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
        if db_row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Database '{database_name}' not found for build {build_number}",
            )

        tag = db_row.database_tag
        source_job_id = db_row.job_id

        if not tag and not source_job_id:
            raise HTTPException(status_code=400, detail="Database has no tag or job_id — cannot backup")

        # ── Create a new backup job in the job history ──
        backup_job_id = f"backup-{uuid.uuid4().hex[:12]}"
        db_job = ExtractionJob(
            job_id=backup_job_id,
            agent_id="frontend",
            agent_type="web",
            environment=db_row.environment,
            build_number=build_number,
            status="running",
            requested_by="frontend",
            requested_at=time.time(),
            progress=0.0,
            files_processed=0,
            total_files=0,
            current_phase="backing_up",
            databases_created=json.dumps([database_name]),
            record_counts=json.dumps({}),
        )
        db.add(db_job)
        db.flush()

        # Use job_id for data table queries (data is partitioned by job_id), fall back to database_tag
        filter_column = 'job_id' if source_job_id else 'database_tag'
        filter_value = source_job_id if source_job_id else tag

        import tempfile

        backup_file = BACKUP_DIR / f"{tag or backup_job_id}.sqlite"
        if backup_file.exists():
            backup_file.unlink()

        conn = sqlite3.connect(str(backup_file))
        cur = conn.cursor()

        # Create tables matching PostgreSQL schema
        cur.execute("""CREATE TABLE IF NOT EXISTS raw_entries (
            id INTEGER,
            job_id TEXT,
            database_tag TEXT,
            file_path TEXT,
            compressed_size INTEGER,
            file_size INTEGER,
            source_file TEXT,
            PRIMARY KEY (file_path, source_file, job_id)
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS parsed_content (
            id INTEGER,
            job_id TEXT,
            database_tag TEXT,
            file_path TEXT,
            content_type TEXT,
            root_tag TEXT,
            element_count INTEGER,
            content_length INTEGER,
            parse_error TEXT,
            extracted_fields TEXT,
            PRIMARY KEY (file_path, job_id)
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS oam_records (
            record_guid TEXT,
            job_id TEXT,
            database_tag TEXT,
            record_type TEXT,
            item_type_id INTEGER,
            subtype_id INTEGER,
            size_tier TEXT,
            grade_tier TEXT,
            manufacturer TEXT,
            tags TEXT,
            p4k_path TEXT,
            p4k_entry_hash TEXT,
            handle_tag TEXT,
            is_valid INTEGER,
            ingest_timestamp TEXT,
            PRIMARY KEY (record_guid, job_id)
        )""")

        from sqlalchemy import text

        # Copy raw_entries — filter by job_id (data is partitioned by job_id)
        raw_rows = db.execute(text(f"SELECT id, job_id, database_tag, file_path, compressed_size, file_size, source_file FROM raw_entries WHERE {filter_column} = :val"), {"val": filter_value}).fetchall()
        cur.executemany("INSERT OR REPLACE INTO raw_entries VALUES (?,?,?,?,?,?,?)", raw_rows)

        # Copy parsed_content
        parsed_rows = db.execute(text(f"SELECT id, job_id, database_tag, file_path, content_type, root_tag, element_count, content_length, parse_error, extracted_fields FROM parsed_content WHERE {filter_column} = :val"), {"val": filter_value}).fetchall()
        cur.executemany("INSERT OR REPLACE INTO parsed_content VALUES (?,?,?,?,?,?,?,?,?,?)", parsed_rows)

        # Copy oam_records
        oam_rows = db.execute(text(f"SELECT record_guid, job_id, database_tag, record_type, item_type_id, subtype_id, size_tier, grade_tier, manufacturer, tags, p4k_path, p4k_entry_hash, handle_tag, is_valid, ingest_timestamp FROM oam_records WHERE {filter_column} = :val"), {"val": filter_value}).fetchall()
        cur.executemany("INSERT OR REPLACE INTO oam_records VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", oam_rows)

        conn.commit()
        conn.close()

        # Mark the backup job as completed
        db_job.status = "completed"
        db_job.completed_at = time.time()
        db_job.progress = 100.0
        db_job.current_phase = "backup_complete"
        db_job.record_counts = json.dumps({
            "raw": len(raw_rows),
            "parsed_content": len(parsed_rows),
            "oam_records": len(oam_rows),
        })
        db.commit()

        file_size = backup_file.stat().st_size

        return {
            "status": "backed_up",
            "build_number": build_number,
            "database_name": database_name,
            "database_tag": tag,
            "job_id": backup_job_id,
            "backup_file": str(backup_file),
            "file_size_bytes": file_size,
            "raw_entries": len(raw_rows),
            "parsed_content": len(parsed_rows),
            "oam_records": len(oam_rows),
            "message": f"Database '{database_name}' backed up via job {backup_job_id} to {backup_file} ({file_size:,} bytes)",
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")
    finally:
        db.close()


@router.post("/builds/{build_number}/databases/{database_name}/restore", response_model=Dict[str, Any], summary="Restore a database from SQLite file")
async def restore_database(build_number: int, database_name: str, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """Import a database from an SQLite backup file into PostgreSQL.

    If the database_tag already exists in PostgreSQL, its data is overwritten.
    Otherwise, a new ExtractionDatabase registration is created.
    """
    backup_file_path = payload.get("backup_file")
    if not backup_file_path:
        raise HTTPException(status_code=400, detail="backup_file path is required")

    backup_file = Path(backup_file_path)
    if not backup_file.exists():
        raise HTTPException(status_code=404, detail=f"Backup file not found: {backup_file_path}")

    import sqlite3

    conn = sqlite3.connect(str(backup_file))
    cur = conn.cursor()

    # Read all data from SQLite
    raw_rows = cur.execute("SELECT id, job_id, database_tag, file_path, compressed_size, file_size, source_file FROM raw_entries").fetchall()
    parsed_rows = cur.execute("SELECT id, job_id, database_tag, file_path, content_type, root_tag, element_count, content_length, parse_error, extracted_fields FROM parsed_content").fetchall()
    oam_rows = cur.execute("SELECT record_guid, job_id, database_tag, record_type, item_type_id, subtype_id, size_tier, grade_tier, manufacturer, tags, p4k_path, p4k_entry_hash, handle_tag, is_valid, ingest_timestamp FROM oam_records").fetchall()
    conn.close()

    if not raw_rows and not parsed_rows and not oam_rows:
        raise HTTPException(status_code=400, detail="Backup file contains no data")

    # Determine database_tag and source job_id from the data
    tag = None
    source_job_id = None
    for row in raw_rows + parsed_rows + oam_rows:
        if row[2]:  # database_tag is index 2
            tag = row[2]
        if row[1]:  # job_id is index 1
            source_job_id = row[1]
        if tag and source_job_id:
            break
    if not tag and not source_job_id:
        raise HTTPException(status_code=400, detail="Backup file has no database_tag or job_id — cannot restore")
    if not tag:
        tag = source_job_id  # Use job_id as tag if no database_tag

    # ── Create a new restore job in the job history ──
    import uuid
    restore_job_id = f"restore-{uuid.uuid4().hex[:12]}"

    db = _db_session()
    try:
        from sqlalchemy import text

        # Create the restore job record
        db_job = ExtractionJob(
            job_id=restore_job_id,
            agent_id="frontend",
            agent_type="web",
            environment="restored",
            build_number=build_number,
            status="running",
            requested_by="frontend",
            requested_at=time.time(),
            progress=0.0,
            files_processed=0,
            total_files=len(raw_rows) + len(parsed_rows) + len(oam_rows),
            current_phase="restoring",
            databases_created=json.dumps([database_name]),
            record_counts=json.dumps({
                "raw": len(raw_rows),
                "parsed_content": len(parsed_rows),
                "oam_records": len(oam_rows),
            }),
        )
        db.add(db_job)
        db.flush()

        # Check if database already exists
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()

        is_new = db_row is None
        if is_new:
            db_row = ExtractionDatabase(
                build_number=build_number,
                database_path=f"postgresql://restored/{tag}",
                database_name=database_name,
                environment="restored",
                release_version="unknown",
                database_tag=tag,
                job_id=restore_job_id,
                extracted_by="restore",
                extracted_at=time.time(),
                sqlite_cache_path=str(backup_file),
                loaded_at=None,
                record_counts={},
                file_size_bytes=backup_file.stat().st_size,
                phase_status=None,
                database_type="reference",
                is_read_only=True,
                enabled=False,
                locked_by_agent_id=None,
            )
            db.add(db_row)
            db.flush()
        else:
            # Overwrite: delete existing data for this tag or job_id
            filter_col = 'job_id' if source_job_id else 'database_tag'
            filter_val = source_job_id if source_job_id else tag
            db.execute(text(f"DELETE FROM raw_entries WHERE {filter_col} = :val"), {"val": filter_val})
            db.execute(text(f"DELETE FROM parsed_content WHERE {filter_col} = :val"), {"val": filter_val})
            db.execute(text(f"DELETE FROM oam_records WHERE {filter_col} = :val"), {"val": filter_val})
            db_row.sqlite_cache_path = str(backup_file)
            db_row.file_size_bytes = backup_file.stat().st_size
            db_row.record_counts = {}
            db_row.database_tag = tag
            db_row.job_id = restore_job_id
            db.flush()

        # Insert raw_entries with the NEW restore job_id
        for row in raw_rows:
            db.execute(text("""INSERT INTO raw_entries (id, job_id, database_tag, file_path, compressed_size, file_size, source_file)
                VALUES (:id, :job_id, :database_tag, :file_path, :compressed_size, :file_size, :source_file)
                ON CONFLICT (file_path, source_file, job_id) DO UPDATE SET
                    id = EXCLUDED.id,
                    job_id = EXCLUDED.job_id,
                    compressed_size = EXCLUDED.compressed_size,
                    file_size = EXCLUDED.file_size,
                    source_file = EXCLUDED.source_file"""),
                {"id": row[0], "job_id": restore_job_id, "database_tag": row[2], "file_path": row[3],
                 "compressed_size": row[4], "file_size": row[5], "source_file": row[6]})

        # Insert parsed_content with the NEW restore job_id
        for row in parsed_rows:
            db.execute(text("""INSERT INTO parsed_content (id, job_id, database_tag, file_path, content_type, root_tag, element_count, content_length, parse_error, extracted_fields)
                VALUES (:id, :job_id, :database_tag, :file_path, :content_type, :root_tag, :element_count, :content_length, :parse_error, :extracted_fields)
                ON CONFLICT (file_path, job_id) DO UPDATE SET
                    id = EXCLUDED.id,
                    job_id = EXCLUDED.job_id,
                    content_type = EXCLUDED.content_type,
                    root_tag = EXCLUDED.root_tag,
                    element_count = EXCLUDED.element_count,
                    content_length = EXCLUDED.content_length,
                    parse_error = EXCLUDED.parse_error,
                    extracted_fields = EXCLUDED.extracted_fields"""),
                {"id": row[0], "job_id": restore_job_id, "database_tag": row[2], "file_path": row[3],
                 "content_type": row[4], "root_tag": row[5], "element_count": row[6],
                 "content_length": row[7], "parse_error": row[8], "extracted_fields": row[9]})

        # Insert oam_records with the NEW restore job_id
        for row in oam_rows:
            db.execute(text("""INSERT INTO oam_records (record_guid, job_id, database_tag, record_type, item_type_id, subtype_id, size_tier, grade_tier, manufacturer, tags, p4k_path, p4k_entry_hash, handle_tag, is_valid, ingest_timestamp)
                VALUES (:record_guid, :job_id, :database_tag, :record_type, :item_type_id, :subtype_id, :size_tier, :grade_tier, :manufacturer, :tags, :p4k_path, :p4k_entry_hash, :handle_tag, :is_valid, :ingest_timestamp)
                ON CONFLICT (record_guid, job_id) DO UPDATE SET
                    record_type = EXCLUDED.record_type,
                    item_type_id = EXCLUDED.item_type_id,
                    subtype_id = EXCLUDED.subtype_id,
                    size_tier = EXCLUDED.size_tier,
                    grade_tier = EXCLUDED.grade_tier,
                    manufacturer = EXCLUDED.manufacturer,
                    tags = EXCLUDED.tags,
                    p4k_path = EXCLUDED.p4k_path,
                    p4k_entry_hash = EXCLUDED.p4k_entry_hash,
                    handle_tag = EXCLUDED.handle_tag,
                    is_valid = EXCLUDED.is_valid,
                    ingest_timestamp = EXCLUDED.ingest_timestamp"""),
                {"record_guid": str(row[0]), "job_id": restore_job_id, "database_tag": row[2],
                 "record_type": row[3], "item_type_id": row[4], "subtype_id": row[5],
                 "size_tier": row[6], "grade_tier": row[7], "manufacturer": row[8],
                 "tags": row[9], "p4k_path": row[10], "p4k_entry_hash": row[11],
                 "handle_tag": row[12], "is_valid": row[13], "ingest_timestamp": row[14]})

        # Mark the restore job as completed
        db_job.status = "completed"
        db_job.completed_at = time.time()
        db_job.progress = 100.0
        db_job.current_phase = "restore_complete"

        db.commit()

        return {
            "status": "restored" if not is_new else "created",
            "build_number": build_number,
            "database_name": database_name,
            "database_tag": tag,
            "job_id": restore_job_id,
            "raw_entries": len(raw_rows),
            "parsed_content": len(parsed_rows),
            "oam_records": len(oam_rows),
            "message": f"Database '{database_name}' {'created' if is_new else 'overwritten'} from backup via job {restore_job_id} ({len(raw_rows)} raw, {len(parsed_rows)} parsed, {len(oam_rows)} OAM records)",
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Restore failed: {str(e)}")
    finally:
        db.close()


# ─── Build Assignment ──────────────────────────────────────────────────

@router.post("/builds/{build_number}/assign", response_model=Dict[str, Any], summary="Assign agent as extraction source for a build")
async def assign_build_extraction(build_number: int, payload: BuildAssignRequest) -> Dict[str, Any]:
    with _game_builds_lock:
        build = _game_builds.get(build_number)
        if not build:
            raise HTTPException(status_code=404, detail=f"Build {build_number} not found")
    with _build_extraction_source_lock:
        existing_agent = _build_extraction_source.get(build_number)
        if existing_agent and existing_agent != payload.agent_id:
            if payload.role == "primary":
                return {
                    "status": "assigned_as_standby",
                    "build_number": build_number,
                    "agent_id": payload.agent_id,
                    "primary_agent": existing_agent,
                    "message": f"Agent {payload.agent_id} assigned as standby for build {build_number} (primary: {existing_agent})",
                }
            return {
                "status": "assigned_as_standby",
                "build_number": build_number,
                "agent_id": payload.agent_id,
                "primary_agent": existing_agent,
                "message": f"Agent {payload.agent_id} assigned as standby for build {build_number}",
            }
        _build_extraction_source[build_number] = payload.agent_id
    return {
        "status": "assigned_as_primary",
        "build_number": build_number,
        "agent_id": payload.agent_id,
        "message": f"Agent {payload.agent_id} assigned as primary extraction source for build {build_number}",
    }


# ─── Serial Extraction Lock ─────────────────────────────────────────────

class ExtractionLockRequest(BaseModel):
    agent_id: str = Field(..., description="Agent requesting the lock")


class ExtractionLockResponse(BaseModel):
    locked: bool
    build_number: int
    agent_id: str
    held_by: Optional[str] = None
    message: str


@router.post(
    "/builds/{build_number}/extraction-lock",
    response_model=ExtractionLockResponse,
    summary="Acquire serial extraction lock for a build",
)
async def acquire_extraction_lock(
    build_number: str,
    payload: ExtractionLockRequest = Body(...),
) -> Dict[str, Any]:
    """Acquire an exclusive lock so only one agent extracts a build at a time.

    Returns `locked=true` if this agent now holds the lock, or `locked=false`
    with `held_by` indicating which agent currently holds it.
    
    Locks are persisted to PostgreSQL for reliability across sessions and restarts.
    Locks auto-expire after 24 hours if not manually released.
    """
    from api.models.extraction_lock import ExtractionLock
    from core.database import SessionLocal
    
    db = SessionLocal()
    try:
        # Convert build_number from string to int if needed
        try:
            build_number_int = int(build_number)
        except (ValueError, TypeError):
            # Auto-generate a build number based on current timestamp
            import time
            build_number_int = int(time.time() * 1000)
        
        build_number = build_number_int
        
        # Try to acquire or renew lock
        lock = db.query(ExtractionLock).filter(
            ExtractionLock.build_number == build_number
        ).first()
        
        if lock and lock.is_held and lock.agent_id != payload.agent_id:
            # Lock is held by another agent
            return {
                "locked": False,
                "build_number": build_number,
                "agent_id": payload.agent_id,
                "held_by": lock.agent_id,
                "message": f"Lock held by {lock.agent_id}",
                "expires_at": lock.expires_at.isoformat() if lock.expires_at else None,
            }
        
        # Acquire or renew the lock
        now = datetime.utcnow()
        if lock:
            # Renew existing lock
            lock.agent_id = payload.agent_id
            lock.acquired_at = now
            lock.expires_at = now + timedelta(hours=24)
            lock.reason = "manual"
        else:
            # Create new lock
            lock = ExtractionLock(
                build_number=build_number,
                agent_id=payload.agent_id,
                acquired_at=now,
                expires_at=now + timedelta(hours=24),
                reason="manual",
            )
            db.add(lock)
        
        db.commit()
        
        return {
            "locked": True,
            "build_number": build_number,
            "agent_id": payload.agent_id,
            "held_by": payload.agent_id,
            "message": f"Lock acquired by {payload.agent_id}",
            "expires_at": lock.expires_at.isoformat() if lock.expires_at else None,
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lock acquisition failed: {str(e)}")
    finally:
        db.close()


@router.delete(
    "/builds/{build_number}/extraction-lock",
    response_model=Dict[str, Any],
    summary="Release serial extraction lock for a build",
)
async def release_extraction_lock(
    build_number: str,
    payload: ExtractionLockRequest = Body(...),
) -> Dict[str, Any]:
    """Release the extraction lock if held by the requesting agent."""
    with _build_extraction_lock_lock:
        current_holder = _build_extraction_lock.get(build_number)
        if current_holder == payload.agent_id:
            del _build_extraction_lock[build_number]
            return {
                "status": "released",
                "build_number": build_number,
                "agent_id": payload.agent_id,
                "message": f"Lock released by {payload.agent_id}",
            }
        if current_holder is None:
            return {
                "status": "not_held",
                "build_number": build_number,
                "agent_id": payload.agent_id,
                "message": "No lock held",
            }
        return {
            "status": "denied",
            "build_number": build_number,
            "agent_id": payload.agent_id,
            "held_by": current_holder,
            "message": f"Lock held by {current_holder}, not by {payload.agent_id}",
        }


@router.get("/builds/{build_number}/databases", response_model=Dict[str, Any], summary="List extracted databases for a build")
async def list_extraction_databases(build_number: int) -> Dict[str, Any]:
    db = _db_session()
    try:
        rows = db.query(ExtractionDatabase).filter(ExtractionDatabase.build_number == build_number).all()
        dbs = [row.to_dict() for row in rows]
    finally:
        db.close()
    return {"build_number": build_number, "databases": dbs, "total": len(dbs)}


@router.get(
    "/databases",
    response_model=Dict[str, Any],
    summary="List all extracted databases across all builds",
    description="Returns every extracted database registered in Core, regardless of build number. The UI is responsible for client-side filtering.",
)
async def list_all_extraction_databases() -> Dict[str, Any]:
    """List all extracted databases regardless of build number."""
    db = _db_session()
    try:
        rows = db.query(ExtractionDatabase).all()
        all_dbs = [row.to_dict() for row in rows]
    finally:
        db.close()
    return {"databases": all_dbs, "total": len(all_dbs)}


@router.get(
    "/builds/{build_number}/databases/{database_name}/phase-status",
    response_model=Dict[str, Any],
    summary="Get phase status log for an extracted database",
    description="""
    Returns the phase status log entries stored in the extracted SQLite database.
    These entries record each phase transition point during extraction (metadata
    extraction, content parsing, errors) and are available whether or not
    pause-at-transition is enabled.
    """,
)
async def get_database_phase_status(build_number: int, database_name: str) -> Dict[str, Any]:
    """Get phase status log for an extracted database."""
    from pathlib import Path as _Path

    db = _db_session()
    try:
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
    finally:
        db.close()

    if db_row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Database '{database_name}' not found for build {build_number}",
        )

    # Read phase_status from PostgreSQL ExtractionDatabase row
    phase_entries = db_row.phase_status or []

    return {
        "build_number": build_number,
        "database_name": database_name,
        "database_path": str(db_path),
        "phase_status": phase_entries,
        "total_entries": len(phase_entries),
    }


# ─── Database Table Browser (Read-Only) ─────────────────────────────────

def _get_db_connection(db_path: _Path):
    """Open a read-only SQLite connection to an extracted database."""
    import sqlite3
    # Use URI mode with immutable=1 to prevent any writes
    uri = f"file:{db_path}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


@router.get(
    "/builds/{build_number}/databases/{database_name}/tables",
    response_model=Dict[str, Any],
    summary="List all tables in an extracted database",
    description="Returns the list of table names and their row counts for read-only browsing. Reads directly from PostgreSQL - no SQLite intermediate cache.",
)
async def list_database_tables(build_number: int, database_name: str) -> Dict[str, Any]:
    """List all tables in an extracted database with row counts.
    
    Reads directly from PostgreSQL - tables filtered by database_tag so only
    data for this specific database is shown.
    """
    db = _db_session()
    try:
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
    finally:
        db.close()

    if db_row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Database '{database_name}' not found for build {build_number}",
        )

    # All tables are in PostgreSQL - query them directly, filtered by job_id
    # (falls back to database_tag for backward compatibility with old rows)
    from sqlalchemy import text
    
    job_id = db_row.job_id or db_row.database_tag
    tables = []
    
    for table_name in ["raw_entries", "parsed_content", "oam_records", "extraction_databases"]:
        try:
            result = db.execute(text(f"SELECT COUNT(*) as cnt FROM {table_name} WHERE COALESCE(job_id, database_tag) = :job_id"), {
                "job_id": job_id
            }).fetchone()
            tables.append({
                "name": table_name,
                "row_count": result[0] if result else 0,
            })
        except Exception:
            pass

    return {
        "build_number": build_number,
        "database_name": database_name,
        "tables": tables,
        "total_tables": len(tables),
    }


@router.get(
    "/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows",
    response_model=Dict[str, Any],
    summary="Get rows from a table in an extracted database",
    description="Returns paginated rows from a specific table for read-only browsing.",
)
async def get_database_table_rows(
    build_number: int,
    database_name: str,
    table_name: str,
    page: int = 1,
    page_size: int = 50,
) -> Dict[str, Any]:
    """Get paginated rows from a table in an extracted database."""
    db = _db_session()
    try:
        db_row = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.build_number == build_number,
            ExtractionDatabase.database_name == database_name,
        ).first()
    finally:
        db.close()

    if db_row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Database '{database_name}' not found for build {build_number}",
        )

    # All tables are in PostgreSQL - no SQLite intermediate cache needed

    # Validate page parameters
    if page < 1:
        page = 1
    if page_size < 1 or page_size > 500:
        page_size = 50
    offset = (page - 1) * page_size

    from sqlalchemy import text

    # Get column info from information_schema
    # Filter by table_schema to avoid duplicate columns when the same table
    # name exists across multiple schemas (e.g. raw_entries, oam_records)
    columns_result = db.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = :table_name 
          AND table_schema = 'public'
        ORDER BY ordinal_position
    """), {"table_name": table_name}).fetchall()

    columns = [
        {"name": row[0], "type": row[1]}
        for row in columns_result
    ]

    if not columns:
        raise HTTPException(
            status_code=404,
            detail=f"Table '{table_name}' not found in PostgreSQL",
        )

    column_names = [col["name"] for col in columns]
    columns_csv = ", ".join(f'"{c}"' for c in column_names)

    # Filter rows by job_id for partitioning (only show data for this extraction job)
    # Falls back to database_tag for backward compatibility with old rows
    job_id = db_row.job_id or db_row.database_tag

    # Get total count
    count_result = db.execute(text(f'SELECT COUNT(*) FROM "{table_name}" WHERE COALESCE(job_id, database_tag) = :job_id'), {
        "job_id": job_id
    }).fetchone()
    total_count = count_result[0] if count_result else 0

    # Get paginated rows
    rows_result = db.execute(text(f'SELECT {columns_csv} FROM "{table_name}" WHERE COALESCE(job_id, database_tag) = :job_id LIMIT :limit OFFSET :offset'), {
        "job_id": job_id,
        "limit": page_size,
        "offset": offset,
    }).fetchall()

    row_data = [
        {col: row[i] for i, col in enumerate(column_names)}
        for row in rows_result
    ]

    return {
        "build_number": build_number,
        "database_name": database_name,
        "table_name": table_name,
        "columns": columns,
        "rows": row_data,
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": (total_count + page_size - 1) // page_size if page_size > 0 else 0,
    }


@router.post("/builds/{build_number}/databases", response_model=Dict[str, Any], summary="Register an extracted database")
async def register_extraction_database(
    build_number: int,
    payload: ExtractionDatabaseRequest,
) -> Dict[str, Any]:
    with _game_builds_lock:
        build = _game_builds.get(build_number)
        if not build:
            raise HTTPException(status_code=404, detail=f"Build {build_number} not found")
    release_version = build.release_version or resolve_build_to_release(build_number, build.environment)
    database_tag = f"{release_version}-{build.environment}-{build_number}"

    db = _db_session()
    try:
        # ── Same-tag replacement: mark ALL old Disabled, new becomes Enabled ──
        # All database categories (raw_entries, parsed_content, oam_records)
        # share the same database_tag, so disable ALL existing ones — not just
        # the first — to prevent duplicates from appearing as Enabled.
        existing_dbs = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.database_tag == database_tag
        ).all()
        if existing_dbs:
            for existing in existing_dbs:
                if existing.loaded_at:
                    # Database is currently open — mark Disabled but keep it
                    # until explicitly closed. It will no longer be the
                    # active/Enabled database for this tag.
                    existing.enabled = False
                    db.add(existing)
                    print(
                        f"   🔄 Marked existing database '{existing.database_name}' "
                        f"(id={existing.id}) as Disabled (still open) for replacement"
                    )
                else:
                    # Not open — delete to prevent duplicate accumulation
                    db.delete(existing)
                    print(
                        f"   🗑️  Deleted existing database '{existing.database_name}' "
                        f"(id={existing.id}) — not open, replaced by new extraction"
                    )
            db.commit()

        # ── Register the new database ──
        # Check if an Enabled database with the same tag AND name already exists.
        # All 3 categories (raw_entries, parsed_content, oam_records) share the
        # same tag and database_name, so avoid creating duplicate rows.
        existing_enabled = db.query(ExtractionDatabase).filter(
            ExtractionDatabase.database_tag == database_tag,
            ExtractionDatabase.database_name == payload.database_name,
            ExtractionDatabase.enabled == True,  # noqa: E712
        ).first()

        if existing_enabled:
            # Update the existing Enabled database with new record counts
            existing_enabled.record_counts = payload.record_counts or {}
            existing_enabled.file_size_bytes = payload.file_size_bytes
            existing_enabled.phase_status = payload.phase_status
            existing_enabled.extracted_at = payload.extracted_at if hasattr(payload, 'extracted_at') else existing_enabled.extracted_at
            db.add(existing_enabled)
            db.commit()
            db.refresh(existing_enabled)
            print(
                f"   🔄 Updated existing database '{payload.database_name}' "
                f"(id={existing_enabled.id}) with new record counts"
            )
        else:
            # No existing Enabled database with this tag+name — create new one
            database_type = payload.database_type or "reference"
            is_read_only = database_type == "reference"

            db_row = ExtractionDatabase(
                build_number=build_number,
                database_path=payload.database_path,
                database_name=payload.database_name,
                environment=build.environment,
                release_version=release_version,
                release_date=build.release_date,
                database_tag=database_tag,
                job_id=payload.job_id,
                extracted_by=payload.agent_id or "unknown",
                record_counts=payload.record_counts or {},
                file_size_bytes=payload.file_size_bytes,
                phase_status=payload.phase_status,
                database_type=database_type,
                is_read_only=is_read_only,
                enabled=True,
                locked_by_agent_id=None,
            )
            db.add(db_row)
            db.commit()
            db.refresh(db_row)
    finally:
        db.close()

    return {
        "status": "registered",
        "build_number": build_number,
        "release_version": release_version,
        "database_tag": database_tag,
        "job_id": payload.job_id,
        "database_name": payload.database_name,
        "message": f"Extraction database registered for build {build_number} ({database_tag})",
    }


@router.post(
    "/databases/cleanup-duplicates",
    response_model=Dict[str, Any],
    summary="Clean up duplicate extracted databases",
    description="""
    Removes all Disabled databases except the most recent Enabled one per
    database_tag. This cleans up duplicate registrations that may have been
    created before the deduplication fix was applied.

    For each unique database_tag, keeps only the most recent Enabled database
    (highest extracted_at) and deletes all Disabled ones.
    """,
)
async def cleanup_duplicate_databases() -> Dict[str, Any]:
    """Delete all Disabled databases and duplicate Enabled databases per tag+name.

    For each unique (database_tag, database_name) combination, keeps only the
    most recent Enabled database (highest extracted_at) and deletes:
    - All Disabled databases with the same tag+name
    - All but the most recent Enabled database with the same tag+name
    """
    db = _db_session()
    try:
        # Get all distinct (tag, database_name) combinations
        tag_name_pairs = (
            db.query(ExtractionDatabase.database_tag, ExtractionDatabase.database_name)
            .distinct()
            .all()
        )
        deleted_count = 0
        kept_count = 0

        for tag, name in tag_name_pairs:
            # Find the most recent Enabled database for this tag+name
            latest_enabled = (
                db.query(ExtractionDatabase)
                .filter(
                    ExtractionDatabase.database_tag == tag,
                    ExtractionDatabase.database_name == name,
                    ExtractionDatabase.enabled == True,  # noqa: E712
                )
                .order_by(ExtractionDatabase.extracted_at.desc())
                .first()
            )

            if latest_enabled:
                kept_count += 1
                # Delete all Disabled databases with this tag+name
                deleted_disabled = (
                    db.query(ExtractionDatabase)
                    .filter(
                        ExtractionDatabase.database_tag == tag,
                        ExtractionDatabase.database_name == name,
                        ExtractionDatabase.enabled == False,  # noqa: E712
                    )
                    .delete(synchronize_session=False)
                )
                deleted_count += deleted_disabled

                # Delete all but the most recent Enabled database with this tag+name
                deleted_enabled = (
                    db.query(ExtractionDatabase)
                    .filter(
                        ExtractionDatabase.database_tag == tag,
                        ExtractionDatabase.database_name == name,
                        ExtractionDatabase.enabled == True,  # noqa: E712
                        ExtractionDatabase.id != latest_enabled.id,
                    )
                    .delete(synchronize_session=False)
                )
                deleted_count += deleted_enabled

        db.commit()
        return {
            "status": "cleaned",
            "tag_name_pairs_processed": len(tag_name_pairs),
            "enabled_kept": kept_count,
            "deleted": deleted_count,
            "message": f"Cleaned up {deleted_count} duplicate database(s), kept {kept_count} enabled database(s)",
        }
    finally:
        db.close()


# ─── Extraction Job Endpoints (Control Pane) ────────────────────────────

@router.post(
    "/{agent_id}/extract",
    response_model=Dict[str, Any],
    summary="Request extraction on a Game Agent",
    description="""
    Initiate an extraction run on a specific Game Agent for a given environment.
    The job is created with status "pending" and the Game Agent will pick it up
    on its next run cycle (or immediately if force=true).
    """,
)
async def request_extraction(
    agent_id: str,
    payload: ExtractionJobRequest,
) -> Dict[str, Any]:
    """Request extraction on a specific agent."""
    import uuid

    # ── Phase configuration validation and defaults ──
    # Default phase config: phase_0_dcb + phase_1_metadata (metadata-only)
    DEFAULT_PHASE_CONFIG = {
        "phase_0_dcb": True,
        "phase_1_metadata": True,
        "phase_2_content": True,
    }
    user_phase_config = payload.phase_config if payload.phase_config is not None else dict(DEFAULT_PHASE_CONFIG)

    # Phase dependency map: phase -> list of required dependency phases
    PHASE_DEPENDENCIES = {
        "phase_0_dcb": [],
        "phase_1_metadata": ["phase_0_dcb"],
        "phase_2_content": ["phase_0_dcb", "phase_1_metadata"],
    }

    # Check existing extraction state for this agent+environment+build
    # to determine which phases are already completed
    existing_completed_phases: list = []
    database_exists = False
    try:
        db_check = _db_session()
        try:
            # Look for the most recent completed job for this agent+environment+build
            latest_job = (
                db_check.query(ExtractionJob)
                .filter(
                    ExtractionJob.agent_id == agent_id,
                    ExtractionJob.environment == payload.environment,
                    ExtractionJob.build_number == build_number,
                    ExtractionJob.status == "completed",
                )
                .order_by(ExtractionJob.requested_at.desc())
                .first()
            )
            if latest_job and latest_job.completed_phases:
                existing_completed_phases = json.loads(latest_job.completed_phases)
            # Check if any extraction database exists for this build
            db_count = (
                db_check.query(ExtractionDatabase)
                .filter(
                    ExtractionDatabase.build_number == build_number,
                    ExtractionDatabase.environment == payload.environment,
                )
                .count()
            )
            database_exists = db_count > 0
        finally:
            db_check.close()
    except Exception:
        existing_completed_phases = []
        database_exists = False

    # ── Determine effective phase config based on user rules ──
    # Rule 1: A checked phase only runs if its dependencies have successfully completed
    # Rule 2: If requesting an already-completed phase → validate/correct stored data
    # Rule 3: If database does not exist → ALL phases run in order, checked phase = stop point
    effective_phase_config = dict(DEFAULT_PHASE_CONFIG)  # start with all disabled

    # Determine which phases the user explicitly wants
    user_wants_phase_0 = user_phase_config.get("phase_0_dcb", False)
    user_wants_phase_1 = user_phase_config.get("phase_1_metadata", False)
    user_wants_phase_2 = user_phase_config.get("phase_2_content", False)

    # Validate ordering: phase_2_content requires phase_0_dcb AND phase_1_metadata
    if user_wants_phase_2:
        if not user_wants_phase_0:
            raise HTTPException(
                status_code=400,
                detail="phase_2_content requires phase_0_dcb to be enabled",
            )
        if not user_wants_phase_1:
            raise HTTPException(
                status_code=400,
                detail="phase_2_content requires phase_1_metadata to be enabled",
            )
    # Validate ordering: phase_1_metadata requires phase_0_dcb
    if user_wants_phase_1 and not user_wants_phase_0:
        raise HTTPException(
            status_code=400,
            detail="phase_1_metadata requires phase_0_dcb to be enabled",
        )

    if database_exists:
        # Database exists: respect user's phase selection with dependency enforcement
        # Phase 0: always runs if requested (no dependencies)
        effective_phase_config["phase_0_dcb"] = user_wants_phase_0

        # Phase 1: runs if requested AND phase_0 completed (either previously or just now)
        phase_0_will_complete = user_wants_phase_0 or "phase_0_dcb" in existing_completed_phases
        effective_phase_config["phase_1_metadata"] = user_wants_phase_1 and phase_0_will_complete

        # Phase 2: runs if requested AND phase_0 AND phase_1 completed
        phase_1_will_complete = (
            effective_phase_config["phase_1_metadata"] or "phase_1_metadata" in existing_completed_phases
        )
        effective_phase_config["phase_2_content"] = user_wants_phase_2 and phase_0_will_complete and phase_1_will_complete

        # If user requests an already-completed phase, mark it for validate/correct
        # (the pipeline will handle this via completed_phases + re-validation flag)
        for phase_name in ["phase_0_dcb", "phase_1_metadata", "phase_2_content"]:
            if effective_phase_config.get(phase_name, False) and phase_name in existing_completed_phases:
                # Mark for validate/correct — the pipeline skips full re-extraction
                pass
    else:
        # Database does not exist: ALL phases run in order
        # The checked phase indicates where to stop/pause
        effective_phase_config["phase_0_dcb"] = True
        effective_phase_config["phase_1_metadata"] = True
        effective_phase_config["phase_2_content"] = True

        # If user only wants up to phase 0 or 1, stop there
        if not user_wants_phase_2:
            effective_phase_config["phase_2_content"] = False
        if not user_wants_phase_1:
            effective_phase_config["phase_1_metadata"] = False
            effective_phase_config["phase_2_content"] = False
        if not user_wants_phase_0:
            effective_phase_config["phase_0_dcb"] = False
            effective_phase_config["phase_1_metadata"] = False
            effective_phase_config["phase_2_content"] = False

    # Validate ordering: phase_2_content requires phase_0_dcb AND phase_1_metadata
    if effective_phase_config.get("phase_2_content", False):
        if not effective_phase_config.get("phase_0_dcb", False):
            raise HTTPException(
                status_code=400,
                detail="phase_2_content requires phase_0_dcb to be enabled",
            )
        if not effective_phase_config.get("phase_1_metadata", False):
            raise HTTPException(
                status_code=400,
                detail="phase_2_content requires phase_1_metadata to be enabled",
            )

    # Determine completed phases for restart logic
    completed_phases: list = []
    if payload.resume_from_completed:
        completed_phases = existing_completed_phases.copy()
    # For validate/correct of already-completed phases, include them so pipeline
    # knows they exist but may need re-validation
    elif database_exists:
        # Include already-completed phases so the pipeline can validate/correct them
        completed_phases = existing_completed_phases.copy()

    # If resuming, validate that we don't request a phase that wasn't previously completed
    # (ordering already validated above)

    with _agents_lock:
        agent = _agents.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    if agent.agent_type != "gameagnt":
        raise HTTPException(
            status_code=400,
            detail=f"Agent '{agent_id}' is not a Game Agent (type: {agent.agent_type})",
        )

    # Resolve build number if not provided
    build_number = payload.build_number
    if build_number is None:
        with _game_builds_lock:
            for bn, build in _game_builds.items():
                if build.environment == payload.environment and build.discovered_by == agent_id:
                    build_number = bn
                    break

    job_id = f"extract-{uuid.uuid4().hex[:12]}"
    job = ExtractionJobInfo(
        job_id=job_id,
        agent_id=agent_id,
        environment=payload.environment,
        build_number=build_number,
        status="pending",
        requested_by="frontend",
    )

    # Persist to PostgreSQL
    db = _db_session()
    try:
        db_job = ExtractionJob(
            job_id=job_id,
            agent_id=agent_id,
            agent_type="gameagnt",
            environment=payload.environment,
            build_number=build_number,
            status="pending",
            requested_by="frontend",
            requested_at=time.time(),
            progress=0.0,
            files_processed=0,
            total_files=0,
            pause_at_transition=payload.pause_at_transition if payload.pause_at_transition is not None else False,
            phase_config=json.dumps(effective_phase_config),
            completed_phases=json.dumps(completed_phases),
            content_filter=json.dumps(payload.content_filter) if payload.content_filter else None,
            validate_correct=json.dumps(
                {
                    phase: phase in existing_completed_phases
                    for phase in ["phase_0_dcb", "phase_1_metadata", "phase_2_content"]
                    if effective_phase_config.get(phase, False)
                }
            ),
        )
        db.add(db_job)
        db.commit()
        db.refresh(db_job)
        # Also set it on the Pydantic model for the response
        job.pause_at_transition = db_job.pause_at_transition
        job.phase_config = effective_phase_config
        job.completed_phases = completed_phases
        job.validate_correct = {
            phase: phase in existing_completed_phases
            for phase in ["phase_0_dcb", "phase_1_metadata", "phase_2_content"]
            if effective_phase_config.get(phase, False)
        }
    finally:
        db.close()

    return {
        "status": "accepted",
        "job_id": job_id,
        "agent_id": agent_id,
        "environment": payload.environment,
        "build_number": build_number,
        "pause_at_transition": job.pause_at_transition,
        "phase_config": effective_phase_config,
        "completed_phases": completed_phases,
        "validate_correct": job.validate_correct,
        "content_filter": payload.content_filter,
        "database_exists": database_exists,
        "message": f"Extraction job {job_id} created for agent {agent_id} on {payload.environment}",
    }


@router.get(
    "/jobs",
    response_model=Dict[str, Any],
    summary="List all extraction jobs",
    description="Returns all extraction jobs tracked by Core, useful for the Control Pane UI.",
)
async def list_extraction_jobs() -> Dict[str, Any]:
    """List all extraction jobs."""
    db = _db_session()
    try:
        jobs = db.query(ExtractionJob).order_by(ExtractionJob.requested_at.desc()).all()
        job_dicts = [j.to_dict() for j in jobs]
    finally:
        db.close()
    return {"jobs": job_dicts, "total": len(job_dicts)}


@router.get(
    "/jobs/{job_id}",
    response_model=Dict[str, Any],
    summary="Get extraction job details",
    description="Get the status and results of a specific extraction job.",
)
async def get_extraction_job(job_id: str) -> Dict[str, Any]:
    """Get a specific extraction job."""
    db = _db_session()
    try:
        job = db.query(ExtractionJob).filter(ExtractionJob.job_id == job_id).first()
    finally:
        db.close()
    if not job:
        raise HTTPException(status_code=404, detail=f"Extraction job '{job_id}' not found")
    return job.to_dict()


@router.get(
    "/{agent_id}/extract-pending",
    response_model=Dict[str, Any],
    summary="Check pending extraction requests (for Agent polling)",
    description="Called by Game Agent to check if the Control Pane has requested an extraction.",
)
async def get_pending_extraction(agent_id: str) -> Dict[str, Any]:
    """Check if there's a pending extraction request for this agent."""
    with _agents_lock:
        agent = _agents.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")

    db = _db_session()
    try:
        pending = db.query(ExtractionJob).filter(
            ExtractionJob.agent_id == agent_id,
            ExtractionJob.status == "pending",
        ).all()
        pending_dicts = [j.to_dict() for j in pending]
    finally:
        db.close()

    if not pending:
        return {"pending": False, "jobs": []}

    return {
        "pending": True,
        "jobs": pending_dicts,
        "count": len(pending_dicts),
    }


@router.post(
    "/jobs/{job_id}/status",
    response_model=Dict[str, Any],
    summary="Update extraction job status (for Agent reporting)",
    description="Called by Game Agent to report extraction progress and completion.",
)
async def update_extraction_job_status(
    job_id: str,
    payload: Dict[str, Any] = Body(...),
) -> Dict[str, Any]:
    """Update extraction job status (called by Game Agent)."""
    db = _db_session()
    try:
        job = db.query(ExtractionJob).filter(ExtractionJob.job_id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail=f"Extraction job '{job_id}' not found")

        status = payload.get("status")
        if status:
            job.status = status
        if "started_at" in payload:
            job.started_at = payload["started_at"]
        if "completed_at" in payload:
            job.completed_at = payload["completed_at"]
        if "error_message" in payload:
            job.error_message = payload["error_message"]
        if "databases_created" in payload:
            job.databases_created = json.dumps(payload["databases_created"])
        if "record_counts" in payload:
            job.record_counts = json.dumps(payload["record_counts"])
        if "progress" in payload:
            job.progress = float(payload["progress"])
        if "current_phase" in payload:
            job.current_phase = payload["current_phase"]
        if "files_processed" in payload:
            job.files_processed = int(payload["files_processed"])
        if "total_files" in payload:
            job.total_files = int(payload["total_files"])
        if "completed_phases" in payload:
            job.completed_phases = json.dumps(payload["completed_phases"])
        if "diagnostic_report" in payload:
            job.diagnostic_report = json.dumps(payload["diagnostic_report"])

        db.commit()
        db.refresh(job)
        progress = job.progress
    finally:
        db.close()

    return {"status": "ok", "job_id": job_id, "updated_status": job.status, "progress": progress}


@router.delete(
    "/jobs/{job_id}",
    response_model=Dict[str, Any],
    summary="Cancel/delete an extraction job",
    description="""
    Cancel a pending extraction job or mark a running job as cancelled.
    If the job is running, the extraction lock is released so another
    agent can pick up the build.
    """,
)
async def cancel_extraction_job(job_id: str) -> Dict[str, Any]:
    """Cancel/delete an extraction job."""
    db = _db_session()
    try:
        job = db.query(ExtractionJob).filter(ExtractionJob.job_id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail=f"Extraction job '{job_id}' not found")

        # Release extraction lock if the job is running
        if job.status == "running" and job.build_number:
            with _build_extraction_lock_lock:
                current_holder = _build_extraction_lock.get(job.build_number)
                if current_holder == job.agent_id:
                    del _build_extraction_lock[job.build_number]
                    logger.info(
                        "Extraction lock released for cancelled job",
                        extra={
                            "agent_id": job.agent_id,
                            "job_id": job_id,
                            "build_number": job.build_number,
                        },
                    )

        # Mark job as cancelled
        job.status = "cancelled"
        job.completed_at = time.time()
        db.commit()
        db.refresh(job)
    finally:
        db.close()

    return {
        "status": "cancelled",
        "job_id": job_id,
        "message": f"Extraction job '{job_id}' cancelled",
    }


@router.post(
    "/agents/{agent_id}/logs",
    response_model=Dict[str, Any],
    summary="Receive agent log entries (for Agent log forwarding)",
    description="Called by Game Agent to forward local log entries to Core for centralized storage.",
)
async def receive_agent_logs(
    agent_id: str,
    payload: Dict[str, Any] = Body(...),
) -> Dict[str, Any]:
    """Receive log entries from a Game Agent and write them to Core's log files."""
    with _agents_lock:
        agent = _agents.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")

    entries = payload.get("entries", [])
    if not entries:
        return {"status": "ok", "received": 0, "agent_id": agent_id}

    written = 0
    for entry in entries:
        try:
            # Enrich with agent_id if not present
            if "agent_id" not in entry:
                entry["agent_id"] = agent_id
            if "timestamp" not in entry:
                entry["timestamp"] = time.time()

            log_type = entry.pop("_log_type", "operations")
            _write_log_entry(
                {
                    "operations": OPERATION_LOG,
                    "errors": ERROR_LOG,
                    "system": SYSTEM_LOG,
                }.get(log_type, OPERATION_LOG),
                entry,
            )
            written += 1
        except Exception:
            continue

    return {"status": "ok", "received": written, "agent_id": agent_id}


# ─── Existing Agent Endpoints ─────────────────────────────────────────

@router.get("/list", response_model=AgentListResponse, summary="List all registered agents")
async def list_agents() -> AgentListResponse:
    with _agents_lock:
        now = time.time()
        agent_list = []
        for info in _agents.values():
            entry = info.model_dump()
            if info.last_heartbeat and (now - info.last_heartbeat) > STALE_THRESHOLD_SECONDS:
                entry["status"] = "stale"
            agent_list.append(entry)
    return AgentListResponse(agents=agent_list, total=len(agent_list))


@router.get("/discover", response_model=Dict[str, Any], summary="Manual discovery scan")
async def discover_agents() -> Dict[str, Any]:
    with _agents_lock:
        now = time.time()
        active = 0
        stale = 0
        for info in _agents.values():
            if info.last_heartbeat and (now - info.last_heartbeat) <= STALE_THRESHOLD_SECONDS:
                active += 1
            else:
                stale += 1
    return {
        "discovered": len(_agents),
        "active": active,
        "stale": stale,
        "agents": [a.model_dump() for a in _agents.values()],
    }


@router.get("/{agent_id}", response_model=Dict[str, Any], summary="Get details of a specific agent")
async def get_agent(agent_id: str) -> Dict[str, Any]:
    with _agents_lock:
        info = _agents.get(agent_id)
    if not info:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    return info.model_dump()


@router.put("/{agent_id}/heartbeat", response_model=Dict[str, Any], summary="Agent heartbeat (keep-alive)")
async def agent_heartbeat(agent_id: str, payload: AgentHeartbeatRequest) -> Dict[str, Any]:
    with _agents_lock:
        info = _agents.get(agent_id)
        if not info:
            logger.warning(
                "Heartbeat 404: agent_id=%s not in _agents registry (registered_agents=%s)",
                agent_id,
                ", ".join(sorted(_agents.keys())) if _agents else "none",
            )
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
        logger.debug(
            "Heartbeat OK: agent_id=%s status=%s last_heartbeat=%.1f",
            agent_id,
            info.status,
            info.last_heartbeat or 0,
        )
        info.status = payload.status
        info.last_heartbeat = time.time()
        info.capabilities = payload.capabilities
        info.metadata = payload.metadata
        _save_registry()
    return {"status": "ok", "agent_id": agent_id, "heartbeat_at": info.last_heartbeat}


@router.get("/{agent_id}/config", response_model=AgentConfigResponse, summary="Get agent configuration")
async def get_agent_config(agent_id: str) -> AgentConfigResponse:
    """Get configuration for a specific agent (pause_at_transition, auto_extract, etc.)."""
    with _agents_lock:
        if agent_id not in _agents:
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
        agent_info = _agents[agent_id]
    db = _db_session()
    try:
        cfg = db.query(AgentConfig).filter(AgentConfig.agent_id == agent_id).first()
        if cfg is None:
            return AgentConfigResponse(
                agent_id=agent_id,
                pause_at_transition=False,
                pause_requested=False,
                auto_extract={},
                game_root_path=None,
                db_username=agent_info.db_username,
                db_password=agent_info.db_password,
                db_schema=agent_info.db_schema,
            )
        return AgentConfigResponse(
            agent_id=cfg.agent_id,
            pause_at_transition=cfg.pause_at_transition,
            pause_requested=cfg.pause_requested,
            auto_extract=cfg.auto_extract or {},
            game_root_path=cfg.game_root_path,
            db_username=agent_info.db_username,
            db_password=agent_info.db_password,
            db_schema=agent_info.db_schema,
        )
    finally:
        db.close()


@router.put("/{agent_id}/config", response_model=Dict[str, Any], summary="Update agent configuration")
async def put_agent_config(agent_id: str, payload: AgentConfigRequest) -> Dict[str, Any]:
    """Update configuration for a specific agent (pause_at_transition, auto_extract, etc.)."""
    with _agents_lock:
        if agent_id not in _agents:
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    db = _db_session()
    try:
        existing = db.query(AgentConfig).filter(AgentConfig.agent_id == agent_id).first()
        if existing is None:
            existing = AgentConfig(agent_id=agent_id)
            db.add(existing)
        if payload.pause_at_transition is not None:
            existing.pause_at_transition = payload.pause_at_transition
        if payload.pause_requested is not None:
            existing.pause_requested = payload.pause_requested
        if payload.auto_extract is not None:
            existing.auto_extract = payload.auto_extract
        if payload.game_root_path is not None:
            existing.game_root_path = payload.game_root_path
        db.commit()
        db.refresh(existing)
        config_dict = existing.to_dict()
    finally:
        db.close()
    return {
        "status": "ok",
        "agent_id": agent_id,
        "config": config_dict,
        "message": f"Configuration updated for agent '{agent_id}'",
    }


@router.post("/{agent_id}/resume", response_model=Dict[str, Any], summary="Resume extraction after pause")
async def resume_agent(agent_id: str) -> Dict[str, Any]:
    """Clear pause_requested flag so the extraction pipeline can resume at the next transition."""
    with _agents_lock:
        if agent_id not in _agents:
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    db = _db_session()
    try:
        existing = db.query(AgentConfig).filter(AgentConfig.agent_id == agent_id).first()
        if existing is None:
            return {
                "status": "ok",
                "agent_id": agent_id,
                "message": "No pause was requested.",
            }
        existing.pause_requested = False
        db.commit()
    finally:
        db.close()
    return {
        "status": "ok",
        "agent_id": agent_id,
        "message": "Extraction resumed — pause flag cleared.",
    }


@router.delete("/{agent_id}", response_model=Dict[str, Any], summary="Deregister an agent")
async def deregister_agent(agent_id: str) -> Dict[str, Any]:
    with _agents_lock:
        if agent_id not in _agents:
            logger.warning(
                "Deregister 404: agent_id=%s not in _agents registry",
                agent_id,
            )
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
        del _agents[agent_id]
        _save_registry()
        logger.warning(
            "Agent deregistered from _agents registry: agent_id=%s remaining_agents=%d",
            agent_id,
            len(_agents),
        )
    with _build_extraction_source_lock:
        to_remove = [bn for bn, aid in _build_extraction_source.items() if aid == agent_id]
        for bn in to_remove:
            del _build_extraction_source[bn]
    return {"status": "deregistered", "agent_id": agent_id}


# ─── System Reset (Control Pane) ─────────────────────────────────────────

@router.delete(
    "/system/reset",
    response_model=Dict[str, Any],
    summary="Reset system - clear all agents, builds, databases, jobs",
    description="""
    Complete system reset for QA environments. Clears all in-memory state
    and persisted JSON files:

    - All registered agents
    - All registered game builds
    - All extracted databases
    - All extraction jobs
    - All known agent GUIDs
    - All build extraction source assignments
    - All extraction locks

    WARNING: This is destructive and cannot be undone. Only use on QA/dev environments.
    """,
)
async def system_reset() -> Dict[str, Any]:
    """Reset the entire system state for QA environment testing.

    Clears every in-memory data store and overwrites all persisted JSON files
    with empty state. This is intended for QA environment reset only.
    """
    # ─── Clear all in-memory data stores ─────────────────────────────────
    agents_cleared = 0
    builds_cleared = 0
    databases_cleared = 0
    jobs_cleared = 0
    guids_cleared = 0
    locks_cleared = 0
    sources_cleared = 0

    with _agents_lock:
        agents_cleared = len(_agents)
        _agents.clear()
        _save_registry()
        logger.warning(
            "SYSTEM RESET: cleared %d agent(s) from _agents registry",
            agents_cleared,
        )

    with _game_builds_lock:
        builds_cleared = len(_game_builds)
        _game_builds.clear()
        _save_game_builds()

    with _extraction_databases_lock:
        db = _db_session()
        try:
            databases_cleared = db.query(ExtractionDatabase).delete()
            db.commit()
        finally:
            db.close()

    with _extraction_jobs_lock:
        jobs_cleared = len(_extraction_jobs)
        _extraction_jobs.clear()
        _save_extraction_jobs()

    with _known_agent_guids_lock:
        guids_cleared = len(_known_agent_guids)
        _known_agent_guids.clear()
        _save_known_agent_guids()

    with _build_extraction_source_lock:
        sources_cleared = len(_build_extraction_source)
        _build_extraction_source.clear()

    with _build_extraction_lock_lock:
        locks_cleared = len(_build_extraction_lock)
        _build_extraction_lock.clear()

    # ─── Clear PostgreSQL tables ─────────────────────────────────────────
    db = _db_session()
    try:
        jobs_cleared += db.query(ExtractionJob).delete()
        db.query(AgentConfig).delete()
        db.commit()
    finally:
        db.close()

    return {
        "status": "reset",
        "message": "System reset complete - all data cleared",
        "agents_cleared": agents_cleared,
        "builds_cleared": builds_cleared,
        "databases_cleared": databases_cleared,
        "jobs_cleared": jobs_cleared,
        "guids_cleared": guids_cleared,
        "sources_cleared": sources_cleared,
        "locks_cleared": locks_cleared,
        "timestamp": time.time(),
    }


# ─── System Logging (Control Pane) ─────────────────────────────────────

class LogQueryRequest(BaseModel):
    """Request to query log entries."""
    log_type: str = Field("operations", description="Log type: operations, errors, system")
    agent_id: Optional[str] = Field(None, description="Filter by agent ID")
    operation: Optional[str] = Field(None, description="Filter by operation name")
    status: Optional[str] = Field(None, description="Filter by status")
    limit: int = Field(100, description="Maximum number of entries to return")


@router.get(
    "/logs/summary",
    response_model=Dict[str, Any],
    summary="Get logging summary statistics",
    description="Returns summary statistics for all log types (operations, errors, system).",
)
async def get_log_summary() -> Dict[str, Any]:
    """Get summary statistics of all logged operations and errors."""
    return log_summary()


@router.post(
    "/logs/query",
    response_model=Dict[str, Any],
    summary="Query extraction pipeline logs",
    description="Query logged operations and errors with optional filtering.",
)
async def query_logs(payload: LogQueryRequest) -> Dict[str, Any]:
    """Query extraction pipeline logs with optional filtering."""
    entries = read_logs(
        log_type=payload.log_type,
        agent_id=payload.agent_id,
        operation=payload.operation,
        status=payload.status,
        limit=payload.limit,
    )
    return {
        "status": "ok",
        "total": len(entries),
        "entries": entries,
    }


# ── Database Access Management ───────────────────────────────────────

DB_CONFIG_FILE = "/etc/sc-oam/db-access.conf"


def _read_db_config() -> dict:
    """Read current DB access config from file."""
    config = {
        "access_mode": "lan",
        "allowed_ips": [],
    }
    if os.path.exists(DB_CONFIG_FILE):
        try:
            with open(DB_CONFIG_FILE, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("DB_ACCESS_MODE="):
                        config["access_mode"] = line.split("=", 1)[1]
                    elif line.startswith("DB_ALLOWED_IPS="):
                        ips_str = line.split("=", 1)[1]
                        config["allowed_ips"] = [ip.strip() for ip in ips_str.split(",") if ip.strip()]
        except Exception:
            pass
    return config


def _write_db_config(access_mode: str, allowed_ips: list) -> None:
    """Write DB access config to file for persistence and apply to PostgreSQL."""
    os.makedirs(os.path.dirname(DB_CONFIG_FILE), exist_ok=True)
    with open(DB_CONFIG_FILE, "w") as f:
        f.write(f"DB_ACCESS_MODE={access_mode}\n")
        f.write(f"DB_ALLOWED_IPS={','.join(allowed_ips)}\n")
    _regenerate_pg_hba_conf()
    _reload_postgresql()


def _regenerate_pg_hba_conf() -> None:
    """Regenerate pg_hba.conf inside the Docker container from the current config file."""
    config = _read_db_config()

    lines = [
        "# PostgreSQL Host-Based Authentication",
        "# Auto-generated at runtime - DO NOT EDIT DIRECTLY",
        f"# Mode: {config['access_mode']}",
        "",
        "# Local Docker network (Core backend)",
        "host    sc_oam_qa       oam_user        172.18.0.0/16           md5",
        "",
    ]

    if config["access_mode"] == "advanced" and config["allowed_ips"]:
        lines.append("# Advanced mode - specific Game Agent IPs only")
        for ip in config["allowed_ips"]:
            trimmed_ip = ip.strip()
            if trimmed_ip:
                lines.append(f"host    sc_oam_qa       oam_user        {trimmed_ip}/32           md5")
    else:
        lines.append("# Standard mode - entire LAN subnet")
        lines.append("host    sc_oam_qa       oam_user        192.168.1.0/24          md5")

    lines.append("")
    lines.append("# Deny everything else")
    lines.append("host    all             all             0.0.0.0/0               reject")

    pg_hba_content = "\n".join(lines) + "\n"

    # Write pg_hba.conf inside the Docker container
    import subprocess
    try:
        result = subprocess.run(
            [
                "docker", "exec", "sc-oam-app-qa-core-db-1",
                "bash", "-c",
                f"cat > /etc/postgresql/pg_hba.conf << 'EOF'\n{pg_hba_content}EOF"
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Failed to write pg_hba.conf: {result.stderr}")
    except Exception as e:
        raise RuntimeError(f"Failed to write pg_hba.conf: {e}")


def _reload_postgresql() -> bool:
    """Signal PostgreSQL to reload pg_hba.conf."""
    try:
        result = subprocess.run(
            ["docker", "exec", "sc-oam-app-qa-core-db-1", "pg_ctl", "reload", "-D", "/var/lib/postgresql/data"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return result.returncode == 0
    except Exception:
        return False


@router.get(
    "/database/config",
    response_model=Dict[str, Any],
    summary="Get DB access configuration",
    description="Returns the current PostgreSQL access configuration (access_mode and allowed_ips).",
)
async def get_db_access_config() -> Dict[str, Any]:
    """Get current DB access configuration."""
    config = _read_db_config()
    return {
        "access_mode": config["access_mode"],
        "allowed_ips": config["allowed_ips"],
        "lan_subnet": "192.168.1.0/24",
    }


@router.post("/api/database/config")
async def update_db_access_config(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update PostgreSQL access configuration at runtime.
    
    Payload:
    {
        "access_mode": "lan" | "advanced",
        "allowed_ips": ["192.168.1.10", "192.168.1.11"]  # only for advanced
    }
    """
    access_mode = payload.get("access_mode", "lan")
    allowed_ips = payload.get("allowed_ips", [])
    
    if access_mode not in ("lan", "advanced"):
        raise HTTPException(status_code=400, detail="access_mode must be 'lan' or 'advanced'")
    
    if access_mode == "advanced" and not allowed_ips:
        raise HTTPException(status_code=400, detail="allowed_ips required when access_mode is 'advanced'")
    
    # Validate IP format
    import ipaddress
    for ip in allowed_ips:
        try:
            ipaddress.ip_address(ip.strip())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid IP address: {ip}")
    
    _write_db_config(access_mode, allowed_ips)
    
    return {
        "status": "ok",
        "access_mode": access_mode,
        "allowed_ips": allowed_ips,
        "message": "Configuration applied. PostgreSQL reloaded.",
    }


@router.post("/api/database/reload")
async def reload_db_config() -> Dict[str, Any]:
    """Signal PostgreSQL to reload pg_hba.conf after config changes."""
    import subprocess
    try:
        result = subprocess.run(
            ["docker", "exec", "sc-oam-app-qa-core-db-1", "pg_ctl", "reload", "-D", "/var/lib/postgresql/data"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Reload failed: {result.stderr}")
        return {"status": "ok", "message": "PostgreSQL configuration reloaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/database/access-ips")
async def add_allowed_ip(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Add a single IP to the allowed list (advanced mode only)."""
    ip = payload.get("ip", "").strip()
    if not ip:
        raise HTTPException(status_code=400, detail="ip is required")
    
    import ipaddress
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid IP address: {ip}")
    
    config = _read_db_config()
    if config["access_mode"] != "advanced":
        raise HTTPException(status_code=400, detail="access_mode must be 'advanced' to add individual IPs")
    
    if ip in config["allowed_ips"]:
        return {"status": "ok", "message": f"IP {ip} already allowed", "allowed_ips": config["allowed_ips"]}
    
    config["allowed_ips"].append(ip)
    _write_db_config(config["access_mode"], config["allowed_ips"])
    
    return {
        "status": "ok",
        "message": f"IP {ip} added and applied.",
        "allowed_ips": config["allowed_ips"],
    }


@router.delete("/api/database/access-ips/{ip}")
async def remove_allowed_ip(ip: str) -> Dict[str, Any]:
    """Remove a single IP from the allowed list."""
    config = _read_db_config()
    
    if config["access_mode"] != "advanced":
        raise HTTPException(status_code=400, detail="access_mode must be 'advanced' to remove individual IPs")
    
    if ip not in config["allowed_ips"]:
        return {"status": "ok", "message": f"IP {ip} not in allowed list", "allowed_ips": config["allowed_ips"]}
    
    config["allowed_ips"].remove(ip)
    _write_db_config(config["access_mode"], config["allowed_ips"])
    
    return {
        "status": "ok",
        "message": f"IP {ip} removed and applied.",
        "allowed_ips": config["allowed_ips"],
    }
