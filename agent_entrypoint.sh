#!/bin/bash
# ============================================================================
# agent_entrypoint.sh - OAM Agent Container Entrypoint (TEMPLATE)
#
# Purpose: Common entrypoint for all OAM agent containers. Starts the agent's
#          Python application with environment-driven configuration.
#
# Copy this file into your agent's directory and edit the AGENT_MODULE and
# AGENT_CLASS variables to point at your agent implementation.
#
# Environment Variables (set via docker-compose):
#   OAM_AGENT, OAM_ROLE, DEPLOY_ENV, OAM_AGENT_HOST, OAM_AGENT_PORT,
#   OAM_CORE_BACKEND_URL, OAM_HEARTBEAT_INTERVAL, PYTHONUNBUFFERED
# ============================================================================

set -e

echo "🤖 Starting OAM Agent..."
echo "   Agent Type:  ${OAM_AGENT:-agent}"
echo "   Agent Role:  ${OAM_ROLE:-worker}"
echo "   Deploy Env:  ${DEPLOY_ENV:-dev}"
echo "   Agent Port:  ${OAM_AGENT_PORT:-8000}"
echo "   Core Backend: ${OAM_CORE_BACKEND_URL:-http://backend:8000/api}"
echo ""

# Ensure /app directory exists
mkdir -p /app

# ── Edit these two lines for your agent ─────────────────────────────────
# AGENT_MODULE is the Python module to import (e.g. "my_agent")
# AGENT_CLASS is the class to instantiate (e.g. "MyAgent")
AGENT_MODULE="${AGENT_MODULE:-my_agent}"
AGENT_CLASS="${AGENT_CLASS:-MyAgent}"
# ────────────────────────────────────────────────────────────────────────

# Run the agent module
exec python -c "
import importlib
import sys
sys.path.insert(0, '/app')
mod = importlib.import_module('${AGENT_MODULE}')
cls = getattr(mod, '${AGENT_CLASS}')
from core_lib.oam_agent_base import run_agent
run_agent(cls)
"
