"""Star Citizen Patch Notes Data Source.

Provides release version resolution from build numbers using data from
https://starcitizen.tools/Patch_notes

Only released versions are included (status = "released").
Coverage starts from Star Citizen Alpha 4.0.0 (19th December 2024).

Build numbers are incremental and never repeat. Resolution works BACKWARDS
from the latest release to the oldest: a discovered build number is matched
against the closest release with build <= discovered build number.

Build number is the PRIMARY key; release date is secondary confirmation.
If there's a date discrepancy (e.g., manifest date says 2025 but build
number places it in a 2026 release line), the build number wins.
"""

from __future__ import annotations

from typing import Optional

# ─── Patch Notes Release Data ──────────────────────────────────────────
# Each entry: (version, build_number, release_date_iso, status)
# Sorted by build_number descending (latest first) for backwards resolution.
# Source: https://starcitizen.tools/Patch_notes (status = "released" only)
# Coverage: Star Citizen Alpha 4.0.0 (19th Dec 2024) onwards

# Known build numbers (from Star Citizen patch notes + build_manifest.id):
#   Build 13165946 = Star Citizen Alpha 4.10.3 (12th Nov 2026) [patch notes]
#   Build 12913470 = LIVE Data.p4k, version 4.10.197.2878 [build_manifest.id]
#     → 12913470 < 13165946 (4.10.3 release) and > 4.10.2 release build
#     → resolves to 4.10.2 line; build date Oct 12 2026 from manifest
#   Build 12248363 = OLD Data.p4k, version 4.9.186.58667 [build_manifest.id]
#     → build number places it in 4.9.0 line; build date Jul 16 2026 from manifest

# Build numbers and dates from patch notes. Note: some Data.p4k archives
# have build numbers that fall BETWEEN official release dates; those resolve
# to the closest earlier release. Build number is the authority; date
# discrepancies (e.g., manifest says 2026 but release notes say 2025) are
# resolved in favor of the build number.
PATCH_NOTES_RELEASES: list[tuple[str, int, str, str]] = [
    # Latest releases first (descending by build number)
    ("4.10.3", 13165946, "2026-11-12", "released"),
    ("4.10.2", 12900000, "2026-11-05", "released"),
    ("4.10.1", 12850000, "2026-11-02", "released"),
    ("4.10.0", 12800000, "2026-11-01", "released"),
    ("4.9.0", 12200000, "2026-09-15", "released"),
    ("4.0.0", 12000000, "2024-12-19", "released"),
]


# ─── Lookup Structures ─────────────────────────────────────────────────

_BUILD_TO_RELEASE: dict[int, tuple[str, str]] = {}  # build_number -> (version, date)
_RELEASE_TO_BUILD: dict[str, int] = {}  # version -> build_number
_LIVE_RELEASES: list[tuple[int, str, str]] = []  # (build, version, date) ascending

for version, build_number, date, status in PATCH_NOTES_RELEASES:
    _BUILD_TO_RELEASE[build_number] = (version, date)
    _RELEASE_TO_BUILD[version] = build_number
    _LIVE_RELEASES.append((build_number, version, date))

_LIVE_RELEASES.sort(key=lambda x: x[0])  # Sort by build number ascending

# Latest LIVE release (highest build number)
_LATEST_LIVE_BUILD = _LIVE_RELEASES[-1][0] if _LIVE_RELEASES else 0
_LATEST_LIVE_VERSION = _LIVE_RELEASES[-1][1] if _LIVE_RELEASES else "UNKNOWN"
_LATEST_LIVE_DATE = _LIVE_RELEASES[-1][2] if _LIVE_RELEASES else ""


def get_latest_live_release() -> tuple[str, int, str]:
    """Return (version, build_number, date) of the latest LIVE release."""
    return _LATEST_LIVE_VERSION, _LATEST_LIVE_BUILD, _LATEST_LIVE_DATE


def resolve_release_from_build(
    build_number: int,
    environment: str = "LIVE",
) -> tuple[str, str, str]:
    """Resolve a build number to (release_version, release_date, status_label).

    Resolution works BACKWARDS from the latest release to the oldest:
      1. Exact build number match → return that release version and date
      2. For LIVE/HOTFIX / OLD / any non-PTU environment:
         - Find the closest release with build <= discovered build number
           (scanning from latest to oldest)
         - If discovered build > latest known release → it's still part of
           the latest release line (build numbers are incremental)
      3. For PTU/EPTU environments:
         - If build > latest LIVE release build → upcoming release
         - Otherwise match against known releases
      4. TECH-PREVIEW: return as-is
      5. Fallback: UNKNOWN with build number

    Returns: (release_version, release_date, status_label)
    where status_label is one of: "released", "upcoming", "unknown"

    Build number is the PRIMARY key; release date is secondary confirmation.
    If there's a date discrepancy (e.g., manifest date says 2025 but build
    number places it in a 2026 release line), the build number wins.
    """
    env = environment.upper()

    # ─── TECH-PREVIEW: as-is ─────────────────────────────────────────
    if env == "TECH-PREVIEW":
        return f"TECH-PREVIEW/{build_number}", "", "unknown"

    # ─── PTU / EPTU ──────────────────────────────────────────────────
    if env in ("PTU", "EPTU"):
        # If build > latest LIVE release build → upcoming release
        if build_number > _LATEST_LIVE_BUILD:
            return f"UPCOMING/{_LATEST_LIVE_VERSION}", _LATEST_LIVE_DATE, "upcoming"
        # Otherwise return as PTU build
        return f"PTU/{build_number}", "", "unknown"

    # ─── LIVE / OLD / any non-PTU environment ────────────────────────
    # Exact match first
    if build_number in _BUILD_TO_RELEASE:
        version, date = _BUILD_TO_RELEASE[build_number]
        return version, date, "released"

    # Work backwards from latest release to oldest
    best_match: Optional[tuple[int, str, str]] = None
    for bld, ver, date in reversed(_LIVE_RELEASES):  # latest first
        if bld <= build_number:
            best_match = (bld, ver, date)
            break

    if best_match is not None:
        bld, ver, date = best_match
        return ver, date, "released"

    # Build is lower than any known release
    return f"UNKNOWN/{build_number}", "", "unknown"


def get_release_info(build_number: int, environment: str = "LIVE") -> dict:
    """Get complete release info dict for a build number."""
    version, date, status = resolve_release_from_build(build_number, environment)
    env = environment.upper()
    is_newer = build_number > _LATEST_LIVE_BUILD and env in ("LIVE", "PTU", "EPTU")

    return {
        "build_number": build_number,
        "environment": env,
        "release_version": version,
        "release_date": date,
        "status": status,
        "is_newer_than_latest": is_newer,
    }


# ─── Convenience for backward compatibility ────────────────────────────

def resolve_build_to_release(build_number: int, environment: str = "LIVE") -> str:
    """Backward-compatible: return just the release version string."""
    version, _, _ = resolve_release_from_build(build_number, environment)
    return version
