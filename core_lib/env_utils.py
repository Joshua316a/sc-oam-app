import os
from typing import Optional


def get_env_str(name: str, default: Optional[str] = None) -> str:
    """Get an environment variable as a string."""
    return os.getenv(name, default or "").strip()


def get_env_int(name: str, default: Optional[int] = None) -> Optional[int]:
    """Get an environment variable as an integer, or return default if not set."""
    val = os.getenv(name)
    if val is None:
        return default
    try:
        return int(val)
    except ValueError:
        return default


def get_env_bool(name: str, default: Optional[bool] = None) -> bool:
    """Get an environment variable as a boolean."""
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "y"}


def resolve_path(path: str, base: Optional[str] = None) -> str:
    """Resolve a path relative to base if it's not absolute."""
    if os.path.isabs(path):
        return os.path.normpath(path)
    if base is None:
        base = os.getcwd()
    return os.path.normpath(os.path.join(base, path))