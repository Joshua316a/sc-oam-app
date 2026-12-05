# OAM Discord Integration Plan

## Overview

Set up a dedicated Discord server for OAM hosting its own BOT. The bot will use channels for ingesting requests from ORG members to use features provided by OAM. This creates a bridge between community interaction and the distributed development architecture.

---

## Discord Server Setup

### 1. Discord Application & Bot

| Component | Configuration |
|----------|------------|
| **Discord Application** | Create at https://discord.com/developers/applications |
| **Bot Token** | Generated from application dashboard |
| **Client ID** | For OAuth2 invite link generation |
| **Bot Permissions** | `Send Messages`, `Read Message History`, `Use Application Commands`, `Embed Links` |
| **Public Bot** | Toggle on/off based on whether external servers can add the bot |
| **Presence Activity** | Custom status: "monitoring OAM requests" or similar |

### 2. OAuth2 Invite Link

```
https://discord.com/oauth2/authorize?client={CLIENT_ID}&scope=bot&permissions={PERMISSIONS_BITFIELD}
```

Calculate appropriate permissions bitfield based on needed capabilities.

---

## Server Structure

### Text Channels

| Channel Name | Purpose | Topic/Description |
|----------|----------|------------------|
| `#📋-requests` | Main request intake channel | Members submit OAM feature requests |
| `#🔧-admin` | Admin-only commands | Bot configuration, status checks |
| `#📊-status` | System status updates | Bot uptime, error rates, processed requests |
| `#💡-suggestions` | Feature suggestions | Community feature ideas |
| `#📰-announcements` | Bot announcements | Deployment updates, version releases |
| `#❓-help` | Help & documentation | Usage guides, command reference |

### Voice Channels (Optional)

| Channel Name | Purpose |
|----------|----------|
| `🎮-oam-demo` | Live OAM feature demonstrations |
| `🛠️-support` | Real-time troubleshooting |

---

## Bot Command Structure

### Slash Commands (Interactions)

| Command | Description | Example |
|----------|----------|----------|
| `/oam-request <type> <details>` | Submit a feature request | `/oam-request ship-extract "I need Gladius extraction pipeline"` |
| `/oam-status` | Check bot and system status | `/oam-status` |
| `/oam-help` | Show available commands | `/oam-help` |
| `/oam-deploy <env>` | Trigger deployment | `/oam-deploy dev --base-port 9000` |
| `/oam-info` | Get OAM version/info | `/oam-info` |

### Command Categories

#### 1. Request Commands

```
oam-request ship <ship-name> <action>
  - Extract ship data
  - Generate inventory report
  - Export blueprint

oam-request inventory <player-id>
  - Pull current inventory
  - Check item availability
  - Generate categorization report

oam-request blueprint <item-id>
  - Extract blueprint data
  - Validate definitions
  - Generate P4K paths
```

#### 2. Administration Commands

```
oam-status
  - Returns: bot uptime, memory usage, active connections
  - Returns: OAM version, environment (dev/qa/prod)
  - Returns: last request processed timestamp

oam-clear-cache
  - Clear any cached data
  - Confirmation required: "Are you sure? (yes/no)"

oam-refresh-tokens
  - Refresh Discord OAuth tokens if applicable
```

#### 3. Deployment Commands

```
oam-deploy dev [--base-port N] [--frontend-port M]
  - Triggers ./run.sh dev core with optional port overrides
  - Returns: deployment status, container names, effective ports

oam-deploy qa [--base-port N] [--frontend-port M]
  - Triggers ./run.sh qa core with optional port overrides

oam-deploy prod [--base-port N] [--frontend-port M]
  - Triggers ./run.sh prod core with optional port overrides
```

#### 4. Information Commands

```
oam-info
  - Returns: OAM version (0.1.0)
  - Returns: default port scheme (dev: 8001/3001, qa: 8002/3002, prod: 8000/3000)
  - Returns: available environments (dev/qa/prod)
  - Returns: available agents (core/gameagnt/web)

oam-taxonomy
  - Returns: Type count (154), SubType count (96)
  - Returns: Category guidance (DO NOT use for inventory grouping)
```

---

## Integration with OAM Infrastructure

### 1. Environment Variable Integration

The bot will reference the same environment variables used by `run.sh`:

| Variable | Source | Purpose |
|----------|--------|---------|
| `SERVICE_BASE_PORT` | `run.sh` / docker-compose | Base port configuration |
| `SERVICE_FRONTEND_PORT` | `run.sh` / docker-compose | Frontend port configuration |
| `_version.py` | Single source of truth | Version reporting |
| `pyproject.toml` | Version sync | Package configuration |

### 2. Docker Compose Integration

Bot commands can trigger specific environment deployments:

```
oam-deploy dev core
  → Executes: ./run.sh dev core
  → Uses: docker-compose.yml + docker-compose.dev.yml + docker-compose.agent.core.yml
  → Ports: SERVICE_BASE_PORT=8001, SERVICE_FRONTEND_PORT=3001 (dev offsets)

oam-deploy qa core
  → Executes: ./run.sh qa core
  → Uses: docker-compose.yml + docker-compose.qa.yml + docker-compose.agent.core.yml
  → Ports: SERVICE_BASE_PORT=8002, SERVICE_FRONTEND_PORT=3002 (qa offsets)

oam-deploy prod core
  → Executes: ./run.sh prod core
  → Uses: docker-compose.yml + docker-compose.prod.yml + docker-compose.agent.core.yml
  → Ports: SERVICE_BASE_PORT=8000, SERVICE_FRONTEND_PORT=3000 (prod offsets)
```

### 3. Request Processing Pipeline

```
Discord Command → Bot Validation → OAM API Call → Response to Discord
                                         ↓
                              Log to #📊-status channel
```

#### Request Workflow Example

1. **User:** `/oam-request ship Gladius extract-hulls`
2. **Bot validates:** User has role, command format is correct
3. **Bot extracts:** Ship name ("Gladius"), action ("extract-hulls")
4. **Bot calls OAM API:** `POST /api/blueprints/extract` with ship parameters
5. **API processes:** Uses existing test suite validated logic
6. **Bot responds:** "✅ Extract initiated for Gladius. Request ID: #1234"
7. **Status logged:** `#📊-status` shows "1 extract request processed"

---

## Security & Access Control

### 1. Role-Based Access

| Role | Commands Allowed |
|--------|-----------------|
| **@everyone** | `/oam-help`, `/oam-status`, `/oam-info` |
| **@admin/mod** | All commands including administration |
| **@org-leader** | All commands + request priority tagging |
| **@bot-operator** | Bot management commands |

### 2. Command Validation

- **Rate limiting:** Max 5 commands per user per minute
- **Input sanitization:** Escape all user inputs to prevent injection
- **Role checking:** Verify user has required role before executing admin commands
- **Channel restrictions:** Admin commands only in `#🔧-admin`, general commands in `#📋-requests`

### 3. Error Handling

| Error Type | Bot Response | Log Level |
|----------|----------|----------|
| **Missing required args** | "❌ Missing required argument: `<ship-name>`. Usage: `/oam-request ship <name> <action>`" | warning |
| **Invalid ship name** | "❌ Unknown ship: `UnknownShip`. Valid prefixes: AEGS, MISC, etc." | warning |
| **Rate limited** | "⏰ Slow down! You've used 5 commands in the last minute. Wait before trying again." | info |
| **Execution error** | "❌ Error processing request. Check `#📊-status` for details." | error |
| **Unauthorized** | "❌ You don't have permission to use this command." | warning |

---

## Technical Implementation

### 1. Bot Framework

| Choice | Reason |
|--------|--------|
| **Python discord.py** | Mature, well-documented, good for slash commands |
| **Next best: discord.py with wavelink** | If audio/features needed later |
| **Alternative: discordjs/discord.js** | If Node.js preferred |

### 2. Bot Skeleton (Python)

```python
import discord
from discord import app_commands
import subprocess
import json
import os
from datetime import datetime

# Load config
INTENT = discord.Intents.default()
INTENT.message_content = True  # For prefix commands if needed
BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

client = discord.Client(intents=INTENT)
tree = app_commands.CommandTree(client)

@client.event
async def on_ready():
    print(f'🌐 Logged in as {client.user}')
    await tree.sync()  # Sync slash commands
    print('✅ Slash commands synced')

@tree.command(name="oam-request", description="Submit an OAM feature request")
@app_commands.describe(
    ship_type="Type of ship/request",
    action="Action to perform"
)
async def oam_request(interaction: discord.Interaction, ship_type: str, action: str):
    # Validate and process request
    await interaction.response.defer()
    
    # Call OAM via subprocess or API
    result = subprocess.run(
        ["./run.sh", "dev", "core"],
        capture_output=True, text=True
    )
    
    # Respond
    await interaction.followup.send(f"✅ Request processed: {ship_type} - {action}")

# Run bot
client.run(BOT_TOKEN)
```

### 3. Environment Setup

```env
# .env file (gitignored)
DISCORD_BOT_TOKEN=your_bot_token_here
DISCORD_GUILD_ID=your_guild_id_here
OAM_BASE_PORT=8000
OAM_FRONTEND_PORT=3000
OAM_ENV=dev  # or qa/prod
```

---

## Channel Workflow Examples

### Example 1: Ship Extraction Request

```
User: #📋-requests
Message: !oam-request Gladius extract_hulls

Bot: "📥 Received request: Gladius extract_hulls"
Bot: "✅ Initiating extraction pipeline..."
Bot: "📋 Request ID: #GL-2024-1234 added to `#📊-status`"

#📊-status:
"Last request: GL-2024-1234 - Gladius extract_hulls - Status: processing"

#🔧-admin:
"!oam-status" → "Bot online, 1 active request"
```

### Example 2: Inventory Report

```
User: #📋-requests
Message: /oam-request inventory 3170699229

Bot: "📥 Received inventory request for location-inventory ID: 3170699229"
Bot: "📊 Generating categorization report..."
Bot: "✅ Report complete. 24 items found."
Bot: "📤 Results posted to #📰-announcements (summary only for privacy)"
```

### Example 3: Deployment Trigger

```
Admin: #🔧-admin
Command: /oam-deploy qa core --base-port 9000 --frontend-port 3003

Bot: "🚀 Initiating QA deployment..."
Bot: "📡 Ports: SERVICE_BASE_PORT=9000, SERVICE_FRONTEND_PORT=3003"
Bot: "📦 Using: docker-compose.yml + docker-compose.qa.yml + docker-compose.agent.core.yml"
Bot: "✅ Deployment started. Containers: sc-oam-qa-core-1"
Bot: "🌐 Effective ports - backend: 9001, frontend: 3003"
Status logged to #📊-status with timestamp
```

---

## Maintenance & Roadmap

### Phase 1: Basic Integration (Week 1-2)
- [ ] Discord application created, bot token generated
- [ ] Server structure set up with channels
- [ ] Basic slash commands: `/oam-help`, `/oam-status`, `/oam-info`
- [ ] Role-based access control implemented
- [ ] Rate limiting basic

### Phase 2: Request Processing (Week 3-4)
- [ ] `/oam-request` command with ship/inventory/blueprint types
- [ ] Integration with OAM API endpoints
- [ ] Status channel logging
- [ ] Error handling and user feedback

### Phase 3: Deployment Control (Week 5-6)
- [ ] `/oam-deploy` command with environment/agent/port arguments
- [ ] Docker compose integration verified
- [ ] Port scheme override support
- [ ] Deployment confirmation and status

### Phase 4: Advanced Features (Week 7-8)
- [ ] Scheduled daily/weekly reports
- [ ] Request history and analytics
- [ ] Multi-server bot support (invite to multiple org Discord servers)
- [ ] Web dashboard for request visualization
- [ ] API webhook integration for custom workflows

---

## Cross-Reference with Existing Infrastructure

| Feature | Discord Integration | Existing OAM Component |
|----------|--------------------|----------------------|
| **Port scheme** | `/oam-deploy` uses `SERVICE_BASE_PORT`/`SERVICE_FRONTEND_PORT` | `run.sh` port configuration |
| **Version reporting** | `/oam-info` reads `_version.py` v0.1.0 | `_version.py` single source of truth |
| **Environment selection** | `/oam-deploy dev/qa/prod` | docker-compose profile system |
| **Agent selection** | `/oam-deploy core/gameagnt/web` | docker-compose.agent.*.yml configs |
| **Gap register** | `/oam-taxonomy` references REQ-CLS-01/04 | `docs/architecture/gap-register.md` |
| **Specification docs** | Bot can reference specs on demand | `docs/architecture/spec-*.md` files |

---

## 📋 Implementation Checklist

- [ ] Create Discord application at https://discord.com/developers/applications
- [ ] Generate bot token and OAuth2 credentials
- [ ] Set up dedicated Discord server with channel structure
- [ ] Invite bot to server using OAuth2 URL
- [ ] Install discord.py (or preferred framework)
- [ ] Implement core slash commands (`/oam-help`, `/oam-status`, `/oam-info`)
- [ ] Implement request commands (`/oam-request ship/inventory/blueprint`)
- [ ] Implement deployment commands (`/oam-deploy`)
- [ ] Add role-based access control
- [ ] Implement rate limiting and input validation
- [ ] Set up status channel logging
- [ ] Create error handling and user feedback messages
- [ ] Test all commands in development environment
- [ ] Document command reference in `#📖-help` channel
- [ ] Phase 2: Add advanced request processing
- [ ] Phase 3: Add deployment control from Discord
- [ ] Phase 4: Analytics and multi-server support

---

## 🎯 Benefits

1. **Community Accessibility:** ORG members can interact with OAM without technical CLI knowledge
2. **Quick Requests:** Rapid feature requests from anywhere with Discord
3. **Transparent Processing:** Status channel shows what's being processed and in what order
4. **Audit Trail:** All requests logged with timestamps and outcomes
5. **Lower Barrier to Entry:** No need to remember `run.sh` arguments or docker-compose flags
6. **24/7 Availability:** Bot can handle requests anytime, processes during scheduled runs
7. **Org Coordination:** Single channel for all OAM-related activity, searchable history

---

## 📝 Notes

- Keep bot token secure — never commit to repository
- Add `.env` to `.gitignore` 
- Consider using Discord's interactivity tags for button components
- Monitor Discord API rate limits (80 requests/5 seconds per bot)
- Set up monitoring/alerts for bot downtime
- Coordinate with org leadership on appropriate channel moderation
- Consider adding a web dashboard as complementary interface

*This plan can be incrementally implemented — start with basic commands and expand based on org feedback and usage patterns.*