#!/usr/bin/env pwsh
============================================================================
== run.ps1 - Unified Development/QA/Production Entry Point
== 
== Purpose: Selects and starts the appropriate Docker compose configuration
==          based on environment and agent arguments.
==
== Usage:
==   .\run.ps1 [dev|qa|prod] [core|gameagnt|web]
==   .\run.ps1 [dev|qa|prod] [core|gameagnt|web] --base-port PORT --frontend-port PORT
==   .\run.ps1 [dev|qa|prod] [core|gameagnt|web] --game-data PATH
==
==   # Development with core OAMv2 (source mounts, auto-reload, default ports)
==   .\run.ps1 dev core
==
==   # QA testing (built artifacts, PostgreSQL, default ports)
==   .\run.ps1 qa core
==
==   # Production self-contained deployment (default ports)
==   .\run.ps1 prod core
==
==   # Development with game extraction agent
==   .\run.ps1 dev gameagnt
==
==   # Development with custom base port
==   .\run.ps1 dev core --base-port 9000
==
==   # QA with custom base and frontend port
==   .\run.ps1 qa core --base-port 9000 --frontend-port 3003
==
============================================================================

param(
    [ValidateSet('dev','qa','prod')]
    [string]$Environment,

    [ValidateSet('core','gameagnt','web')]
    [string]$Agent,

    [string]$BasePort,

    [string]$FrontendPort,

    [string]$GameData
)

Write-Host "🚀 sc-oam-app $Environment/$Agent" -ForegroundColor Green

# Default base port and frontend port
$DefaultBasePort = "8000"
$DefaultFrontendPort = "3000"

# Game data path (host path to Star Citizen installation)
$GameDataHostPath = ""

# Validate ENVIRONMENT argument
if (-not $Environment) {
    Write-Error "Environment argument required"
    echo "Usage: .\run.ps1 [environment] [agent] [options]"
    echo "Environments: dev, qa, prod"
    echo "Agents: core, gameagnt, web"
    return 1
}

if ($Environment -ne 'dev' -and $Environment -ne 'qa' -and $Environment -ne 'prod') {
    Write-Error "Invalid environment: $Environment"
    Write-Error "Must be one of: dev, qa, prod"
    return 1
}

# Validate AGENT argument
if (-not $Agent) {
    Write-Error "Agent argument required"
    return 1
}

if ($Agent -ne 'core' -and $Agent -ne 'gameagnt' -and $Agent -ne 'web') {
    Write-Error "Invalid agent: $Agent"
    Write-Error "Must be one of: core, gameagnt, web"
    return 1
}

# Set base port (use default if not specified)
if (-not $BasePort) {
    $BasePort = $DefaultBasePort
}

# Set frontend port (use default if not specified)
if (-not $FrontendPort) {
    $FrontendPort = $DefaultFrontendPort
}

# Set game data path and GAME_ROOT_PATH
if ($PSCmdLine.Contains('--game-data')) {
    # Extract the value after --game-data
    $gameDataIndex = $PSCmdLine.IndexOf('--game-data')
    if ($gameDataIndex -ge 0 -and $gameDataIndex -lt $PSCmdLine.Count - 1) {
        $GameData = $PSCmdLine[$gameDataIndex + 1]
    }
}

if ($GameData) {
    $GameDataHostPath = $GameData
    $GameRootPath = $GameDataHostPath
    Write-Host "Game data path: $GameDataHostPath" -ForegroundColor Cyan
    Write-Host "GAME_ROOT_PATH: $GameRootPath" -ForegroundColor Cyan
    Write-Host "Game Agent will scan this path on startup for SC environments" -ForegroundColor Yellow
}

# Export environment variables for docker compose
$env:SERVICE_BASE_PORT = $BasePort
$env:SERVICE_FRONTEND_PORT = $FrontendPort
$env:GAME_DATA_HOST_PATH = $GameDataHostPath
$env:GAME_ROOT_PATH = $GameRootPath

# ── Protection: Warn if Game Agent container is already running ----------
if ($Agent -eq 'gameagnt' -and $Environment) {
    $running = docker ps --format "{{.Names}}" 2>$null | Select-String "game-agent" | Select-String $Environment
    if ($running) {
        Write-Host ""
        Write-Host "⚠️ Warning: Game Agent container already running: $running" -ForegroundColor Yellow
        Write-Host "   Stop it first or use the same project to manage it."
        Write-Host ""
    }
}

# Build the docker compose command
# Map agent argument to compose file name: core->core, gameagnt->game, web->web
$AgentComposeName = 'core'
if ($Agent -eq 'gameagnt') { $AgentComposeName = 'game' }
if ($Agent -eq 'web') { $AgentComposeName = 'web' }

$ComposeCommand = "docker compose `
  -f docker-compose.yml `
  -f docker-compose.$Environment.yml `
  -f docker-compose.agent.$AgentComposeName.yml `
  --project-name sc-oam-app-$Environment `
  up --build"

# Display composition info
Write-Host "   Starting compose with:" -ForegroundColor Cyan
Write-Host "   - Base: docker-compose.yml (exports SERVICE_BASE_PORT, SERVICE_FRONTEND_PORT)" -ForegroundColor Gray
Write-Host "   - Profile: docker-compose.$Environment.yml" -ForegroundColor Gray
Write-Host "   - Agent: docker-compose.agent.$AgentComposeName.yml" -ForegroundColor Gray
if ($GameDataHostPath) { Write-Host "   - Game data path: $GameDataHostPath (GAME_ROOT_PATH set)" -ForegroundColor Gray }
Write-Host "   - SERVICE_BASE_PORT=$BasePort, SERVICE_FRONTEND_PORT=$FrontendPort" -ForegroundColor Gray
Write-Host "   - Effective ports - backend: $($BasePort + 2) offset, frontend: $($FrontendPort + 2) offset" -ForegroundColor Gray
Write-Host "   Launching sc-oam-app $Environment/$Agent..." -ForegroundColor Gray
Write-Host "   (Ctrl+C to stop, logs: docker compose logs -f)" -ForegroundColor Gray
Write-Host ""

# Execute the compose command
Invoke-Expression $ComposeCommand

# If we get here, compose was stopped
Write-Host ""
Write-Host "sc-oam-app $Environment/$Agent stopped" -ForegroundColor Yellow