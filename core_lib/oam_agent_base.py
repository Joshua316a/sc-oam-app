"""OAM Agent Base Class — common foundation for all OAM agents.

Provides a reusable base class that every OAM agent (core, gameagnt, web,
and any future agent type) can extend. Handles the shared concerns so each
agent only implements its domain-specific functionality:

  - Environment variable configuration (OAM_AGENT, OAM_ROLE, DEPLOY_ENV, ports)
  - Structured logging with agent context
  - Health check endpoint (/health)
  - Agent registration with the Core backend (autodiscovery)
  - Periodic heartbeat to keep registration alive
  - Graceful shutdown on SIGTERM/SIGINT
  - Agent configuration persistence (load/save)

Usage::

    from core_lib.oam_agent_base import OAMBaseAgent

    class MyAgent(OAMBaseAgent):
        def run(self):
            while self.is_running():
                # domain-specific work here
                self.do_work()
                self.sleep(5)

    if __name__ == "__main__":
        agent = MyAgent(
            agent_id="my-agent-01",
            agent_type="myagent",
            agent_role="worker",
        )
        agent.start()
"""

from __future__ import annotations

import json
import os
import signal
import socket
import threading
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from core_lib import get_env_str, get_env_int, get_env_bool, setup_logging, get_logger

# ─── Constants ──────────────────────────────────────────────────────────

DEFAULT_HEARTBEAT_INTERVAL = 30  # seconds
DEFAULT_HEARTBEAT_TIMEOUT = 10   # seconds
DEFAULT_REGISTRATION_RETRY = 5   # seconds
REGISTRATION_RETRY_BACKOFF = 2.0  # exponential backoff multiplier
MAX_REGISTRATION_RETRY = 120  # seconds max between retries
CONFIG_DIR = Path.home() / ".config" / "sc-oam-app" / "agents"
STORED_AGENT_ID_PATH = Path.home() / ".config" / "sc-oam-app" / "agent_id"

# ─── Network Broadcast Autodiscovery ────────────────────────────────────

# UDP broadcast port for agent autodiscovery.
# Agents broadcast their presence on this port; Core backend listens.
# No hardcoded Core IP/URL is required on the agent side.
DISCOVERY_BROADCAST_PORT = 37020
DISCOVERY_BROADCAST_INTERVAL = 5  # seconds between broadcasts
DISCOVERY_BROADCAST_TIMEOUT = 10  # seconds to wait for Core ACK before HTTP fallback


# ─── Data Models ────────────────────────────────────────────────────────

@dataclass
class AgentInfo:
    """Serialized agent information for registration/discovery."""
    agent_id: Optional[str] = None  # None = Core assigns on first registration
    agent_type: str          # core | gameagnt | web | <custom>
    agent_role: str          # primary | extraction | frontend | <custom>
    deploy_env: str          # dev | qa | prod
    host: str                # hostname or IP where agent runs
    port: int                # port the agent listens on
    version: str = "0.1.0"
    status: str = "starting" # starting | running | stopping | stopped | unhealthy
    capabilities: list = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    registered_at: Optional[float] = None
    last_heartbeat: Optional[float] = None
    machine_id: Optional[str] = None  # Hardware-level machine fingerprint (UUID5 GUID source)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentInfo":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


# ─── Base Agent Class ───────────────────────────────────────────────────

class OAMBaseAgent(ABC):
    """Abstract base class for all OAM agents.

    Subclasses must implement :meth:`run`. The base class handles
    registration, heartbeats, health checks, and lifecycle management.
    """

    # ── Construction ───────────────────────────────────────────────────

    def __init__(
        self,
        agent_id: Optional[str] = None,
        agent_type: Optional[str] = None,
        agent_role: Optional[str] = None,
        deploy_env: Optional[str] = None,
        host: Optional[str] = None,
        port: Optional[int] = None,
        version: str = "0.1.0",
        capabilities: Optional[list] = None,
        heartbeat_interval: int = DEFAULT_HEARTBEAT_INTERVAL,
        core_backend_url: Optional[str] = None,
        config_path: Optional[Path] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        # ── Identity ─────────────────────────────────────────────────────
        # Priority: explicit agent_id > OAM_AGENT_ID env var > stored agent_id
        # (from previous Core assignment) > deterministic UUID5 GUID derived
        # from the host's machine-id + port. When none of these are available,
        # agent_id is set to None and Core will assign one on first registration.
        import uuid
        from pathlib import Path

        # Configure logging (INFO by default, overridable via OAM_LOG_LEVEL)
        setup_logging(level=get_env_str("OAM_LOG_LEVEL", "INFO"))

        # Derive the hardware-level machine fingerprint first
        self.machine_id: Optional[str] = self._get_machine_id()

        # Application-specific UUID namespace for agent IDs
        # Derived from the project name to avoid collision with other
        # applications using UUID5 with the same machine-id.
        OAM_AGENT_UUID_NAMESPACE = uuid.UUID(
            "7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c"
        )

        if agent_id:
            # 1) Explicit constructor argument (highest priority)
            self.agent_id = agent_id
        else:
            env_agent_id = get_env_str("OAM_AGENT_ID")
            if env_agent_id:
                # 2) Environment variable override
                self.agent_id = env_agent_id
            else:
                # 3) Stored agent_id from previous Core assignment
                stored_id = self._load_stored_agent_id()
                if stored_id:
                    self.agent_id = stored_id
                else:
                    # 4) Deterministic UUID5 from machine-id (fallback if Core
                    #    cannot assign an identifier, e.g., offline mode)
                    agent_port = port if port else get_env_int("OAM_AGENT_PORT", 8000)
                    machine_id_for_guid = f"{self.machine_id}:{agent_port}"

                    # Check for container-specific UUID (systemd Container Interface spec)
                    container_uuid = os.getenv("CONTAINER_UUID") or self._read_file(
                        Path("/run/host/container-uuid")
                    )
                    if container_uuid:
                        machine_id_for_guid = f"{container_uuid}:{agent_port}"
                    self.agent_id = f"{agent_type or 'agent'}-{uuid.uuid5(OAM_AGENT_UUID_NAMESPACE, machine_id_for_guid)}"
        self.agent_type = agent_type or get_env_str("OAM_AGENT", "agent")
        self.agent_role = agent_role or get_env_str("OAM_ROLE", "worker")
        self.deploy_env = deploy_env or get_env_str("DEPLOY_ENV", "dev")
        self.host = host or get_env_str("OAM_AGENT_HOST") or self._detect_host()
        self.port = port or get_env_int("OAM_AGENT_PORT", 8000)
        self.version = version
        self.capabilities = capabilities or []
        self.metadata = metadata or {}
        self.heartbeat_interval = heartbeat_interval
        self.core_backend_url = core_backend_url or get_env_str(
            "OAM_CORE_BACKEND_URL", f"http://backend:{get_env_int('SERVICE_BASE_PORT', 8000)}/api"
        )

        # ── Paths ──────────────────────────────────────────────────────
        self.config_path = config_path or (CONFIG_DIR / f"{self.agent_id or 'unregistered'}.json")
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

        # ── Logging ────────────────────────────────────────────────────
        self.logger = get_logger(f"oam.agent.{self.agent_type}.{self.agent_id}")

        # ── Lifecycle state ────────────────────────────────────────────
        self._running = threading.Event()
        self._stop_requested = threading.Event()
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._broadcast_thread: Optional[threading.Thread] = None
        self._broadcast_listener_thread: Optional[threading.Thread] = None
        self._broadcast_socket: Optional[socket.socket] = None
        self._discovered_core_url: Optional[str] = None
        self._discovered_core_url_lock = threading.RLock()
        self._consecutive_heartbeat_failures: int = 0
        self._health_status: Dict[str, Any] = {"status": "starting", "details": {}}
        self._custom_health_check: Optional[Callable[[], Dict[str, Any]]] = None

        # ── Signal handlers (graceful shutdown) ────────────────────────
        signal.signal(signal.SIGTERM, self._handle_signal)
        signal.signal(signal.SIGINT, self._handle_signal)

        self.logger.info(
            "OAM agent initialized",
            extra={
                "agent_id": self.agent_id,
                "agent_type": self.agent_type,
                "agent_role": self.agent_role,
                "deploy_env": self.deploy_env,
                "host": self.host,
                "port": self.port,
            },
        )

    # ── Lifecycle ──────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the agent: load config, register with core, run, heartbeat."""
        self._load_config()
        self._running.set()
        self._stop_requested.clear()

        # Setup UDP broadcast socket for autodiscovery
        self._setup_broadcast_socket()

        # Register with core backend (autodiscovery via broadcast or HTTP fallback)
        self._register_with_core(retry=True)

        # Start heartbeat loop in background
        self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self._heartbeat_thread.start()

        # Start broadcast loop in background (re-broadcast periodically)
        self._broadcast_thread = threading.Thread(target=self._broadcast_loop, daemon=True)
        self._broadcast_thread.start()

        # Start broadcast listener loop (receives Core's broadcast responses)
        self._broadcast_listener_thread = threading.Thread(target=self._broadcast_listener_loop, daemon=True)
        self._broadcast_listener_thread.start()

        # Update health status
        self._set_health("running", {})

        self.logger.info("Agent started", extra={"agent_id": self.agent_id})

        # Run subclass domain logic (blocks until stop)
        try:
            self.run()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def stop(self) -> None:
        """Stop the agent: deregister from core, signal shutdown."""
        if self._stop_requested.is_set():
            return
        self._stop_requested.set()
        self._running.clear()

        self._set_health("stopping", {})
        self._deregister_from_core()

        if self._heartbeat_thread and self._heartbeat_thread.is_alive():
            self._heartbeat_thread.join(timeout=5)

        self._save_config()
        self.logger.info("Agent stopped", extra={"agent_id": self.agent_id})

    def is_running(self) -> bool:
        """Return True while the agent is running."""
        return self._running.is_set() and not self._stop_requested.is_set()

    def sleep(self, seconds: float) -> None:
        """Interruptible sleep that respects stop requests."""
        self._stop_requested.wait(timeout=seconds)

    # ── Abstract / Extension points ────────────────────────────────────

    @abstractmethod
    def run(self) -> None:
        """Subclass implements the agent's main loop here.

        Should call :meth:`is_running` or :meth:`sleep` to respect
        shutdown signals. Example::

            def run(self):
                while self.is_running():
                    self.do_work()
                    self.sleep(5)
        """

    def on_registered(self, agent_info: AgentInfo) -> None:
        """Called after successful registration with core backend."""
        self.logger.info("Agent registered with core", extra={"agent_id": self.agent_id})

    def on_heartbeat(self, success: bool) -> None:
        """Called after each heartbeat attempt."""
        pass

    def custom_health_check(self, func: Callable[[], Dict[str, Any]]) -> None:
        """Register a custom health check function returning a status dict."""
        self._custom_health_check = func

    # ── Registration / Discovery (Autodiscovery) ──────────────────────

    def _detect_host(self) -> str:
        """Best-effort detection of the agent's own hostname/IP."""
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "localhost"

    def _read_file(self, path: Path) -> Optional[str]:
        """Safely read a file and return its stripped contents."""
        try:
            if path.exists():
                return path.read_text().strip()
        except (OSError, IOError):
            pass
        return None

    def _get_machine_id(self) -> str:
        """Derive a stable machine fingerprint from the host.

        Reads /etc/machine-id (Linux) or /var/db/dbus/machine-id (FreeBSD)
        — a hardware-level identifier generated during OS installation.
        If none exists, generates one and persists it to
        ~/.config/sc-oam-app/machine-id so it survives container restarts
        (when mounted) and agent restarts (on bare metal).

        Also checks $container_uuid env var and /run/host/container-uuid
        file as per systemd Container Interface spec for containerized
        environments.

        Returns the raw machine-id string (not hashed), which is used as
        the namespace input for UUID5 agent_id generation.
        """
        import socket
        from pathlib import Path
        import uuid

        # 1) Try OS-native machine-id files first
        for path in (
            "/etc/machine-id",
            "/var/db/dbus/machine-id",
        ):
            try:
                with open(path, "r") as f:
                    machine_id = f.read().strip()
                if machine_id:
                    return machine_id
            except (OSError, IOError):
                continue

        # 2) Check container UUID from systemd Container Interface spec
        container_uuid = os.getenv("CONTAINER_UUID") or self._read_file(
            Path("/run/host/container-uuid")
        )
        if container_uuid:
            return container_uuid.strip()

        # 3) Try our app's persisted machine-id (created on first run)
        app_machine_id_path = Path.home() / ".config" / "sc-oam-app" / "machine-id"
        try:
            if app_machine_id_path.exists():
                machine_id = app_machine_id_path.read_text().strip()
                if machine_id:
                    return machine_id
        except (OSError, IOError):
            pass

        # 4) Generate a new stable ID and persist it for future runs
        try:
            app_machine_id_path.parent.mkdir(parents=True, exist_ok=True)
            generated_id = str(uuid.uuid4())
            app_machine_id_path.write_text(generated_id + chr(10))
            return generated_id
        except (OSError, IOError):
            pass

        # 5) Last resort: hostname (unstable in containers, better than nothing)
        try:
            return socket.gethostname()
        except Exception:
            return "unknown-host"

    def _load_stored_agent_id(self) -> Optional[str]:
        """Load previously assigned agent_id from persistent storage.

        Returns the stored agent_id if present, otherwise None.
        """
        try:
            if STORED_AGENT_ID_PATH.exists():
                stored = STORED_AGENT_ID_PATH.read_text().strip()
                if stored:
                    return stored
        except (OSError, IOError):
            pass
        return None

    def _save_agent_id(self, agent_id: str) -> None:
        """Persist assigned agent_id to disk for use across restarts.

        Once Core assigns an identifier, the agent stores it locally so
        subsequent restarts reuse the same ID without contacting Core for
        a new assignment.
        """
        try:
            STORED_AGENT_ID_PATH.parent.mkdir(parents=True, exist_ok=True)
            STORED_AGENT_ID_PATH.write_text(agent_id + "\n")
        except (OSError, IOError) as exc:
            self.logger.warning("Failed to save agent_id: %s", exc)

    # ── Network Broadcast Autodiscovery ──────────────────────────────

    def _setup_broadcast_socket(self) -> None:
        """Create a UDP socket for broadcasting agent presence on the network.

        This enables true autodiscovery: the agent broadcasts its details
        on the local network, and the Core backend picks it up without
        the agent needing to know Core's IP address.
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.settimeout(2.0)
            self._broadcast_socket = sock
            self.logger.debug("Broadcast socket created for autodiscovery")
        except OSError as exc:
            self.logger.warning(
                "Failed to create broadcast socket: %s", exc,
                extra={"agent_id": self.agent_id},
            )
            self._broadcast_socket = None

    def _broadcast_discovery(self) -> bool:
        """Send a single UDP broadcast announcing this agent's presence.

        The broadcast payload includes a human-readable greeting
        ("Hello, I am a {agent_type} Agent") plus the agent's structured
        identity and connection details. Core backend listens on the same
        port and registers the agent upon receiving it.

        Returns True if the broadcast was sent successfully.
        """
        if not self._broadcast_socket:
            return False

        info = self._agent_info()
        payload = json.dumps({
            "greeting": f"Hello, I am a {info.agent_type} Agent",
            "agent": info.to_dict(),
        }).encode()

        try:
            self._broadcast_socket.sendto(
                payload, ("<broadcast>", DISCOVERY_BROADCAST_PORT)
            )
            self.logger.debug(
                "Broadcast discovery sent",
                extra={"agent_id": self.agent_id, "port": DISCOVERY_BROADCAST_PORT},
            )
            return True
        except OSError as exc:
            self.logger.warning(
                "Broadcast discovery failed: %s", exc,
                extra={"agent_id": self.agent_id},
            )
            return False

    def _broadcast_loop(self) -> None:
        """Background thread: periodically re-broadcast agent presence.

        Continues broadcasting until the agent is stopped, ensuring that
        Core backend can discover the agent even if it starts after the
        agent, or if network conditions are intermittent.
        """
        while self.is_running():
            self.sleep(DISCOVERY_BROADCAST_INTERVAL)
            if not self.is_running():
                break
            self._broadcast_discovery()

    def _broadcast_listener_loop(self) -> None:
        """Background thread: listen for Core broadcast responses.

        Listens for UDP broadcast responses from Core backend on the
        discovery port. When Core responds to an agent's broadcast,
        this listener captures Core's URL so the agent can register
        via HTTP even if OAM_CORE_BACKEND_URL is not configured.

        This enables automatic re-registration when Core is restarted
        or its network address changes.
        """
        if not self._broadcast_socket:
            return

        while self.is_running():
            try:
                self._broadcast_socket.settimeout(1.0)
                data, addr = self._broadcast_socket.recvfrom(4096)
                if not self.is_running():
                    break

                try:
                    message = json.loads(data.decode())
                    core_url = message.get("core_url") or message.get("url")
                    if core_url:
                        with self._discovered_core_url_lock:
                            self._discovered_core_url = core_url
                        self.logger.info(
                            "Discovered Core backend via broadcast response",
                            extra={
                                "agent_id": self.agent_id,
                                "core_url": core_url,
                                "from": addr[0],
                            },
                        )
                except (json.JSONDecodeError, KeyError):
                    continue
            except socket.timeout:
                continue
            except OSError:
                break

    # ── Registration (broadcast-first, HTTP fallback) ─────────────────

    def _register_with_core(self, retry: bool = False) -> bool:
        """Register this agent with the Core backend for autodiscovery.

        First attempts network broadcast discovery (UDP). If Core backend
        responds to the broadcast, its URL is learned from the broadcast
        exchange and subsequent heartbeats go to Core directly.

        If no Core is reachable via broadcast, falls back to HTTP POST
        using OAM_CORE_BACKEND_URL (if configured).
        """
        # ── Step 1: Try UDP broadcast discovery ─────────────────────────
        broadcast_deadline = time.time() + DISCOVERY_BROADCAST_TIMEOUT
        while self.is_running() and time.time() < broadcast_deadline:
            self._broadcast_discovery()
            # Check if we learned a Core URL from a broadcast response
            if self._discovered_core_url:
                self.logger.info(
                    "Discovered Core backend via broadcast: %s",
                    self._discovered_core_url,
                    extra={"agent_id": self.agent_id},
                )
                return self._register_via_http(retry=False)

            # Sleep briefly before next broadcast attempt
            remaining = broadcast_deadline - time.time()
            if remaining > 0:
                self.sleep(min(1.0, remaining))

        # ── Step 2: Fall back to HTTP via configured URL ────────────────
        if not self.core_backend_url:
            self.logger.warning(
                "No Core backend URL configured and no broadcast response",
                extra={"agent_id": self.agent_id},
            )
            return False

        self.logger.info(
            "Falling back to HTTP registration at %s",
            self.core_backend_url,
            extra={"agent_id": self.agent_id},
        )
        return self._register_via_http(retry=retry)

    def _register_via_http(self, retry: bool = False) -> bool:
        """Register via HTTP POST to the Core backend.

        If agent_id is None, Core assigns a UUID4 identifier which is
        stored persistently for use across restarts.
        """
        if not self.core_backend_url:
            return False

        attempt = 0
        backoff = DEFAULT_REGISTRATION_RETRY
        while self.is_running():
            attempt += 1
            info = self._agent_info()
            url = f"{self.core_backend_url}/agents/register"
            payload = json.dumps(info.to_dict()).encode()

            try:
                req = Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                with urlopen(req, timeout=DEFAULT_HEARTBEAT_TIMEOUT) as resp:
                    if resp.status in (200, 201):
                        try:
                            body = json.loads(resp.read().decode())
                            assigned_id = body.get("agent_id")
                            if assigned_id and assigned_id != self.agent_id:
                                self.agent_id = assigned_id
                                self._save_agent_id(self.agent_id)
                                # Rebuild config_path with assigned ID
                                self.config_path = CONFIG_DIR / f"{self.agent_id}.json"
                                self.logger.info(
                                    "Core assigned agent_id %s, saved persistently",
                                    self.agent_id,
                                )
                        except (json.JSONDecodeError, KeyError, OSError, IOError):
                            pass
                        self.on_registered(info)
                        self.logger.info("Registered with core backend")
                        return True
                    self.logger.warning(
                        "Registration returned status %s", resp.status,
                        extra={"agent_id": self.agent_id, "status": resp.status},
                    )
            except HTTPError as exc:
                if exc.code == 409:
                    try:
                        error_body = exc.read().decode()
                    except Exception:
                        error_body = ""
                    self.logger.error(
                        "Registration rejected by Core (409 Conflict): %s",
                        error_body,
                        extra={"agent_id": self.agent_id},
                    )
                    # If we had a stored ID and it conflicts, clear it and let Core assign a new one
                    if self.agent_id and not get_env_str("OAM_AGENT_ID"):
                        self.logger.warning("Clearing conflicting stored agent_id, will request new assignment")
                        self.agent_id = None
                        try:
                            if STORED_AGENT_ID_PATH.exists():
                                STORED_AGENT_ID_PATH.unlink()
                        except (OSError, IOError):
                            pass
                        continue  # retry with agent_id=None so Core assigns a new one
                    return False
                self.logger.warning(
                    "Registration attempt %d failed: %s", attempt, exc,
                    extra={"agent_id": self.agent_id, "attempt": attempt},
                )
            except (URLError, OSError) as exc:
                self.logger.warning(
                    "Registration attempt %d failed: %s", attempt, exc,
                    extra={"agent_id": self.agent_id, "attempt": attempt},
                )

            if not retry:
                return False
            # Exponential backoff with jitter, capped at MAX_REGISTRATION_RETRY
            sleep_time = min(backoff * (2 ** (attempt - 1)), MAX_REGISTRATION_RETRY)
            self.sleep(sleep_time)
        return False
    def _agent_info(self) -> AgentInfo:
        """Build the current AgentInfo record."""
        return AgentInfo(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            agent_role=self.agent_role,
            deploy_env=self.deploy_env,
            host=self.host,
            port=self.port,
            version=self.version,
            status=self._health_status.get("status", "running"),
            capabilities=self.capabilities,
            metadata=self.metadata,
            registered_at=time.time(),
            last_heartbeat=time.time(),
            machine_id=self.machine_id,
        )

    def _deregister_from_core(self) -> bool:
        """Deregister this agent from the Core backend."""
        url = f"{self.core_backend_url}/agents/{self.agent_id}"
        try:
            req = Request(url, method="DELETE")
            with urlopen(req, timeout=DEFAULT_HEARTBEAT_TIMEOUT) as resp:
                return resp.status in (200, 204)
        except HTTPError as exc:
            if exc.code == 404:
                # Agent was never registered — no need to deregister
                return True
            self.logger.warning("Deregistration failed: %s", exc, extra={"agent_id": self.agent_id})
            return False
        except (URLError, OSError) as exc:
            self.logger.warning("Deregistration failed: %s", exc, extra={"agent_id": self.agent_id})
            return False

    def _heartbeat_loop(self) -> None:
        """Background thread: periodically send heartbeat to core backend.

        If Core returns 404 (agent not in registry), automatically
        re-registers instead of just warning — this handles Core restarts
        that wipe in-memory agent state.
        """
        while self.is_running():
            self.sleep(self.heartbeat_interval)
            if not self.is_running():
                break

            # Rebuild URL each iteration in case agent_id was reassigned
            if not self.agent_id:
                self.logger.debug("Skipping heartbeat: no agent_id assigned yet")
                continue
            url = f"{self.core_backend_url}/agents/{self.agent_id}/heartbeat"

            try:
                info = self._agent_info()
                payload = json.dumps(info.to_dict()).encode()
                req = Request(url, data=payload, headers={"Content-Type": "application/json"}, method="PUT")
                with urlopen(req, timeout=DEFAULT_HEARTBEAT_TIMEOUT) as resp:
                    success = resp.status in (200, 204)
            except HTTPError as exc:
                if exc.code == 404:
                    # Core doesn't know about this agent — auto-re-register
                    self.logger.warning(
                        "Heartbeat 404: agent not in Core registry, auto-re-registering",
                        extra={"agent_id": self.agent_id},
                    )
                    self._register_with_core(retry=True)
                    self._consecutive_heartbeat_failures = 0
                    self.on_heartbeat(False)
                    continue
                self.logger.debug("Heartbeat failed: %s", exc, extra={"agent_id": self.agent_id})
                success = False
                self._consecutive_heartbeat_failures += 1
            except (URLError, OSError) as exc:
                self.logger.debug("Heartbeat failed: %s", exc, extra={"agent_id": self.agent_id})
                success = False
                self._consecutive_heartbeat_failures += 1

            # On consecutive failures, attempt full re-registration via broadcast
            if not success and self._consecutive_heartbeat_failures >= 2:
                self.logger.warning(
                    "Heartbeat failed %d times, attempting re-registration via broadcast",
                    self._consecutive_heartbeat_failures,
                    extra={"agent_id": self.agent_id},
                )
                self._register_with_core(retry=True)
                self._consecutive_heartbeat_failures = 0
            elif success:
                self._consecutive_heartbeat_failures = 0

            self.on_heartbeat(success)

    # ── Health ─────────────────────────────────────────────────────────

    def _set_health(self, status: str, details: Dict[str, Any]) -> None:
        self._health_status = {"status": status, "details": details, "timestamp": time.time()}

    def get_health(self) -> Dict[str, Any]:
        """Return current health status (for /health endpoint)."""
        if self._custom_health_check:
            try:
                return self._custom_health_check()
            except Exception as exc:  # pragma: no cover - defensive
                self.logger.error("Custom health check failed: %s", exc)
                return {"status": "unhealthy", "error": str(exc), "timestamp": time.time()}
        return dict(self._health_status)

    # ── Config persistence ─────────────────────────────────────────────

    def _load_config(self) -> None:
        """Load agent-specific configuration from disk."""
        try:
            if self.config_path.exists():
                data = json.loads(self.config_path.read_text())
                self.metadata.update(data.get("metadata", {}))
                self.capabilities = data.get("capabilities", self.capabilities)
                self.logger.info("Configuration loaded", extra={"agent_id": self.agent_id})
        except Exception as exc:  # pragma: no cover - defensive
            self.logger.warning("Failed to load config: %s", exc, extra={"agent_id": self.agent_id})

    def _save_config(self) -> None:
        """Persist agent-specific configuration to disk."""
        try:
            data = {
                "agent_id": self.agent_id,
                "agent_type": self.agent_type,
                "agent_role": self.agent_role,
                "capabilities": self.capabilities,
                "metadata": self.metadata,
                "updated_at": time.time(),
            }
            self.config_path.write_text(json.dumps(data, indent=2))
        except Exception as exc:  # pragma: no cover - defensive
            self.logger.warning("Failed to save config: %s", exc, extra={"agent_id": self.agent_id})

    # ── Signal handling ────────────────────────────────────────────────

    def _handle_signal(self, signum, frame) -> None:  # type: ignore[signature]
        self.logger.info("Received signal %s, shutting down...", signum, extra={"agent_id": self.agent_id, "signal": signum})
        self.stop()


# ─── Convenience: run an agent from __main__ ────────────────────────────

def run_agent(agent_cls: type[OAMBaseAgent], **kwargs) -> None:
    """Helper to instantiate and start an agent class.

    Usage::

        if __name__ == "__main__":
            run_agent(MyAgent)
    """
    agent = agent_cls(**kwargs)
    agent.start()
