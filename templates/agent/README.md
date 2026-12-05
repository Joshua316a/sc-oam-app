# OAM Agent Template

Copy this directory to create a new OAM agent. Each agent is a standalone
Python service that extends `OAMBaseAgent` and registers itself with the
Core backend for autodiscovery.

## Directory Layout

```
templates/agent/
├── README.md                      # This file
├── agent_entrypoint.sh            # Container entrypoint (copy to your agent)
├── docker-compose.agent.<name>.yml# Docker Compose service definition (copy & edit)
├── my_agent.py                    # Example agent implementation
└── requirements.txt               # Python dependencies
```

## Steps to Create a New Agent

1. **Copy this template** to a new location, e.g. `agents/my-new-agent/`

2. **Edit `docker-compose.agent.<name>.yml`**:
   - Set `OAM_AGENT=<your-agent-type>` (e.g. `monitoring`, `fleet`, `warehouse`)
   - Set `OAM_ROLE=<your-agent-role>` (e.g. `monitor`, `collector`, `executor`)
   - Set the container name prefix, ports, volumes, and command
   - Add to your `run.sh` invocation:
     `./run.sh dev <your-agent-type>`

3. **Edit `my_agent.py`**:
   - Subclass `OAMBaseAgent`
   - Implement `run()` with your domain logic
   - Optionally register a custom health check via `custom_health_check()`

4. **Run**:
   ```bash
   # Start core backend first (needed for agent registration)
   ./run.sh dev core

   # Start your new agent
   cd agents/my-new-agent
   pip install -r requirements.txt
   python my_agent.py
   ```

## How Autodiscovery Works

OAM agents use **network broadcast autodiscovery** — the agent broadcasts its
presence on the local network, and the Core backend picks it up without the
agent needing to know Core's IP address.

### Broadcast Flow

1. Agent starts → `OAMBaseAgent.start()` creates a UDP broadcast socket
2. Agent broadcasts `{"greeting": "Hello, I am a {agent_type} Agent", "agent": {...}}`
   on UDP port `37020` every 5 seconds
3. Core backend listens on port `37020` and registers the agent from the
   broadcast payload
4. Agent sends periodic heartbeats via `PUT /api/agents/{id}/heartbeat`
   (to the discovered Core URL, or `OAM_CORE_BACKEND_URL` as fallback)
5. Frontend Settings UI calls `GET /api/agents` to display discovered agents
6. If heartbeats stop for >90s, agent shows as "stale"

### What You Don't Need to Do

Because `OAMBaseAgent` handles broadcasting automatically, you **do not need**
to:
- Hardcode Core's IP address or URL in your agent code
- Call any registration function manually
- Write broadcast logic in your `run()` method

Just subclass `OAMBaseAgent`, implement `run()`, and the broadcast happens
automatically.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OAM_AGENT_ID` | Unique agent identifier | `<agent_type>-<uuid8>` |
| `OAM_AGENT` | Agent type (core/gameagnt/web/custom) | `agent` |
| `OAM_ROLE` | Agent role | `worker` |
| `DEPLOY_ENV` | dev \| qa \| prod | `dev` |
| `OAM_AGENT_HOST` | Hostname/IP where agent runs | auto-detected |
| `OAM_AGENT_PORT` | Port agent listens on | `8000` |
| `OAM_CORE_BACKEND_URL` | Core backend base URL (HTTP fallback only) | `http://backend:8000/api` |
| `OAM_HEARTBEAT_INTERVAL` | Seconds between heartbeats | `30` |
| `OAM_DISCOVERY_PORT` | UDP broadcast port | `37020` |

## Example: see `my_agent.py`
