"""
OAM Logging Manager - Structured logging for Core and Agents.

Provides centralized, structured logging with:
- JSON Lines format for easy parsing
- Operation tracking (start, progress, complete, error)
- Agent identity correlation
- Query API for frontend consumption
"""

import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

LOG_DIR = Path.home() / ".config" / "sc-oam-app" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

OPERATION_LOG = LOG_DIR / "operations.log"
ERROR_LOG = LOG_DIR / "errors.log"
SYSTEM_LOG = LOG_DIR / "system.log"

_write_lock = threading.Lock()


def _write_log_entry(filepath: Path, entry: Dict[str, Any]) -> None:
    """Thread-safe append of a JSON line to a log file."""
    line = json.dumps(entry, separators=(",", ":"), sort_keys=True)
    with _write_lock:
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def log_operation(
    agent_id: str,
    operation: str,
    status: str,
    details: Optional[Dict[str, Any]] = None,
    log_file: str = "operations",
) -> None:
    """Log an operation event.

    Args:
        agent_id: The agent ID performing the operation
        operation: The operation name (e.g., "extract", "register", "database_create")
        status: Status of the operation (started, progress, completed, failed, cancelled)
        details: Optional additional details dictionary
        log_file: Which log file to write to ("operations", "errors", "system")
    """
    entry = {
        "timestamp": time.time(),
        "agent_id": agent_id,
        "operation": operation,
        "status": status,
    }
    if details:
        entry["details"] = details

    filepath_map = {
        "operations": OPERATION_LOG,
        "errors": ERROR_LOG,
        "system": SYSTEM_LOG,
    }
    filepath = filepath_map.get(log_file, OPERATION_LOG)
    _write_log_entry(filepath, entry)


def log_error(
    agent_id: str,
    operation: str,
    error: str,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """Log an error event.

    Args:
        agent_id: The agent ID encountering the error
        operation: The operation that failed
        error: The error message
        details: Optional additional details
    """
    entry = {
        "timestamp": time.time(),
        "agent_id": agent_id,
        "operation": operation,
        "status": "failed",
        "error": error,
    }
    if details:
        entry["details"] = details

    _write_log_entry(ERROR_LOG, entry)
    # Also write to operations log for correlation
    _write_log_entry(OPERATION_LOG, entry)


def read_logs(
    log_type: str = "operations",
    agent_id: Optional[str] = None,
    operation: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """Read log entries with optional filtering.

    Args:
        log_type: Type of log ("operations", "errors", "system")
        agent_id: Filter by agent ID
        operation: Filter by operation name
        status: Filter by status
        limit: Maximum number of entries to return (most recent first)

    Returns:
        List of log entry dictionaries, most recent first
    """
    filepath_map = {
        "operations": OPERATION_LOG,
        "errors": ERROR_LOG,
        "system": SYSTEM_LOG,
    }
    filepath = filepath_map.get(log_type, OPERATION_LOG)

    if not filepath.exists():
        return []

    entries: List[Dict[str, Any]] = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            # Apply filters
            if agent_id and entry.get("agent_id") != agent_id:
                continue
            if operation and entry.get("operation") != operation:
                continue
            if status and entry.get("status") != status:
                continue

            entries.append(entry)

    # Sort by timestamp descending, most recent first
    entries.sort(key=lambda e: e.get("timestamp", 0), reverse=True)

    # Apply limit
    if limit > 0:
        entries = entries[:limit]

    return entries


def get_log_summary() -> Dict[str, Any]:
    """Get a summary of all logs.

    Returns counts by status and operation type.
    """
    summary: Dict[str, Any] = {
        "operations": {"total": 0, "by_status": {}, "by_operation": {}},
        "errors": {"total": 0, "by_status": {}, "by_operation": {}},
        "system": {"total": 0, "by_status": {}, "by_operation": {}},
    }

    for log_type in ["operations", "errors", "system"]:
        entries = read_logs(log_type, limit=0)
        summary[log_type]["total"] = len(entries)
        for entry in entries:
            status = entry.get("status", "unknown")
            operation = entry.get("operation", "unknown")
            summary[log_type]["by_status"][status] = summary[log_type]["by_status"].get(status, 0) + 1
            summary[log_type]["by_operation"][operation] = summary[log_type]["by_operation"].get(operation, 0) + 1

    return summary