#!/usr/bin/env python3
"""Example OAM Agent — demonstrates the OAMBaseAgent template.

This is a reference "monitoring" agent that:
  1. Extends OAMBaseAgent
  2. Registers with the Core backend on startup (autodiscovery)
  3. Sends periodic heartbeats
  4. Exposes a /health endpoint for the Core to monitor
  5. Performs domain-specific work in run()

Copy this file and customise it for your own agent.
"""

from __future__ import annotations

import random
import time
from typing import Dict, Any

from core_lib.oam_agent_base import OAMBaseAgent, run_agent


class ExampleMonitoringAgent(OAMBaseAgent):
    """Example agent that monitors something and reports status."""

    def __init__(self, **kwargs):
        # Default capabilities advertised to the Core backend
        capabilities = kwargs.pop("capabilities", None) or [
            "monitoring",
            "status-reporting",
            "health-checks",
        ]
        super().__init__(
            agent_type="monitoring",
            agent_role="monitor",
            capabilities=capabilities,
            version="0.1.0",
            **kwargs,
        )
        self._check_count = 0

    def run(self) -> None:
        """Main agent loop — perform monitoring work until stopped."""
        self.logger.info(
            "Monitoring agent run loop started",
            extra={"agent_id": self.agent_id},
        )

        while self.is_running():
            self._check_count += 1

            # Domain-specific work: simulate a monitoring check
            check_result = self._perform_check()

            # Log the result
            self.logger.info(
                "Monitoring check #%d complete: %s",
                self._check_count,
                check_result["status"],
                extra={
                    "agent_id": self.agent_id,
                    "check": self._check_count,
                    "result": check_result,
                },
            )

            # Update custom health details
            self._set_health(
                "running",
                {
                    "checks_performed": self._check_count,
                    "last_check": check_result,
                    "last_check_at": time.time(),
                },
            )

            # Sleep (interruptible — respects shutdown signals)
            self.sleep(10)

        self.logger.info(
            "Monitoring agent run loop ended",
            extra={"agent_id": self.agent_id, "total_checks": self._check_count},
        )

    def _perform_check(self) -> Dict[str, Any]:
        """Simulate a monitoring check. Replace with real logic."""
        # Simulate occasional failure for demonstration
        ok = random.random() > 0.2
        return {
            "status": "ok" if ok else "degraded",
            "latency_ms": random.randint(5, 200),
            "checked_at": time.time(),
        }


# ─── Entry point ────────────────────────────────────────────────────────

if __name__ == "__main__":
    run_agent(ExampleMonitoringAgent)
