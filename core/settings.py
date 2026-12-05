import os
import sys
from typing import List, Optional

from core_lib import (
    detect_game_root,
    discover_game_environments,
    _has_mandatory_sc_files,
    get_env_str,
    get_env_int,
    get_env_bool,
    resolve_path,
)
from core_lib.pricing import load_pricing_csv, find_pricing_csv, validate_pledge_format
from core.database import Base, SessionLocal, engine

from api.models.base import BaseTimeStamped


class ImproperlyConfigured(RuntimeError):
    """Raised when required configuration is missing or invalid."""


class settings:
    """Namespace of all runtime configuration. Import once at startup."""

    # -----------------------------------------------------------------
    # Game‑root (mandatory – must be valid)
    # -----------------------------------------------------------------
    GAME_ROOT_PATH: str = None  # set below

    # -----------------------------------------------------------------
    # Development‑mode routing (/dev/ route prefix)
    # -----------------------------------------------------------------
    ENVIRONMENT: str = get_env_str("ENVIRONMENT", "production")  # dev|qa|prod
    DEV_ROLE: str = get_env_str("DEV_ROLE", "core")  # core|gameagnt|web
    DEV_FEATURES: List[str] = (
        get_env_str("DEV_FEATURES", "fleet,inventory,blueprints,extraction").split(",")
        if get_env_str("DEV_FEATURES")
        else ["fleet", "inventory", "blueprints", "extraction"]
    )
    DEV_DEFAULT_FEATURE: str = get_env_str("DEV_DEFAULT_FEATURE", "fleet")

    # -----------------------------------------------------------------
    # Remote‑hosting (container)
    # -----------------------------------------------------------------
    CONTAINER_REMOTE_ENABLED: bool = get_env_bool("CONTAINER_REMOTE_ENABLED", False)
    CONTAINER_REMOTE_HOST: str = get_env_str("CONTAINER_REMOTE_HOST", "")
    CONTAINER_REMOTE_TLS: bool = get_env_bool("CONTAINER_REMOTE_TLS", False)
    CONTAINER_REMOTE_CA: str = get_env_str("CONTAINER_REMOTE_CA", "")
    CONTAINER_REMOTE_CERT: str = get_env_str("CONTAINER_REMOTE_CERT", "")
    CONTAINER_REMOTE_KEY: str = get_env_str("CONTAINER_REMOTE_KEY", "")

    # -----------------------------------------------------------------
    # Pricing CSV configuration
    # -----------------------------------------------------------------
    PRICE_ROOT_PATH: str = get_env_str("PRICE_ROOT_PATH", "") or None
    PRICE_SOURCE: str = get_env_str("PRICE_SOURCE", "static_csv")  # "static_csv" or "uex_api"
    IMPORT_PRICE_ON_STARTUP: bool = get_env_bool("IMPORT_PRICE_ON_STARTUP", False)

    # -----------------------------------------------------------------
    # Initialise on import – validate GAME_ROOT_PATH and load pricing if requested
    # -----------------------------------------------------------------
    _init_done = False

    @classmethod
    def _init_once(cls):
        if cls._init_done:
            return

        # 1️⃣ Validate game root
        try:
            GAME_ROOT_PATH = detect_game_root()
            validate_game_root()
        except RuntimeError as e:
            raise ImproperlyConfigured(
                f"Failed to initialise GAME_ROOT_PATH: {e}"
            )
        cls.GAME_ROOT_PATH = GAME_ROOT_PATH

        # 2️⃣ Optionally load pricing data on startup
        if cls.IMPORT_PRICE_ON_STARTUP:
            try:
                pricing = load_pricing_csv()
                apply_pricing_to_models(pricing)
            except Exception as e:
                # Log but don't crash; pricing can be imported later via /oam-import-pricing
                pass

        cls._init_done = True

    @classmethod
    def init(cls):
        """Call once at application startup (e.g. in run.sh or uvicorn startup)."""
        cls._init_once()

    # -----------------------------------------------------------------
    # Validation guard – call during init to ensure GAME_ROOT_PATH is valid
    # -----------------------------------------------------------------
    @classmethod
    def validate_game_root(cls) -> None:
        """Raise ImproperlyConfigured if the root is missing/invalid mandatory files."""
        if cls.GAME_ROOT_PATH is None:
            raise ImproperlyConfigured(
                "GAME_ROOT_PATH is not set. Set the GAME_ROOT_PATH env‑var "
                "or ensure automatic detection works."
            )
        if not _has_mandatory_sc_files(cls.GAME_ROOT_PATH):
            raise ImproperlyConfigured(
                f"GAME_ROOT_PATH '{cls.GAME_ROOT_PATH}' does not contain "
                "mandatory files: build_manifest.id and Data.p4k"
            )