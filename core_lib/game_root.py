"""Game root detection for Star Citizen installations.

Cross-platform support:
  - Windows: C:\\Program Files\\Roberts Space Industries\\StarCitizen LIVE\\
  - Linux:   ~/.steam/steam/steamapps/common/Star Citizen LIVE/
  - macOS:   ~/Library/Application Support/Star Citizen LIVE/
  - WSL:     /mnt/c/Program Files/Roberts Space Industries/StarCitizen LIVE/

Partial installations are supported: a folder containing either
build_manifest.id OR Data.p4k is considered a valid game environment.
File matching is case-insensitive for case-sensitive filesystems (Linux).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional


def _find_case_insensitive(folder: str, filename: str) -> Optional[str]:
    """Return full path if filename exists in folder (case-insensitive)."""
    try:
        for entry in os.listdir(folder):
            if entry.lower() == filename.lower():
                return os.path.join(folder, entry)
    except OSError:
        pass
    return None


def _has_mandatory_sc_files(folder: str) -> bool:
    """Return True if folder contains build_manifest.id OR Data.p4k.

    Either file qualifies as a valid Star Citizen environment.
    Matching is case-insensitive for case-sensitive filesystems (Linux).
    """
    has_manifest = _find_case_insensitive(folder, "build_manifest.id") is not None
    has_data = _find_case_insensitive(folder, "Data.p4k") is not None
    return has_manifest or has_data


# ─── Platform-Specific Search Paths ──────────────────────────────────────

def _windows_search_paths() -> List[str]:
    """Common Windows install locations for Star Citizen."""
    paths = []
    for drive in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        drive_root = f"{drive}:\\"
        if not os.path.isdir(drive_root):
            continue
        for base in ("Program Files", "Program Files (x86)"):
            rsi_root = os.path.join(drive_root, base)
            if os.path.isdir(rsi_root):
                paths.append(rsi_root)
    return paths


def _linux_search_paths() -> List[str]:
    """Common Linux install locations for Star Citizen."""
    home = os.path.expanduser("~")
    paths = [
        os.path.join(home, ".steam", "steam", "steamapps", "common", "Star Citizen"),
        os.path.join(home, ".steam", "root", "steamapps", "common", "Star Citizen"),
        os.path.join(home, ".local", "share", "Steam", "steamapps", "common", "Star Citizen"),
        os.path.join(home, "Games", "Star Citizen"),
        os.path.join(home, "games", "Star Citizen"),
        "/mnt/c/Program Files/Roberts Space Industries/StarCitizen",
        "/mnt/d/Program Files/Roberts Space Industries/StarCitizen",
    ]
    return [p for p in paths if os.path.isdir(p)]


def _darwin_search_paths() -> List[str]:
    """Common macOS install locations for Star Citizen."""
    home = os.path.expanduser("~")
    paths = [
        os.path.join(home, "Library", "Application Support", "Star Citizen"),
        os.path.join(home, "Library", "Application Support", "Steam", "steamapps", "common", "Star Citizen"),
        "/Applications/Star Citizen",
    ]
    return [p for p in paths if os.path.isdir(p)]


def _discover_game_environments_on_host() -> List[Dict[str, Any]]:
    """Scan all platforms for Star Citizen installations.

    Returns a list of dicts, one per discovered environment:
        {
            "environment": "LIVE",       # env folder name
            "path": "/path/to/Star Citizen LIVE/LIVE",
            "build_number": 13165946,    # from build_manifest.id, or None
            "has_manifest": True,
            "has_data_p4k": True,
        }
    """
    results: List[Dict[str, Any]] = []

    # Collect all candidate root directories
    root_dirs: List[str] = []

    # Add platform-specific search paths
    import platform
    system = platform.system().lower()
    if system == "windows":
        root_dirs.extend(_windows_search_paths())
    elif system == "linux":
        root_dirs.extend(_linux_search_paths())
    elif system == "darwin":
        root_dirs.extend(_darwin_search_paths())

    # Also check env var GAME_ROOT_PATH if set
    env_var = os.getenv("GAME_ROOT_PATH")
    if env_var and os.path.isdir(env_var):
        root_dirs.append(env_var)

    # Deduplicate
    seen = set()
    unique_roots = []
    for p in root_dirs:
        norm = os.path.normcase(os.path.abspath(p))
        if norm not in seen:
            seen.add(norm)
            unique_roots.append(p)

    # Scan each root for environments
    for root in unique_roots:
        try:
            entries = os.listdir(root)
        except OSError:
            continue
        for name in entries:
            folder = os.path.join(root, name)
            if not os.path.isdir(folder):
                continue
            if not _has_mandatory_sc_files(folder):
                continue

            # Read build number from manifest
            build_number = None
            manifest_path = os.path.join(folder, "build_manifest.id")
            if os.path.isfile(manifest_path):
                try:
                    build_number = int(Path(manifest_path).read_text().strip())
                except (ValueError, OSError):
                    pass

            results.append({
                "environment": name,
                "path": folder,
                "build_number": build_number,
                "has_manifest": os.path.isfile(manifest_path),
                "has_data_p4k": _find_case_insensitive(folder, "Data.p4k") is not None,
            })

    return results


# ─── Public API ──────────────────────────────────────────────────────────

def detect_game_root() -> str:
    """Return a single path to use as the game root.

    Priority:
        1. GAME_ROOT_PATH env-var (if set and points at a valid SC folder)
        2. First environment found by scanning common locations
        3. Runtime error – caller must set GAME_ROOT_PATH manually.
    """
    # ① env-var override (highest priority)
    env_var = os.getenv("GAME_ROOT_PATH")
    if env_var and os.path.isdir(env_var):
        if _has_mandatory_sc_files(env_var):
            return os.path.normpath(env_var)

    # ② Scan common locations
    results = _discover_game_environments_on_host()
    if results:
        return os.path.abspath(results[0]["path"])

    # ③ Nothing found – raise so the caller can give a clear message
    raise RuntimeError(
        "Could not automatically detect a valid Star Citizen install folder. "
        "Set GAME_ROOT_PATH env-var manually, or ensure the install folder contains "
        "build_manifest.id or Data.p4k in a LIVE-named subfolder."
    )


def discover_game_environments(root_path: str) -> List[str]:
    """Scan *root_path* for sub-folders that contain SC signature files.

    Returns names of sub-folders that contain build_manifest.id OR Data.p4k.
    Each name is the environment tag (e.g., "LIVE", "PTU").

    Example:
        >>> discover_game_environments(r"C:\\Program Files\\Roberts Space Industries\\StarCitizen LIVE")
        ['LIVE', 'PTU']
    """
    if not os.path.isdir(root_path):
        raise RuntimeError(f"Root path does not exist: {root_path}")

    env_names: List[str] = []
    for name in os.listdir(root_path):
        folder = os.path.join(root_path, name)
        if not os.path.isdir(folder):
            continue
        if _has_mandatory_sc_files(folder):
            env_names.append(name)

    return env_names


def discover_all_game_environments() -> List[Dict[str, Any]]:
    """Scan all platforms for Star Citizen installations.

    Returns a list of dicts with build info for each discovered environment.
    Useful for agents running on hosts with multiple game installations.
    """
    return _discover_game_environments_on_host()
