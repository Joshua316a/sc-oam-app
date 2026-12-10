#!/usr/bin/env python3
"""
OAM Game Agent — Standalone Extraction Agent

A self-contained agent that:
  1. Discovers the local Star Citizen game installation on its host
  2. Registers itself with the Core OAMv2 backend via autodiscovery
  3. Sends periodic heartbeats to stay registered
  4. Reports discovered game environments as capabilities
  5. Can be configured by the Core backend via the agent settings endpoint
  6. Runs the extraction pipeline on discovered game data — mirroring the
     game client extraction process

This agent is designed to run on a PC with the Star Citizen game client
installed — either on the same host as Core or on a remote game machine.

Extraction Pipeline (mirrors Star Citizen game client process):
  ① Discover .p4k archives in each game environment
  ② Wait for extraction cooldown (game client enforces post-update cooldown)
  ③ Parse each .p4k archive via api/services/extraction.py
  ④ Categorize extracted data (ships, inventory, blueprints, unknown)
  ⑤ Deduplicate records across multiple archives
  ⑥ Create/update reference SQLite databases per category
  ⑦ Report extraction results to Core backend via agent config endpoint
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import psycopg2
from psycopg2 import sql as pg_sql
import sqlite3

# Allow running from the agents/game_agent directory with core_lib on the path
AGENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = AGENT_DIR.parent.parent  # sc-oam-app/
sys.path.insert(0, str(PROJECT_ROOT))

from core.database import SessionLocal
from core_lib.oam_agent_base import OAMBaseAgent, run_agent
from core_lib import get_env_bool
from core_lib.logging_manager import log_operation, log_error, read_logs
from core_lib.game_root import (
    detect_game_root,
    discover_game_environments,
    discover_all_game_environments,
    _has_mandatory_sc_files,
)
from api.services.extraction import run_extraction_pipeline
from api.models.extraction_job import ExtractionJob
from api.models.extraction_lock import ExtractionLock

# ─── Constants ──────────────────────────────────────────────────────────

AGENT_TYPE = "gameagnt"
AGENT_ROLE = "extraction"
DEFAULT_HEARTBEAT_INTERVAL = 15  # seconds — game agents heartbeat more frequently
EXTRACTION_COOLDOWN_SECONDS = 3600  # 1 hour between extractions (game client behavior)
EXTRACTION_OUTPUT_DIR = Path.home() / ".config" / "sc-oam-app" / "extraction" / "databases"

# Default: extraction is MANUAL only via Control Pane.
# Set OAM_AUTO_EXTRACT=true to enable automatic cooldown-based extraction.
AUTO_EXTRACT_ENABLED = get_env_bool("OAM_AUTO_EXTRACT", False)


# ─── Game Agent Class ───────────────────────────────────────────────────

class GameAgent(OAMBaseAgent):
    """
    Game Extraction Agent.

    On startup:
      1. Discovers the local Star Citizen installation
      2. Registers with the Core backend (autodiscovery)
      3. Reports discovered environments as capabilities

    The Core backend can configure this agent via:
      GET/PUT /api/agents/{agent_id}/config

    Local discovery:
      - Uses GAME_ROOT_PATH env var, or
      - Auto-scans common SC install locations

    Extraction pipeline mirrors the Star Citizen game client:
      - Watches for .p4k archive changes
      - Enforces cooldown after game updates
      - Parses archives, categorizes, deduplicates
      - Creates reference databases
      - Reports results to Core
    """

    def __init__(self, **kwargs):
        capabilities = kwargs.pop("capabilities", None) or [
            "game-environment-discovery",
            "extraction-pipeline",
            "p4k-archive-reading",
        ]

        super().__init__(
            agent_type=AGENT_TYPE,
            agent_role=AGENT_ROLE,
            capabilities=capabilities,
            version="0.1.0",
            heartbeat_interval=kwargs.pop("heartbeat_interval", DEFAULT_HEARTBEAT_INTERVAL),
            **kwargs,
        )

        # ── Game discovery state ─────────────────────────────────────
        self.game_root: Optional[str] = None
        self.discovered_environments: List[str] = []
        self.game_metadata: Dict[str, Any] = {}
        self.extraction_cooldown = EXTRACTION_COOLDOWN_SECONDS
        self.pause_at_transition: bool = False
        self.last_extraction: float = 0.0
        self.content_filter: Optional[Dict[str, Any]] = None

        # ── Track last known .p4k file states (for change detection) ──
        self._last_p4k_states: Dict[str, float] = {}  # filepath -> mtime

        # ── Track job start times for duration computation ──
        self._job_start_times: Dict[str, float] = {}  # job_id -> start timestamp

        # ── Build tracking state ──
        self.registered_builds: Dict[int, Dict[str, Any]] = {}  # build_number -> build info
        self._previous_builds: Dict[int, Dict[str, Any]] = {}   # build_number -> build info (previous cycle)
        self.core_backend_url: str = os.getenv("OAM_CORE_BACKEND_URL", "http://backend:8000/api")
        self._build_reconfirm_interval: float = 300.0  # 5 minutes between build reconfirmations
        self._last_build_reconfirm: float = 0.0
        self._core_was_reachable: bool = False

        # ── PostgreSQL sync credentials (from Core registration/config) ──
        self.db_username: Optional[str] = None
        self.db_password: Optional[str] = None
        self.db_schema: Optional[str] = None
        self._pg_conn: Optional[Any] = None
        self._last_synced_raw_id: int = 0
        self._last_synced_parsed_id: int = 0

        # ── Load any Core-provided config ────────────────────────────
        self._load_core_config()

    # ── Lifecycle ──────────────────────────────────────────────────────

    # ── Startup Recovery ──────────────────────────────────────────

    def _recover_stuck_jobs(self, stale_seconds: int = 1800) -> int:
        """Transition old 'running' jobs back to 'pending' so they can be retried.

        Jobs left in 'running' status after a Game Agent crash are never
        retried because _check_pending_extraction() only queries for
        'pending' jobs. This runs on every Game Agent startup to rescue
        orphaned jobs.
        """
        now = time.time()
        cutoff = now - stale_seconds
        recovered = 0
        try:
            db = SessionLocal()
            try:
                stuck = (
                    db.query(ExtractionJob)
                    .filter(
                        ExtractionJob.agent_id == self.agent_id,
                        ExtractionJob.status == "running",
                        ExtractionJob.started_at.isnot(None),
                        ExtractionJob.started_at < cutoff,
                    )
                    .all()
                )
                for job in stuck:
                    self.logger.warning(
                        "Recovering stuck job %s (status=running, started=%.1f, age=%.1fs)",
                        job.job_id,
                        job.started_at or 0,
                        now - (job.started_at or now),
                    )
                    job.status = "pending"
                    job.started_at = None
                    job.progress = 0.0
                    job.current_phase = None
                    job.error_message = None
                    recovered += 1
                if recovered:
                    db.commit()
            finally:
                db.close()
        except Exception as exc:
            self.logger.warning("Failed to recover stuck jobs: %s", exc)
        return recovered

    def _cleanup_stale_locks(self) -> int:
        """Release extraction locks that are held but expired.

        When the Game Agent crashes mid-extraction, its lock row may have
        released_at=NULL and an expired expires_at. New jobs for that build
        would be blocked indefinitely. This cleans them on startup.
        """
        cleaned = 0
        try:
            db = SessionLocal()
            try:
                stale = (
                    db.query(ExtractionLock)
                    .filter(
                        ExtractionLock.agent_id == self.agent_id,
                        ExtractionLock.released_at.is_(None),
                    )
                    .all()
                )
                for lock in stale:
                    is_expired = (
                        lock.expires_at is not None
                        and lock.expires_at <= datetime.utcnow()
                    )
                    if is_expired:
                        self.logger.warning(
                            "Releasing stale extraction lock for build %s "
                            "(acquired=%s, expires=%s)",
                            lock.build_number,
                            lock.acquired_at,
                            lock.expires_at,
                        )
                        lock.release()
                        cleaned += 1
                if cleaned:
                    db.commit()
            finally:
                db.close()
        except Exception as exc:
            self.logger.warning("Failed to cleanup stale locks: %s", exc)
        return cleaned

    def _run_diagnostics(self, job: ExtractionJob) -> Dict[str, Any]:
        """Run self-diagnostics on a failing extraction job.

        Checks the state of the job across all components:
        - Job record in PostgreSQL (status, progress, phase, error)
        - ExtractionDatabase registration in PostgreSQL
        - Agent heartbeat with Core backend
        - Backend API health
        - Recent error logs for this job_id

        Returns a structured diagnostic report dict.
        """
        import time as _time
        report: Dict[str, Any] = {
            "job_id": job.job_id,
            "diagnosed_at": _time.time(),
            "checks": {},
        }

        # ── 1. Job record state ──
        job_check = {
            "status": job.status,
            "progress": job.progress,
            "current_phase": job.current_phase,
            "error_message": job.error_message,
            "completed_phases": (
                json.loads(job.completed_phases) if job.completed_phases else []
            ),
            "phase_config": (
                json.loads(job.phase_config) if job.phase_config else {}
            ),
            "started_at": job.started_at,
            "completed_at": job.completed_at,
            "requested_at": job.requested_at,
            "files_processed": job.files_processed,
            "total_files": job.total_files,
            "record_counts": (
                json.loads(job.record_counts) if job.record_counts else {}
            ),
            "age_seconds": _time.time() - (job.started_at or _time.time()),
        }
        report["checks"]["job_record"] = job_check

        # ── 2. Database registration state ──
        db_check: Dict[str, Any] = {"found": False}
        try:
            db = SessionLocal()
            try:
                from api.models.extraction_database import ExtractionDatabase
                db_row = (
                    db.query(ExtractionDatabase)
                    .filter(ExtractionDatabase.job_id == job.job_id)
                    .first()
                )
                if db_row:
                    db_check = {
                        "found": True,
                        "database_name": db_row.database_name,
                        "database_tag": db_row.database_tag,
                        "environment": db_row.environment,
                        "enabled": db_row.enabled,
                        "loaded_at": db_row.loaded_at,
                        "record_counts": db_row.record_counts or {},
                        "phase_status": db_row.phase_status or [],
                        "extracted_at": db_row.extracted_at,
                    }
            finally:
                db.close()
        except Exception as exc:
            db_check = {"found": False, "error": str(exc)}
        report["checks"]["database_registration"] = db_check

        # ── 3. Agent heartbeat with Core ──
        heartbeat_check: Dict[str, Any] = {"reachable": False}
        try:
            core_url = os.environ.get(
                "OAM_CORE_BACKEND_URL", "http://backend:8000/api"
            )
            host_url = core_url.replace("backend:8000", "localhost:8000").replace(
                "backend:8001", "localhost:8001"
            ).replace("backend:8002", "localhost:8002")
            req = Request(f"{host_url}/health")
            with urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    heartbeat_check = {
                        "reachable": True,
                        "status": "ok",
                        "url": host_url,
                    }
        except Exception as exc:
            heartbeat_check = {"reachable": False, "error": str(exc)}
        report["checks"]["backend_health"] = heartbeat_check

        # ── 4. Agent heartbeat status ──
        agent_check: Dict[str, Any] = {
            "agent_id": self.agent_id,
            "last_heartbeat": self.last_heartbeat,
            "heartbeat_age_seconds": (
                _time.time() - self.last_heartbeat
                if self.last_heartbeat
                else None
            ),
        }
        report["checks"]["agent"] = agent_check

        # ── 5. Recent error logs for this job ──
        logs_check: Dict[str, Any] = {"entries": []}
        try:
            recent_errors = read_logs(
                log_type="errors",
                limit=50,
            )
            job_errors = [
                e
                for e in recent_errors
                if job.job_id in str(e.get("details", ""))
                or job.job_id in str(e.get("agent_id", ""))
            ]
            logs_check = {
                "entries": job_errors[:10],
                "total_error_entries": len(recent_errors),
            }
        except Exception as exc:
            logs_check = {"entries": [], "error": str(exc)}
        report["checks"]["recent_errors"] = logs_check

        # ── 6. Summary ──
        report["summary"] = {
            "likely_cause": report["checks"]["job_record"]["error_message"]
            or "Unknown",
            "backend_reachable": heartbeat_check.get("reachable", False),
            "database_registered": db_check.get("found", False),
            "database_enabled": db_check.get("enabled", False),
            "database_loaded": bool(db_check.get("loaded_at")),
            "phase_progress": {
                "completed_phases": job_check["completed_phases"],
                "current_phase": job_check["current_phase"],
                "progress_percent": job_check["progress"],
            },
        }

        return report

    def _check_stale_jobs(self, stale_seconds: int = 3600) -> int:
        """Fail 'running' jobs that haven't reported progress in stale_seconds.

        Before marking a job as failed, runs self-diagnostics to capture
        the state of the job across all components (frontend, backend, DB,
        Game Agent). The diagnostic report is stored on the job record for
        debugging in the Job History UI.

        Safety net between restarts: if a job has been 'running' for more than
        stale_seconds (default 1 hour) with no progress update, mark it as
        'failed' so it doesn't block the queue indefinitely.
        """
        now = time.time()
        cutoff = now - stale_seconds
        failed = 0
        try:
            db = SessionLocal()
            try:
                stale = (
                    db.query(ExtractionJob)
                    .filter(
                        ExtractionJob.agent_id == self.agent_id,
                        ExtractionJob.status == "running",
                        ExtractionJob.started_at.isnot(None),
                        ExtractionJob.started_at < cutoff,
                    )
                    .all()
                )
                for job in stale:
                    # Run self-diagnostics before marking as failed
                    diagnostic = self._run_diagnostics(job)
                    diagnostic_json = json.dumps(diagnostic)

                    self.logger.warning(
                        "Failing stale job %s (status=running, started=%.1f, age=%.1fs). "
                        "Diagnostic report: %s",
                        job.job_id,
                        job.started_at or 0,
                        now - (job.started_at or now),
                        diagnostic_json[:200],
                    )
                    job.status = "failed"
                    job.completed_at = now
                    job.error_message = (
                        f"Job stalled for {stale_seconds}s with no progress update. "
                        f"Diagnostic report stored on job record."
                    )
                    job.diagnostic_report = diagnostic_json
                    failed += 1
                if failed:
                    db.commit()
            finally:
                db.close()
        except Exception as exc:
            self.logger.warning("Failed to check stale jobs: %s", exc)
        return failed

    def start(self) -> None:
        """Start the Game Agent.

        Discovers Star Citizen installations BEFORE registering with Core.
        If no game installation is found, the agent logs a clear error and
        exits without registering — preventing orphan agents with no
        environments to extract.
        """
        # Discover games BEFORE registering with Core
        self._discover_games()

        if not self.discovered_environments:
            self.logger.error(
                "No Star Citizen installation found on this host. "
                "Game Agent will NOT register with Core. "
                "Set GAME_ROOT_PATH to a valid SC installation folder "
                "containing Data.p4k archives, or ensure game data is "
                "installed at the default location.",
                extra={"agent_id": self.agent_id},
            )
            self.stop()
            return

        # Recover jobs stuck in 'running' from a previous crash
        recovered = self._recover_stuck_jobs()
        if recovered:
            self.logger.info(
                "Recovered %d stuck extraction job(s) back to pending",
                recovered,
            )

        # Release stale extraction locks from a previous crash
        cleaned = self._cleanup_stale_locks()
        if cleaned:
            self.logger.info(
                "Released %d stale extraction lock(s)",
                cleaned,
            )

        # Register with Core via base class start()
        super().start()

    def run(self) -> None:
        """Main agent loop — discover games, register, heartbeat, extract."""
        self.logger.info(
            "Game Agent run loop starting",
            extra={
                "agent_id": self.agent_id,
                "game_root": self.game_root,
                "environments": self.discovered_environments,
            },
        )

        while self.is_running():
            # Re-discover games periodically (new installs, patches, etc.)
            self._discover_games()

            # Register any newly discovered builds with Core
            self._register_discovered_builds()

            # Detect build changes (removed/updated environments/builds)
            self._detect_build_changes()

            # Periodic reconfirmation of builds with Core
            self._reconfirm_builds_with_core()

            # Update capabilities with current environments
            self._update_capabilities()

            # Forward local logs to Core once connected
            self._forward_logs_to_core()

            # Fail any jobs stuck in 'running' for too long (stale watcher)
            self._check_stale_jobs()

            # Check if Control Pane requested extraction (bypasses cooldown)
            pending_jobs = self._check_pending_extraction()
            for job in pending_jobs:
                self._run_requested_extraction(job)

            # Check for .p4k changes and run extraction if due
            # Default: extraction is MANUAL only (OAM_AUTO_EXTRACT=false).
            # Automatic cooldown-based extraction requires OAM_AUTO_EXTRACT=true.
            if AUTO_EXTRACT_ENABLED and self.discovered_environments and self._extraction_due():
                self._run_extraction_cycle()

            # Sleep (interruptible — respects shutdown signals)
            self.sleep(30)

        self.logger.info(
            "Game Agent run loop ended",
            extra={"agent_id": self.agent_id, "environments": self.discovered_environments},
        )

    # ── Game Discovery ─────────────────────────────────────────────────

    def _discover_games(self) -> List[str]:
        """Discover Star Citizen installations on this host.

        Discovers environments but does NOT register builds with Core.
        Build registration is handled by _register_discovered_builds()
        after the agent has successfully registered with Core.

        Priority:
          1. Core backend config (via /api/agents/{agent_id}/config)
          2. GAME_ROOT_PATH env var
          3. Auto-detection across all platforms (Windows, Linux, macOS, WSL)

        Returns:
            List of environment names discovered.
        """
        try:
            # ① Core backend config (highest priority)
            config_game_root = self._get_configured_game_root()
            if config_game_root and Path(config_game_root).is_dir():
                self.game_root = config_game_root
                self.logger.info(
                    "Using Core-configured game root",
                    extra={"agent_id": self.agent_id, "game_root": self.game_root},
                )
                envs = discover_game_environments(self.game_root)
                self.discovered_environments = envs
                self._store_game_metadata(envs)
                return envs

            # ② GAME_ROOT_PATH env var
            game_root = os.getenv("GAME_ROOT_PATH")
            if game_root and Path(game_root).is_dir():
                self.game_root = game_root
                self.logger.debug(
                    "Using GAME_ROOT_PATH for game discovery",
                    extra={"agent_id": self.agent_id, "game_root": game_root},
                )
                envs = discover_game_environments(self.game_root)
                self.discovered_environments = envs
                self._store_game_metadata(envs)
                return envs

            # ③ Auto-detect all installations on this host
            discovered = discover_all_game_environments()
            if discovered:
                self.discovered_environments = [e["environment"] for e in discovered]
                self.game_root = discovered[0]["path"]

                for env_info in discovered:
                    env_name = env_info["environment"]
                    env_path = Path(env_info["path"])
                    build_number = env_info.get("build_number")

                    # Store metadata
                    self.game_metadata[env_name] = {
                        "path": str(env_path),
                        "has_build_manifest": env_info.get("has_manifest", False),
                        "has_data_p4k": env_info.get("has_data_p4k", False),
                        "build_number": build_number,
                        "discovered_at": time.time(),
                    }

                self.logger.info(
                    "Auto-discovered game environments",
                    extra={
                        "agent_id": self.agent_id,
                        "environments": self.discovered_environments,
                        "game_root": self.game_root,
                    },
                )
                self.logger.info(
                    "Game environments discovered",
                    extra={
                        "agent_id": self.agent_id,
                        "environments": self.discovered_environments,
                        "game_root": self.game_root,
                        "count": len(self.discovered_environments),
                    },
                )
                return self.discovered_environments
            else:
                self.game_root = None
                self.discovered_environments = []
                self.game_metadata = {}
                self.logger.warning(
                    "No Star Citizen installation found on this host",
                    extra={"agent_id": self.agent_id},
                )
                return []

        except Exception as exc:
            self.logger.error(
                "Game discovery failed: %s", exc,
                extra={"agent_id": self.agent_id, "error": str(exc)},
            )
            return []

    def _store_game_metadata(self, envs: List[str]) -> None:
        """Store metadata for discovered environments."""
        self.game_metadata = {}
        for env in envs:
            env_path = Path(self.game_root) / env if self.game_root else None
            if env_path and env_path.is_dir():
                manifest_data = self._read_game_version(env_path)
                build_number = manifest_data.get("build_number")
                self.game_metadata[env] = {
                    "path": str(env_path),
                    "has_build_manifest": (env_path / "build_manifest.id").exists(),
                    "has_data_p4k": (env_path / "Data.p4k").exists(),
                    "build_number": build_number,
                    "version": manifest_data.get("version", "unknown"),
                    "discovered_at": time.time(),
                }
            else:
                self.game_metadata[env] = {
                    "path": str(env_path) if env_path else None,
                    "has_build_manifest": False,
                    "has_data_p4k": False,
                    "build_number": None,
                    "version": "unknown",
                    "discovered_at": time.time(),
                }

    def _register_discovered_builds(self) -> None:
        """Register any discovered builds not yet registered with Core.

        Called after agent registration with Core, during each extraction
        cycle in run(). Only registers builds that haven't been registered
        yet (tracked by self.registered_builds).
        """
        for env in self.discovered_environments:
            if env in [b.get("environment") for b in self.registered_builds.values()]:
                continue  # Already registered

            env_path = Path(self.game_root) / env if self.game_root else None
            if not env_path or not env_path.is_dir():
                continue

            manifest_data = self._read_game_version(env_path)
            build_number = manifest_data.get("build_number")
            if build_number:
                self._register_build_with_core(env, build_number, env_path)

    def _detect_build_changes(self) -> None:
        """Detect build changes since last cycle and sync with Core.

        Detects three scenarios:
          1. New builds discovered → register with Core
          2. Builds removed (environment deleted, game uninstalled) → deregister from Core
          3. Builds updated (same environment, new build number after patch) → deregister old, register new
        """
        current_builds: Dict[int, Dict[str, Any]] = {}
        for env in self.discovered_environments:
            env_path = Path(self.game_root) / env if self.game_root else None
            if not env_path or not env_path.is_dir():
                continue
            manifest_data = self._read_game_version(env_path)
            build_number = manifest_data.get("build_number")
            if build_number:
                current_builds[build_number] = {
                    "environment": env,
                    "game_version": manifest_data.get("version", "unknown"),
                    "path": env_path,
                }

        # ── Scenario 2: Removed builds ──
        # Builds that were previously registered but no longer exist on disk
        for bn in list(self._previous_builds.keys()):
            if bn not in current_builds:
                old_info = self._previous_builds[bn]
                self._deregister_build_with_core(bn, old_info["environment"])
                if bn in self.registered_builds:
                    del self.registered_builds[bn]
                self.logger.info(
                    "Build removed from host — deregistered from Core",
                    extra={
                        "agent_id": self.agent_id,
                        "build_number": bn,
                        "environment": old_info["environment"],
                    },
                )

        # ── Scenario 1 & 3: New and Updated builds ──
        for bn, info in current_builds.items():
            if bn not in self._previous_builds:
                # New build discovered
                self._register_build_with_core(info["environment"], bn, info["path"])
            elif (
                self._previous_builds[bn]["environment"] != info["environment"]
                or self._previous_builds[bn]["game_version"] != info["game_version"]
            ):
                # Build updated (environment changed or build number changed after patch)
                old_info = self._previous_builds[bn]
                self._deregister_build_with_core(bn, old_info["environment"])
                if bn in self.registered_builds:
                    del self.registered_builds[bn]
                self._register_build_with_core(info["environment"], bn, info["path"])
                self.logger.info(
                    "Build updated — deregistered old, registered new",
                    extra={
                        "agent_id": self.agent_id,
                        "build_number": bn,
                        "old_environment": old_info["environment"],
                        "new_environment": info["environment"],
                    },
                )

        self._previous_builds = current_builds

    def _deregister_build_with_core(self, build_number: int, environment: str) -> None:
        """Deregister a build from Core backend.

        Called when a build is removed from the local host or its build
        number changes. Also unassigns any extraction source assignment.
        """
        try:
            self._delete_json(f"/api/agents/builds/{build_number}", {"agent_id": self.agent_id})
            self.logger.info(
                "Build deregistered from Core",
                extra={
                    "agent_id": self.agent_id,
                    "build_number": build_number,
                    "environment": environment,
                },
            )
        except Exception as exc:
            self.logger.warning(
                "Failed to deregister build %s from Core: %s",
                build_number, exc,
                extra={"agent_id": self.agent_id, "build_number": build_number, "error": str(exc)},
            )

    def _reconfirm_builds_with_core(self) -> None:
        """Periodically re-confirm all registered builds with Core backend.

        Called every _build_reconfirm_interval seconds (default 5 minutes).
        Ensures Core still knows about our builds, especially after connection
        loss and reconnection. Re-posting registration is idempotent on the
        backend side (it upserts).
        """
        now = time.time()
        if now - self._last_build_reconfirm < self._build_reconfirm_interval:
            return
        self._last_build_reconfirm = now

        for bn, info in self.registered_builds.items():
            env_path = Path(self.game_root) / info["environment"] if self.game_root else None
            if env_path and env_path.is_dir():
                self._register_build_with_core(info["environment"], bn, env_path)

    def _get_configured_game_root(self) -> Optional[str]:
        """Check if Core backend has configured a specific game root path for this agent."""
        try:
            config = self._post_json(f"/api/agents/{self.agent_id}/config", {})
            game_root = config.get("game_root_path")
            if game_root:
                return game_root
        except Exception as exc:
            self.logger.debug(
                "No Core config available: %s", exc,
                extra={"agent_id": self.agent_id},
            )
        return None

    def _update_capabilities(self) -> None:
        """Update advertised capabilities with discovered environments."""
        env_caps = [f"game-env:{env}" for env in self.discovered_environments]
        base_caps = [
            "game-environment-discovery",
            "extraction-pipeline",
            "p4k-archive-reading",
        ]
        self.capabilities = base_caps + env_caps

    # ── Log Forwarding to Core ──────────────────────────────────────────

    def _forward_logs_to_core(self) -> None:
        """Forward locally-stored log entries to Core backend.

        Reads log entries from the local logging manager and POSTs them
        to Core's /agents/{agent_id}/logs endpoint. Errors are silently
        ignored if Core is unreachable — logs remain on disk for later
        retry.
        """
        try:
            entries = read_logs(limit=50)
            if not entries:
                return
            self._post_json(f"/agents/{self.agent_id}/logs", {"entries": entries})
        except Exception:
            # Core may not be reachable yet — logs stay on disk for retry
            pass

    # ── Build Registration (Autodiscovery → Core) ──────────────────────

    def _register_build_with_core(self, environment: str, build_number: int, env_path: Path) -> None:
        """Register a discovered game build with Core backend.

        Steps:
          1. POST /api/agents/builds/register — register the build
          2. POST /api/agents/builds/{build_number}/assign — claim as extraction source
        """
        if build_number in self.registered_builds:
            return  # Already registered this build

        try:
            # Read version info from manifest
            version_info = self._read_game_version(env_path)
            game_version = version_info.get("version", "unknown")

            # ① Register the build with Core
            register_payload = {
                "build_number": build_number,
                "game_version": game_version,
                "environment": environment,
            }
            self._post_json("/api/agents/builds/register", register_payload)

            # ② Assign this agent as primary extraction source for the build
            assign_payload = {
                "agent_id": self.agent_id,
                "role": "primary",
            }
            self._post_json(f"/api/agents/builds/{build_number}/assign", assign_payload)

            self.registered_builds[build_number] = {
                "environment": environment,
                "game_version": game_version,
                "assigned_at": time.time(),
            }

            self.logger.info(
                "Build registered with Core — Build %s (Environment: %s)",
                build_number,
                environment,
                extra={
                    "agent_id": self.agent_id,
                    "build_number": build_number,
                    "environment": environment,
                },
            )
            # Log build registration to extraction pipeline log
            log_operation(
                self.agent_id,
                "build_register",
                "completed",
                {
                    "build_number": build_number,
                    "environment": environment,
                    "game_version": game_version,
                },
            )

        except Exception as exc:
            self.logger.warning(
                "Failed to register build %s with Core: %s",
                build_number, exc,
                extra={"agent_id": self.agent_id, "build_number": build_number, "error": str(exc)},
            )

    def _read_game_version(self, env_path: Path) -> Dict[str, Any]:
        """Read game version and build number from build_manifest.id or return defaults."""
        manifest_path = env_path / "build_manifest.id"
        try:
            manifest = json.loads(manifest_path.read_text())
            data = manifest.get("Data", {})
            return {
                "version": data.get("Version", "unknown"),
                "build_number": self._extract_build_number(data),
            }
        except (OSError, ValueError):
            return {"version": "unknown", "build_number": None}

    @staticmethod
    def _extract_build_number(manifest_data: Dict[str, Any]) -> Optional[int]:
        """Extract a numeric build number from manifest data.

        Tries 'RequestedP4ChangeNum' first, then falls back to parsing version.
        """
        try:
            change_num = manifest_data.get("RequestedP4ChangeNum", "")
            if change_num:
                return int(change_num)
        except (ValueError, TypeError):
            pass
        return None

    def _post_json(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """POST JSON to Core backend and return parsed response.

        The core_backend_url already includes the /api prefix (e.g.
        http://backend:8000/api), so paths should be relative to that
        (e.g. /agents/builds/register, not /api/agents/builds/register).
        """
        base = self.core_backend_url.rstrip("/")
        # Normalize path: strip leading /api/ if base already ends with /api
        if base.endswith("/api") and path.startswith("/api/"):
            path = path[len("/api"):]  # strip /api, keep leading /
        elif base.endswith("/api") and path.startswith("/api"):
            path = path[len("/api"):]
        url = f"{base}{path}"
        data = json.dumps(payload).encode()
        req = Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    def _get_json(self, path: str) -> Dict[str, Any]:
        """GET JSON from Core backend and return parsed response.

        The core_backend_url already includes the /api prefix (e.g.
        http://backend:8000/api), so paths should be relative to that
        (e.g. /agents/{id}/extract-pending, not /api/agents/{id}/extract-pending).
        """
        base = self.core_backend_url.rstrip("/")
        if base.endswith("/api") and path.startswith("/api/"):
            path = path[len("/api"):]
        elif base.endswith("/api") and path.startswith("/api"):
            path = path[len("/api"):]
        url = f"{base}{path}"
        req = Request(url, headers={"Content-Type": "application/json"}, method="GET")
        with urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    def _delete_json(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """DELETE JSON to Core backend and return parsed response.

        The core_backend_url already includes the /api prefix (e.g.
        http://backend:8000/api), so paths should be relative to that
        (e.g. /builds/{build_number}/extraction-lock, not /api/agents/builds/{build_number}/extraction-lock).
        """
        base = self.core_backend_url.rstrip("/")
        if base.endswith("/api") and path.startswith("/api/"):
            path = path[len("/api"):]
        elif base.endswith("/api") and path.startswith("/api"):
            path = path[len("/api"):]
        url = f"{base}{path}"
        data = json.dumps(payload).encode()
        req = Request(url, data=data, headers={"Content-Type": "application/json"}, method="DELETE")
        with urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    # ── Extraction Pipeline (mirrors Star Citizen game client) ─────────

    def _extraction_due(self) -> bool:
        """Return True if the extraction cooldown has elapsed."""
        return (time.time() - self.last_extraction) >= self.extraction_cooldown

    def _scan_p4k_files(self, env_path: Path) -> List[Path]:
        """Scan a game environment for .p4k archive files.

        Mirrors the game client's archive discovery — scans the environment
        directory recursively for all .p4k files.
        """
        if not env_path or not env_path.is_dir():
            return []
        return sorted(env_path.rglob("*.p4k"))

    def _p4k_changed(self) -> bool:
        """Detect if any .p4k file has been added, removed, or modified.

        Mirrors the game client's change detection — after a game patch
        updates archives, extraction should run after cooldown.
        """
        current_states: Dict[str, float] = {}
        for env in self.discovered_environments:
            env_path = Path(self.game_root) / env if self.game_root else None
            if not env_path:
                continue
            for p4k in self._scan_p4k_files(env_path):
                try:
                    current_states[str(p4k)] = p4k.stat().st_mtime
                except OSError:
                    continue

        if current_states != self._last_p4k_states:
            self._last_p4k_states = current_states
            return True
        return False

    def _run_extraction_cycle(self) -> None:
        """Run the full extraction pipeline for all discovered environments.

        Mirrors the Star Citizen game client extraction process:
          ① Scan each environment for .p4k archives
          ② Parse each archive via run_extraction_pipeline
          ③ Categorize records (ships, inventory, blueprints, unknown)
          ④ Deduplicate across archives
          ⑤ Create/update reference SQLite databases
          ⑥ Report results to Core backend
        """
        self.logger.info(
            "Starting extraction cycle",
            extra={
                "agent_id": self.agent_id,
                "environments": self.discovered_environments,
                "cooldown_seconds": self.extraction_cooldown,
            },
        )

        all_results: Dict[str, Any] = {
            "environments": {},
            "total_p4k_files": 0,
            "total_records": {},
            "databases_created": {},
            "extraction_timestamp": time.time(),
        }

        for env in self.discovered_environments:
            env_path = Path(self.game_root) / env if self.game_root else None
            self.logger.info(
                "Extracting environment: %s",
                env,
                extra={"agent_id": self.agent_id, "environment": env, "path": str(env_path) if env_path else None},
            )

            # ① Scan for .p4k archives
            p4k_files = self._scan_p4k_files(env_path)
            self.logger.info(
                "Found %d .p4k archives in %s",
                len(p4k_files), env,
                extra={"agent_id": self.agent_id, "environment": env, "p4k_count": len(p4k_files)},
            )

            if not p4k_files:
                all_results["environments"][env] = {
                    "status": "no_files",
                    "p4k_files_scanned": 0,
                    "message": f"No .p4k files found in {env_path}",
                }
                continue

            # ②-③ Parse all archives and aggregate records
            build_number = self.game_metadata.get(env, {}).get("build_number")
            release_version = "UNKNOWN"
            if build_number:
                try:
                    from core_lib.patch_notes import resolve_release_from_build
                    release_version, _, _ = resolve_release_from_build(build_number, env)
                except Exception:
                    pass
            timestamp_str = time.strftime('%Y-%m-%dT%H:%M', time.localtime())
            output_db_path = EXTRACTION_OUTPUT_DIR / f"{release_version}-{env}-{build_number}_{timestamp_str}.db"
            self._current_output_db_path = output_db_path

            # Generate a job_id for extraction partitioning (solves chicken-and-egg:
            # job_id is known before extraction, unlike database_tag which is only
            # computed at registration time).
            import uuid as _uuid
            job_id = f"extract-auto-{_uuid.uuid4().hex[:12]}"

            try:
                result = run_extraction_pipeline(
                    input_folder=env_path,
                    output_db_path=output_db_path,
                    overwrite=False,
                    max_files=0,      # unlimited
                    max_records=0,    # unlimited — capture everything
                    state_dir=output_db_path.parent,   # cache state for resume
                    section_yield_sleep=0.05,          # balance system load
                    pause_at_transition=self.pause_at_transition,  # pause at phase transitions
                    db_session_factory=SessionLocal,  # Write directly to PostgreSQL
                    job_id=job_id,  # Job ID for extraction partitioning
                    content_filter=self.content_filter,
                )

                if result.get("status") == "success":
                    total_metadata = result.get("total_metadata_records", 0)
                    total_content = result.get("total_content_records", 0)
                    total_dcb = result.get("total_dcb_records", 0)
                    all_results["environments"][env] = {
                        "status": "success",
                        "p4k_files_scanned": result.get("p4k_files_scanned", 0),
                        "total_records": total_metadata,
                        "databases_created": result.get("databases_created", {}),
                    }
                    all_results["total_p4k_files"] += result.get("p4k_files_scanned", 0)

                    # Aggregate record counts
                    all_results["total_records_env"] = all_results.get("total_records_env", 0) + total_metadata

                    # Track database paths and register each database with Core
                    for cat, db_path in result.get("databases_created", {}).items():
                        all_results["databases_created"][f"{env}_{cat}"] = db_path

                        # Register the extracted database with Core
                        build_number = self.game_metadata.get(env, {}).get("build_number")
                        if build_number:
                            # Compute release version for database naming
                            release_version = "UNKNOWN"
                            try:
                                from core_lib.patch_notes import resolve_release_from_build
                                release_version, _, _ = resolve_release_from_build(build_number, env)
                            except Exception:
                                pass
                            timestamp_str = time.strftime('%Y-%m-%dT%H:%M', time.localtime())

                            # Per-table record counts for each database category
                            if cat == "raw_entries":
                                record_counts = {"raw": total_metadata}
                            elif cat == "parsed_content":
                                record_counts = {"parsed_content": total_content}
                            elif cat == "oam_records":
                                record_counts = {"oam_records": total_dcb}
                            else:
                                record_counts = {"raw": total_metadata}

                            self._register_extracted_database(
                                build_number=build_number,
                                database_path=f"postgresql://oam_user:password@db:5432/sc_oam_qa",
                                database_name=f"{release_version}-{env}-{build_number}_{timestamp_str}.db",
                                record_counts=record_counts,
                                environment=env,
                                phase_status=result.get("phase_status", []),
                                job_id=job_id,
                            )

                    self.logger.info(
                        "Extraction successful for %s: %d files, %d records",
                        env,
                        result.get("p4k_files_scanned", 0),
                        total_metadata,
                    )
                    # Final job status update — mark as completed with all phases
                    completed_phases = result.get("completed_phases", [])
                    try:
                        self._post_json(f"/agents/jobs/{job_id}/status", {
                            "status": "completed",
                            "progress": 100.0,
                            "current_phase": "complete",
                            "completed_phases": completed_phases,
                            "record_counts": {
                                "phase": "complete",
                                "status": "completed",
                                "records_count": total_metadata + total_content + total_dcb,
                                "details": {
                                    "metadata_records": total_metadata,
                                    "content_records": total_content,
                                    "dcb_records": total_dcb,
                                    "phases_completed": completed_phases,
                                },
                            },
                        })
                    except Exception as exc:
                        self.logger.warning(
                            "Failed to report final job status for %s: %s",
                            job_id, exc,
                            extra={"agent_id": self.agent_id},
                        )
                    # Log extraction completion
                    log_operation(
                        self.agent_id,
                        "extraction",
                        "completed",
                        {
                            "environment": env,
                            "build_number": self.game_metadata.get(env, {}).get("build_number"),
                            "p4k_files_scanned": result.get("p4k_files_scanned", 0),
                            "total_records": total_metadata,
                            "databases_created": len(result.get("databases_created", {})),
                        },
                    )
                else:
                    all_results["environments"][env] = {
                        "status": "failed",
                        "message": result.get("message", "unknown error"),
                    }
                    self.logger.warning(
                        "Extraction failed for %s: %s",
                        env,
                        result.get("message", "unknown error"),
                    )
                    # Log extraction failure
                    log_error(
                        self.agent_id,
                        "extraction",
                        result.get("message", "unknown error"),
                        {
                            "environment": env,
                            "build_number": self.game_metadata.get(env, {}).get("build_number"),
                        },
                    )

            except Exception as exc:  # pragma: no cover - defensive
                self.logger.error(
                    "Extraction error for %s: %s",
                    env, exc,
                    extra={"agent_id": self.agent_id, "environment": env, "error": str(exc)},
                )
                # Log extraction exception
                log_error(
                    self.agent_id,
                    "extraction",
                    str(exc),
                    {
                        "environment": env,
                        "build_number": self.game_metadata.get(env, {}).get("build_number"),
                    },
                )
                all_results["environments"][env] = {
                    "status": "error",
                    "message": str(exc),
                }

        # ⑥ Update extraction timestamp
        self.last_extraction = time.time()

        # ⑦ Save extraction results as Core-configurable metadata
        self._save_extraction_results(all_results)

        self.logger.info(
            "Extraction cycle complete",
            extra={
                "agent_id": self.agent_id,
                "total_p4k_files": all_results["total_p4k_files"],
                "total_records": all_results["total_records"],
                "databases": len(all_results["databases_created"]),
            },
        )

    # ── Control Pane Extraction Requests ──────────────────────────────

    def _check_pending_extraction(self) -> List[Dict[str, Any]]:
        """Check Core backend for pending extraction requests from Control Pane.

        Called by Game Agent on each run cycle. Returns a list of pending
        job dicts that the agent should execute.
        """
        try:
            resp = self._get_json(f"/api/agents/{self.agent_id}/extract-pending")
            if resp.get("pending"):
                return resp.get("jobs", [])
        except Exception as exc:  # pragma: no cover - defensive
            self.logger.debug(
                "No pending extraction requests: %s", exc,
                extra={"agent_id": self.agent_id},
            )
        return []

    def _run_requested_extraction(self, job: Dict[str, Any]) -> None:
        """Run an extraction requested by the Control Pane.

        Bypasses the normal cooldown since this is a user-initiated request.
        Reports progress back to Core via the job status endpoint.

        Per-job override: ``pause_at_transition`` from the job request takes
        precedence over the agent-level config setting.
        """
        job_id = job.get("job_id")
        environment = job.get("environment")
        build_number = job.get("build_number")
        # If build_number not provided in job request, look it up from discovered game metadata
        if not build_number and environment in self.game_metadata:
            build_number = self.game_metadata[environment].get("build_number")

        self.logger.info(
            "Running Control Pane extraction request",
            extra={
                "agent_id": self.agent_id,
                "job_id": job_id,
                "environment": environment,
                "build_number": build_number,
            },
        )

        # ① Mark job as running
        # Count total p4k files for progress reporting
        total_p4k = 0
        try:
            env_path_for_count = None
            if self.game_root:
                candidate = Path(self.game_root) / environment
                if candidate.is_dir():
                    env_path_for_count = candidate
            elif environment in self.game_metadata:
                env_path_for_count = Path(self.game_metadata[environment].get("path", ""))
            if env_path_for_count:
                total_p4k = len(list(env_path_for_count.rglob("*.p4k")))
        except Exception:
            pass
        try:
            start_time = time.time()
            self._job_start_times[job_id] = start_time
            self._post_json(f"/agents/jobs/{job_id}/status", {
                "status": "running",
                "started_at": start_time,
                "progress": 0.0,
                "current_phase": "Starting extraction",
                "files_processed": 0,
                "total_files": total_p4k,
            })
        except Exception as exc:
            self.logger.warning(
                "Failed to mark job %s as running: %s", job_id, exc,
                extra={"agent_id": self.agent_id, "job_id": job_id},
            )

        # ② Find the environment path
        env_path = None
        if self.game_root:
            candidate = Path(self.game_root) / environment
            if candidate.is_dir():
                env_path = candidate
        elif environment in self.game_metadata:
            env_path = Path(self.game_metadata[environment].get("path", ""))

        if not env_path or not env_path.is_dir():
            self.logger.error(
                "Environment path not found for %s", environment,
                extra={"agent_id": self.agent_id, "environment": environment},
            )
            try:
                start_time = self._job_start_times.pop(job_id, time.time())
                duration = time.time() - start_time
                self._post_json(f"/agents/jobs/{job_id}/status", {
                    "status": "failed",
                    "completed_at": time.time(),
                    "error_message": f"Environment path not found: {environment}",
                    "diagnostic_report": {
                        "duration_seconds": duration,
                        "summary": {
                            "likely_cause": f"Environment path not found: {environment}",
                            "backend_reachable": True,
                            "database_registered": False,
                            "database_enabled": False,
                            "database_loaded": False,
                            "phase_progress": {
                                "completed_phases": [],
                                "current_phase": None,
                                "progress_percent": 0.0,
                            },
                        },
                    },
                })
            except Exception:
                pass
            return

        # ③ Acquire serial extraction lock (only one agent extracts a build at a time)
        lock_acquired = False
        try:
            lock_resp = self._post_json(f"/agents/builds/{build_number}/extraction-lock", {
                "agent_id": self.agent_id,
            })
            if lock_resp.get("locked"):
                lock_acquired = True
                self.logger.info(
                    "Extraction lock acquired",
                    extra={
                        "agent_id": self.agent_id,
                        "job_id": job_id,
                        "build_number": build_number,
                    },
                )
            else:
                self.logger.warning(
                    "Extraction lock denied — held by %s",
                    lock_resp.get("held_by", "unknown"),
                    extra={
                        "agent_id": self.agent_id,
                        "job_id": job_id,
                        "build_number": build_number,
                    },
                )
                try:
                    start_time = self._job_start_times.pop(job_id, time.time())
                    duration = time.time() - start_time
                    self._post_json(f"/agents/jobs/{job_id}/status", {
                        "status": "failed",
                        "completed_at": time.time(),
                        "error_message": f"Extraction lock held by {lock_resp.get('held_by', 'unknown')}",
                        "diagnostic_report": {
                            "duration_seconds": duration,
                            "summary": {
                                "likely_cause": f"Extraction lock held by {lock_resp.get('held_by', 'unknown')}",
                                "backend_reachable": True,
                                "database_registered": False,
                                "database_enabled": False,
                                "database_loaded": False,
                                "phase_progress": {
                                    "completed_phases": [],
                                    "current_phase": None,
                                    "progress_percent": 0.0,
                                },
                            },
                        },
                    })
                except Exception:
                    pass
                return
        except Exception as exc:
            self.logger.warning(
                "Failed to acquire extraction lock: %s", exc,
                extra={"agent_id": self.agent_id, "job_id": job_id, "build_number": build_number},
            )
            try:
                self._post_json(f"/agents/jobs/{job_id}/status", {
                    "status": "failed",
                    "completed_at": time.time(),
                    "error_message": f"Failed to acquire extraction lock: {exc}",
                })
            except Exception:
                pass
            return

        # ④ Run extraction pipeline
        from pathlib import Path as _Path
        from api.services.extraction import run_extraction_pipeline

        release_version = "UNKNOWN"
        if build_number:
            try:
                from core_lib.patch_notes import resolve_release_from_build
                release_version, _, _ = resolve_release_from_build(build_number, environment)
            except Exception:
                pass
        timestamp_str = time.strftime('%Y-%m-%dT%H:%M', time.localtime())
        output_db_path = EXTRACTION_OUTPUT_DIR / f"{release_version}-{environment}-{build_number}_{timestamp_str}.db"
        self._current_output_db_path = output_db_path

        # job_id is already available from the job dict (received from Core API).
        # Use it for extraction partitioning - no need to compute database_tag here.

        try:
            # ── Progress callback: report per-file progress to Core ──
            total_p4k = len(list(env_path.rglob("*.p4k")))
            files_done = [0]

            def report_progress(pct: float, current_file: str) -> None:
                files_done[0] += 1
                try:
                    self._post_json(f"/agents/jobs/{job_id}/status", {
                        "status": "running",
                        "progress": round(pct, 1),
                        "current_phase": f"Processing: {current_file}",
                        "files_processed": files_done[0],
                        "total_files": total_p4k,
                    })
                except Exception:
                    pass  # Don't fail extraction if progress reporting fails

            # ── Per-job pause_at_transition override ──
            # Job-level setting takes precedence over agent-level config.
            job_pause = job.get("pause_at_transition")
            effective_pause_at_transition = (
                job_pause if job_pause is not None else self.pause_at_transition
            )

            # Store current environment for SQLite sync path resolution
            self._current_environment = environment
            # Store current job_id for phase sync callback
            self._current_extraction_job_id = job_id

            # Extract phase configuration from job (default: metadata-only extraction)
            job_phase_config = job.get("phase_config") or {
                "phase_0_dcb": True,
                "phase_1_metadata": True,
                "phase_2_content": False,
            }
            job_completed_phases = job.get("completed_phases") or []

            result = run_extraction_pipeline(
                input_folder=env_path,
                output_db_path=output_db_path,
                overwrite=True,
                max_files=0,
                max_records=0,
                state_dir=output_db_path.parent,
                section_yield_sleep=0.05,
                phase_config=job_phase_config,
                completed_phases=job_completed_phases,
                pause_at_transition=effective_pause_at_transition,
                pause_check_callback=self._check_pause_requested,
                progress_callback=report_progress,
                db_session_factory=SessionLocal,  # Write directly to PostgreSQL
                phase_complete_callback=self._sync_phase_to_postgres,
                job_id=job_id,  # Job ID for extraction partitioning
                content_filter=job.get("content_filter") or self.content_filter,
                validate_correct=job.get("validate_correct"),
            )

            if result.get("status") == "success":
                db_paths = []
                total_metadata = result.get("total_metadata_records", 0)
                total_content = result.get("total_content_records", 0)
                total_dcb = result.get("total_dcb_records", 0)
                for cat, db_path in result.get("databases_created", {}).items():
                    db_paths.append(db_path)
                    if build_number:
                        # Compute release version for database naming
                        release_version = "UNKNOWN"
                        try:
                            from core_lib.patch_notes import resolve_release_from_build
                            release_version, _, _ = resolve_release_from_build(build_number, environment)
                        except Exception:
                            pass
                        timestamp_str = time.strftime('%Y-%m-%dT%H:%M', time.localtime())

                        # Per-table record counts for each database category
                        if cat == "raw_entries":
                            record_counts = {"raw": total_metadata}
                        elif cat == "parsed_content":
                            record_counts = {"parsed_content": total_content}
                        elif cat == "oam_records":
                            record_counts = {"oam_records": total_dcb}
                        else:
                            record_counts = {"raw": total_metadata}

                        self._register_extracted_database(
                            build_number=build_number,
                            database_path=f"postgresql://oam_user:password@db:5432/sc_oam_qa",
                            database_name=f"{release_version}-{environment}-{build_number}_{timestamp_str}.db",
                            record_counts=record_counts,
                            environment=environment,
                            phase_status=result.get("phase_status", []),
                            job_id=job_id,
                        )

                registered_dbs = []
                for cat, db_path in result.get("databases_created", {}).items():
                    registered_dbs.append(f"{environment}-{build_number} ({Path(db_path).stem})")
                
                self.logger.info(
                    "Control Pane extraction complete for %s — %d databases registered: %s",
                    environment,
                    len(db_paths),
                    ", ".join(registered_dbs) if registered_dbs else "none",
                    extra={
                        "agent_id": self.agent_id,
                        "job_id": job_id,
                        "p4k_files": result.get("p4k_files_scanned", 0),
                        "databases": len(db_paths),
                    },
                )
                # Log extraction completion
                log_operation(
                    self.agent_id,
                    "extraction",
                    "completed",
                    {
                        "environment": environment,
                        "build_number": build_number,
                        "job_id": job_id,
                        "p4k_files_scanned": result.get("p4k_files_scanned", 0),
                        "total_records": total_metadata,
                        "databases_created": len(db_paths),
                    },
                )

                try:
                    start_time = self._job_start_times.pop(job_id, time.time())
                    duration = time.time() - start_time
                    self._post_json(f"/agents/jobs/{job_id}/status", {
                        "status": "completed",
                        "completed_at": time.time(),
                        "progress": 100.0,
                        "files_processed": result.get("p4k_files_scanned", 0),
                        "total_files": total_p4k,
                        "current_phase": "completed",
                        "databases_created": db_paths,
                        "record_counts": {"raw": total_metadata},
                        "completed_phases": result.get("completed_phases", []),
                        "diagnostic_report": {
                            "duration_seconds": duration,
                            "summary": {
                                "likely_cause": "Extraction completed successfully",
                                "backend_reachable": True,
                                "database_registered": True,
                                "database_enabled": True,
                                "database_loaded": True,
                                "phase_progress": {
                                    "completed_phases": result.get("completed_phases", []),
                                    "current_phase": "completed",
                                    "progress_percent": 100.0,
                                },
                            },
                        },
                    })
                except Exception as exc:
                    self.logger.warning(
                        "Failed to mark job %s as completed: %s", job_id, exc,
                        extra={"agent_id": self.agent_id, "job_id": job_id},
                    )
            else:
                self.logger.warning(
                    "Control Pane extraction failed for %s: %s",
                    environment, result.get("message", "unknown error"),
                )
                # Log extraction failure
                log_error(
                    self.agent_id,
                    "extraction",
                    result.get("message", "unknown error"),
                    {
                        "environment": environment,
                        "build_number": build_number,
                        "job_id": job_id,
                    },
                )
                try:
                    start_time = self._job_start_times.pop(job_id, time.time())
                    duration = time.time() - start_time
                    self._post_json(f"/agents/jobs/{job_id}/status", {
                        "status": "failed",
                        "completed_at": time.time(),
                        "error_message": result.get("message", "unknown error"),
                        "diagnostic_report": {
                            "duration_seconds": duration,
                            "summary": {
                                "likely_cause": result.get("message", "unknown error"),
                                "backend_reachable": True,
                                "database_registered": False,
                                "database_enabled": False,
                                "database_loaded": False,
                                "phase_progress": {
                                    "completed_phases": result.get("completed_phases", []),
                                    "current_phase": result.get("current_phase"),
                                    "progress_percent": 0.0,
                                },
                            },
                        },
                    })
                except Exception:
                    pass

        except Exception as exc:  # pragma: no cover - defensive
            self.logger.error(
                "Control Pane extraction error for %s: %s",
                environment, exc,
                extra={"agent_id": self.agent_id, "environment": environment, "error": str(exc)},
            )
            # Log extraction exception
            log_error(
                self.agent_id,
                "extraction",
                str(exc),
                {
                    "environment": environment,
                    "build_number": build_number,
                    "job_id": job_id,
                },
            )
            try:
                start_time = self._job_start_times.pop(job_id, time.time())
                duration = time.time() - start_time
                self._post_json(f"/agents/jobs/{job_id}/status", {
                    "status": "failed",
                    "completed_at": time.time(),
                    "error_message": str(exc),
                    "diagnostic_report": {
                        "duration_seconds": duration,
                        "summary": {
                            "likely_cause": str(exc),
                            "backend_reachable": True,
                            "database_registered": False,
                            "database_enabled": False,
                            "database_loaded": False,
                            "phase_progress": {
                                "completed_phases": [],
                                "current_phase": None,
                                "progress_percent": 0.0,
                            },
                        },
                    },
                })
            except Exception:
                pass
        finally:
            # Release extraction lock if we hold it
            if lock_acquired:
                try:
                    self._delete_json(f"/agents/builds/{build_number}/extraction-lock", {
                        "agent_id": self.agent_id,
                    })
                    self.logger.info(
                        "Extraction lock released",
                        extra={
                            "agent_id": self.agent_id,
                            "job_id": job_id,
                            "build_number": build_number,
                        },
                    )
                except Exception as exc:
                    self.logger.warning(
                        "Failed to release extraction lock: %s", exc,
                        extra={"agent_id": self.agent_id, "job_id": job_id, "build_number": build_number},
                    )

    def _save_extraction_results(self, results: Dict[str, Any]) -> None:
        """Persist extraction results for Core backend to query.

        Results are stored alongside the agent core-config so the Core
        backend can retrieve them via the agent config endpoint.
        """
        config_path = Path.home() / ".config" / "sc-oam-app" / "agents" / f"{self.agent_id}-extraction-results.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            config_path.write_text(json.dumps(results, indent=2))
        except Exception as exc:  # pragma: no cover - defensive
            self.logger.warning(
                "Failed to save extraction results: %s", exc,
                extra={"agent_id": self.agent_id, "error": str(exc)},
            )

    def _register_extracted_database(
        self,
        build_number: int,
        database_path: str,
        database_name: str,
        record_counts: Dict[str, int],
        environment: str,
        phase_status: Optional[List[Dict[str, Any]]] = None,
        job_id: Optional[str] = None,
    ) -> None:
        """Register an extracted database with Core backend.

        Called after a successful extraction cycle. Tags the database with
        the build's release version for grouping and lookup.
        """
        try:
            # Compute database tag: {release_version}-{environment}-{build_number}
            release_version = "UNKNOWN"
            try:
                from core_lib.patch_notes import resolve_release_from_build
                release_version, _, _ = resolve_release_from_build(build_number, environment)
            except Exception:
                pass
            database_tag = f"{release_version}-{environment}-{build_number}"

            payload = {
                "agent_id": self.agent_id,
                "database_path": database_path,
                "database_name": database_name,
                "record_counts": record_counts,
                "file_size_bytes": None,  # Could compute from file size if needed
                "phase_status": phase_status or [],
                "job_id": job_id,
            }
            self._post_json(f"/api/agents/builds/{build_number}/databases", payload)
            self.logger.info(
                "Extracted database registered with Core",
                extra={
                    "agent_id": self.agent_id,
                    "build_number": build_number,
                    "database_name": database_name,
                    "database_tag": database_tag,
                },
            )
        except Exception as exc:
            self.logger.warning(
                "Failed to register extracted database with Core: %s",
                exc,
                extra={"agent_id": self.agent_id, "build_number": build_number, "error": str(exc)},
            )

    # ── Core Configuration ─────────────────────────────────────────────

    def _load_core_config(self) -> None:
        """Load configuration previously set by Core backend via /api/agents/{id}/config."""
        config_path = Path.home() / ".config" / "sc-oam-app" / "agents" / f"{self.agent_id}-core-config.json"
        try:
            if config_path.exists():
                data = json.loads(config_path.read_text())
                self.extraction_cooldown = data.get("extraction_cooldown", EXTRACTION_COOLDOWN_SECONDS)
                self.pause_at_transition = data.get("pause_at_transition", False)
                self.logger.info(
                    "Core configuration loaded",
                    extra={"agent_id": self.agent_id, "cooldown": self.extraction_cooldown, "pause_at_transition": self.pause_at_transition},
                )
        except Exception as exc:  # pragma: no cover - defensive
            self.logger.warning(
                "Failed to load Core config: %s", exc,
                extra={"agent_id": self.agent_id, "error": str(exc)},
            )

    def save_core_config(self, config: Dict[str, Any]) -> None:
        """Persist Core-provided configuration to disk."""
        config_path = Path.home() / ".config" / "sc-oam-app" / "agents" / f"{self.agent_id}-core-config.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(config, indent=2))
        self.extraction_cooldown = config.get("extraction_cooldown", self.extraction_cooldown)
        self.pause_at_transition = config.get("pause_at_transition", self.pause_at_transition)
        self.logger.info(
            "Core configuration saved",
            extra={"agent_id": self.agent_id, "config": config},
        )

    def on_registered(self, agent_info) -> None:
        """Called after successful registration with Core backend.

        After (re)registration, re-confirm all known builds with Core.
        This handles scenario 1 (loss of connection to backend):
        when the agent reconnects, Core may have lost track of the builds,
        so we re-register them all.
        """
        super().on_registered(agent_info)
        self.logger.info(
            "Game Agent registered with Core — Core can now configure this agent",
            extra={"agent_id": self.agent_id},
        )
        # Fetch configuration from Core (pause_at_transition, etc.)
        self._fetch_core_config()
        # Clear local build registry so all builds are re-registered with Core
        self.registered_builds.clear()
        self.logger.info(
            "Cleared local build registry — will re-register all builds with Core",
            extra={"agent_id": self.agent_id},
        )

    def on_heartbeat(self, success: bool) -> None:
        """Called after each heartbeat attempt.

        Tracks connection state to detect reconnection after loss of
        connection to backend (scenario 1).
        """
        if not success:
            self._core_was_reachable = False
            self.logger.warning(
                "Heartbeat failed — Core may be unreachable",
                extra={"agent_id": self.agent_id},
            )
        else:
            if not self._core_was_reachable:
                # Just reconnected — force immediate build reconfirmation
                self._core_was_reachable = True
                self._last_build_reconfirm = 0.0  # Force reconfirm on next cycle
                self.logger.info(
                    "Core backend reachable again — will re-confirm all builds",
                    extra={"agent_id": self.agent_id},
                )
            else:
                self._core_was_reachable = True

    def _fetch_core_config(self) -> None:
        """Fetch agent configuration from Core backend via GET /api/agents/{id}/config."""
        try:
            cfg = self._get_json(f"/api/agents/{self.agent_id}/config")
            self.pause_at_transition = cfg.get("pause_at_transition", False)
            self.extraction_cooldown = cfg.get("extraction_cooldown", self.extraction_cooldown)
            if cfg.get("game_root_path"):
                self.game_root = cfg["game_root_path"]
            # Store PostgreSQL credentials for syncing extracted data to Core
            self.db_username = cfg.get("db_username")
            self.db_password = cfg.get("db_password")
            self.db_schema = cfg.get("db_schema")
            self.logger.info(
                "Core config fetched",
                extra={
                    "agent_id": self.agent_id,
                    "pause_at_transition": self.pause_at_transition,
                    "cooldown": self.extraction_cooldown,
                    "db_schema": self.db_schema,
                },
            )
        except Exception as exc:
            self.logger.debug(
                "Could not fetch Core config (may not be set yet): %s", exc,
                extra={"agent_id": self.agent_id},
            )

    def _check_pause_requested(self) -> bool:
        """Check Core backend for pause_requested flag.

        Returns True if the UI has requested a pause at the next transition.
        This is called by run_extraction_pipeline after each section commit
        when pause_at_transition is enabled.
        """
        try:
            cfg = self._get_json(f"/api/agents/{self.agent_id}/config")
            return bool(cfg.get("pause_requested", False))
        except Exception:
            return False

    # ── PostgreSQL Sync ──────────────────────────────────────────────

    def _get_pg_conn(self):
        """Lazy-initialize a PostgreSQL connection using agent's DB credentials."""
        if self._pg_conn is not None:
            try:
                pg_conn.cursor().execute("SELECT 1")
                return self._pg_conn
            except Exception:
                self._pg_conn = None
        if not self.db_username or not self.db_password:
            self.logger.debug(
                "No DB credentials available — skipping PostgreSQL sync",
                extra={"agent_id": self.agent_id},
            )
            return None
        try:
            database_url = os.getenv("DATABASE_URL", "postgresql://oam_user:password@db:5432/sc_oam_qa")
            # DATABASE_URL may be set to a SQLite URL for the agent's own
            # local database (e.g., sqlite:////host_db/database.db).
            # Detect and fall back to a PostgreSQL URL for Core sync.
            if database_url.startswith("sqlite"):
                database_url = os.getenv(
                    "OAM_PG_DATABASE_URL",
                    "postgresql://oam_user:password@db:5432/sc_oam_qa",
                )
            elif database_url.startswith("postgresql+psycopg2://"):
                database_url = database_url.replace("postgresql+psycopg2://", "postgresql://")
            conn = psycopg2.connect(database_url)
            conn.autocommit = False
            self._pg_conn = conn
            self.logger.info(
                "PostgreSQL sync connection established",
                extra={"agent_id": self.agent_id, "db_schema": self.db_schema},
            )
            return conn
        except Exception as exc:
            self.logger.warning(
                "Failed to connect to PostgreSQL for sync: %s", exc,
                extra={"agent_id": self.agent_id},
            )
            return None

    def _sync_sqlite_to_postgres(self, count: int, total_entries: int) -> None:
        """PostgreSQL sync callback for run_extraction_pipeline.

        Called every `commit_every` records during p4k file processing.
        Reads newly-inserted rows from SQLite raw_entries table and replicates
        them into Core PostgreSQL so other agents can query the data.

        Args:
            count: Number of records processed so far in current p4k file
            total_entries: Total entries in current p4k file
        """
        print(f"🔍 _sync_sqlite_to_postgres CALLED: count={count}, total={total_entries}", flush=True)
        pg_conn = self._get_pg_conn()
        if pg_conn is None:
            print(f"🔍 _sync_sqlite_to_postgres: NO PG CONN", flush=True)
            return

        # Open SQLite connection to read newly-inserted rows
        # Uses the same output_db_path as run_extraction_pipeline
        sqlite_db_path = getattr(self, '_current_output_db_path', None)
        if sqlite_db_path is None:
            print(f"🔍 _sync_sqlite_to_postgres: NO OUTPUT DB PATH", flush=True)
            return
        sqlite_conn = sqlite3.connect(str(sqlite_db_path))
        sqlite_cur = sqlite_conn.cursor()
        pg_cur = pg_conn.cursor()

        try:
            # ── Sync raw_entries (new rows since last sync) ──
            sqlite_cur.execute(
                "SELECT rowid, file_path, compressed_size, file_size, source_file "
                "FROM raw_entries WHERE rowid > ? ORDER BY rowid LIMIT 5000",
                (self._last_synced_raw_id,),
            )
            raw_rows = sqlite_cur.fetchall()
            print(f"🔍 _sync_sqlite_to_postgres: found {len(raw_rows)} new raw_entries (last_synced={self._last_synced_raw_id})", flush=True)
            if raw_rows:
                for row in raw_rows:
                    rowid, file_path, compressed_size, file_size, source_file = row
                    pg_cur.execute(
                        pg_sql.SQL("INSERT INTO {}.raw_entries (file_path, compressed_size, file_size, source_file) VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING").format(
                            pg_sql.Identifier(self.db_schema) if self.db_schema else pg_sql.Identifier("public")
                        ),
                        (file_path, compressed_size, file_size, source_file),
                    )
                    self._last_synced_raw_id = rowid

            pg_conn.commit()
            if raw_rows:
                self.logger.debug(
                    "Synced %d raw_entries to PostgreSQL (processed %d/%d entries in current file)",
                    len(raw_rows), count, total_entries,
                    extra={"agent_id": self.agent_id},
                )

        except Exception as exc:
            try:
                pg_conn.rollback()
            except Exception:
                pass
            self.logger.warning(
                "PostgreSQL sync failed: %s", exc,
                extra={"agent_id": self.agent_id},
            )
        finally:
            sqlite_conn.close()
            # Keep pg_conn open for reuse across callback calls

    def _sync_dcb_to_postgres(self, dcb_records: Dict[str, Any]) -> None:
        """Sync DCB records from Phase 0 to Core PostgreSQL oam_records.

        Called once after Phase 0 DCB parsing. Receives a dict of
        GUID → record dict (already converted from RecordV8 objects).
        Replicates GUID-keyed DataCore records into the agent's PostgreSQL
        schema so other agents can join DCB records to P4K file entries
        via the GUID→path mapping.

        Args:
            dcb_records: Dict of GUID → record dict from DataCoreBinary.records_by_guid
                         (values already converted to dicts with __id, __type, __path keys)
        """
        print(f"🔍 _sync_dcb_to_postgres called: {len(dcb_records)} records", flush=True)
        pg_conn = self._get_pg_conn()
        if pg_conn is None:
            return

        pg_cur = pg_conn.cursor()

        try:
            count = 0
            for record_guid, rec in dcb_records.items():
                if not isinstance(rec, dict):
                    continue
                record_type = rec.get('__type', '')
                p4k_path = rec.get('__path', '')
                pg_cur.execute(
                    pg_sql.SQL("INSERT INTO {}.oam_records (record_guid, record_type, p4k_path, is_valid) VALUES (%s, %s, %s, %s) ON CONFLICT (record_guid) DO NOTHING").format(
                        pg_sql.Identifier(self.db_schema) if self.db_schema else pg_sql.Identifier("public")
                    ),
                    (record_guid, record_type, p4k_path, True),
                )
                count += 1

            pg_conn.commit()
            self.logger.info(
                "Synced %d DCB records to PostgreSQL oam_records",
                count,
                extra={"agent_id": self.agent_id, "db_schema": self.db_schema},
            )

        except Exception as exc:
            try:
                pg_conn.rollback()
            except Exception:
                pass
            self.logger.warning(
                "DCB PostgreSQL sync failed: %s", exc,
                extra={"agent_id": self.agent_id},
            )

    def _sync_phase_to_postgres(self, phase: str, status: str, progress: float,
                                records_count: int, details: Dict[str, Any],
                                completed_phases: Optional[List[str]] = None) -> None:
        """Report phase completion to Core backend via HTTP API.

        Reports phase completion to Core so the UI can show real-time
        extraction progress regardless of the pause flag. Stored in
        extraction_jobs.current_phase and extraction_jobs.progress fields.

        Args:
            phase: Phase name (e.g., "phase_0_dcb", "phase_1_metadata", "phase_2_content")
            status: Phase status ("completed", "error", etc.)
            progress: Overall extraction progress percentage (0-100)
            records_count: Number of records processed in this phase
            details: Additional phase details dict
            completed_phases: List of completed phase names to persist
        """
        if not self._current_extraction_job_id:
            self.logger.warning(
                "Cannot sync phase %s: no current_extraction_job_id set",
                phase,
                extra={"agent_id": self.agent_id},
            )
            return

        try:
            payload = {
                "status": status,
                "progress": round(progress, 1),
                "current_phase": phase,
                "record_counts": {
                    "phase": phase,
                    "status": status,
                    "records_count": records_count,
                    "details": details,
                },
            }
            if completed_phases is not None:
                payload["completed_phases"] = completed_phases

            self._post_json(f"/agents/jobs/{self._current_extraction_job_id}/status", payload)
            self.logger.info(
                "Reported phase %s (%s) to Core via HTTP API",
                phase, status,
                extra={"agent_id": self.agent_id},
            )
        except Exception as exc:
            self.logger.warning(
                "Failed to report phase %s to Core: %s", phase, exc,
                extra={"agent_id": self.agent_id},
            )

    def on_heartbeat(self, success: bool) -> None:
        """Called after each heartbeat attempt."""
        if not success:
            self.logger.warning(
                "Heartbeat failed — Core may be unreachable",
                extra={"agent_id": self.agent_id},
            )


# ─── Entry Point ────────────────────────────────────────────────────────

if __name__ == "__main__":
    run_agent(GameAgent)
