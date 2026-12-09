#!/bin/bash
# run.sh - sc-oam-app Launch Shim
# Cross-platform entry point that delegates to the Python engine.
# Copy this file to run.bat and run.ps1 for Windows support.

# Allow running from any directory by locating engine.py relative to this script's directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENGINE_PATH="${SCRIPT_DIR}/engine.py"

if [ ! -f "$ENGINE_PATH" ]; then
    echo "❌ Error: engine.py not found at $ENGINE_PATH"
    exit 1
fi

# ── Protection: Warn if Game Agent container is already running ---------
# Prevent launching a second Game Agent compose project that would share
# the same Docker Compose project name space but with a different name.
AGENT=""
ENVIRONMENT=""
for arg in "$@"; do
    case "$arg" in
        dev|qa|prod) ENVIRONMENT="$arg" ;;
        gameagent|gameagnt) AGENT="gameagnt" ;;
    esac
done
if [ "$AGENT" = "gameagnt" ] && [ -n "$ENVIRONMENT" ]; then
    EXISTING=$(docker ps --format "{{.Names}}" 2>/dev/null | grep "game-agent" | grep "$ENVIRONMENT" || true)
    if [ -n "$EXISTING" ]; then
        echo "⚠️  Warning: Game Agent container already running: $EXISTING"
        echo "   Stop it first or use the same project to manage it."
        echo ""
    fi
fi

# Pass all arguments through to the engine
exec python3 "$ENGINE_PATH" "$@"