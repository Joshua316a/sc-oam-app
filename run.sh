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

# Pass all arguments through to the engine
exec python3 "$ENGINE_PATH" "$@"