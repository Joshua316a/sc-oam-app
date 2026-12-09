@echo off
============================================================================
== run.bat - Unified Development/QA/Production Entry Point
== 
== Purpose: Selects and starts the appropriate Docker compose configuration
==          based on environment and agent arguments.
== 
== Usage:
==   run.bat [dev|qa|prod] [core|gameagnt|web]
==   run.bat [dev|qa|prod] [core|gameagnt|web] --base-port PORT --frontend-port PORT
==   run.bat [dev|qa|prod] [core|gameagnt|web] --game-data PATH
== 
==   # Development with core OAMv2 (source mounts, auto-reload, default ports)
==   run.bat dev core
== 
==   # QA testing (built artifacts, PostgreSQL, default ports)
==   run.bat qa core
== 
==   # Production self-contained deployment (default ports)
==   run.bat prod core
== 
==   # Development with game extraction agent
==   run.bat dev gameagnt
== 
==   # Development with custom base port
==   run.bat dev core --base-port 9000
== 
==   # QA with custom base and frontend port
==   run.bat qa core --base-port 9000 --frontend-port 3003
== 
==   # Windows example (Git Bash or WSL):
==   run.bat dev gameagnt --game-data "//C:/Program Files/Roberts Space Industries/StarCitizen"
============================================================================

setlocal

:: Color output helpers
set RED=%~2
set GREEN=%~3
set YELLOW=%~4
set BLUE=%~5
set NC=%~6

:: Default base port and frontend port
set DEFAULT_BASE_PORT="8000"
set DEFAULT_FRONTEND_PORT="3000"

:: Game data path (host path to Star Citizen installation)
set GAME_DATA_HOST_PATH=""

:: Parse arguments
set ENVIRONMENT=""
set AGENT=""
set BASE_PORT=""
set FRONTEND_PORT=""
set GAME_DATA=""

:parse_args
if %1.==. goto exit_help

set arg=%1

:: Process arguments
shift /P:nothing 2>nul || true

:args_loop
if "%1"=="" goto args_done

set "arg=%1"

case "%arg%" in
    dev|qa|prod)
        if "[%ENVIRONMENT%]"=="[]" set ENVIRONMENT=%arg%
        shift
        goto args_loop
        ;;
    core|gameagnt|web)
        if "[%AGENT%]"=="[]" set AGENT=%arg%
        shift
        goto args_loop
        ;;
    --base-port)
        set BASE_PORT=%2
        shift 2
        goto args_loop
        ;;
    --frontend-port)
        set FRONTEND_PORT=%2
        shift 2
        goto args_loop
        ;;
    --game-data)
        set GAME_DATA=%2
        shift 2
        goto args_loop
        ;;
    --help|-h)
        goto show_help
        ;;
    *)
        echo Unknown argument: %1
        goto show_help
        ;;
esac
goto args_loop

:args_done

:: Validate ENVIRONMENT argument
if "[%ENVIRONMENT%]"=="[" goto exit_error
echo Error: Environment argument required
goto exit_cleanup

if /i not "%ENVIRONMENT%"=="dev" if /i not "%ENVIRONMENT%"=="qa" if /i not "%ENVIRONMENT%"=="prod" goto exit_error
echo Invalid environment: %ENVIRONMENT%
echo Must be one of: dev, qa, prod
goto exit_cleanup

:: Validate AGENT argument
if "[%AGENT%]"=="[" goto exit_error
echo Error: Agent argument required
goto exit_cleanup

if /i not "%AGENT%"=="core" if /i not "%AGENT%"=="gameagnt" if /i not "%AGENT%"=="web" goto exit_error
echo Invalid agent: %AGENT%
echo Must be one of: core, gameagnt, web
goto exit_cleanup

:: Set base port (use default if not specified)
if "%BASE_PORT%"=="" set BASE_PORT=%DEFAULT_BASE_PORT%

:: Set frontend port (use default if not specified)
if "%FRONTEND_PORT%"=="" set FRONTEND_PORT=%DEFAULT_FRONTEND_PORT%

:: Set game data path and GAME_ROOT_PATH
if not "%GAME_DATA%"=="" (
    set GAME_DATA_HOST_PATH=%GAME_DATA%
    set GAME_ROOT_PATH=%GAME_DATA_HOST_PATH%
    echo Game data path: %GAME_DATA_HOST_PATH%
    echo GAME_ROOT_PATH: %GAME_ROOT_PATH%
    echo Game Agent will scan this path on startup for SC environments
)

:: ── Protection: Warn if Game Agent container is already running ----------
if /i "%AGENT%"=="gameagnt" if not "%ENVIRONMENT%"=="" (
    docker ps --format "{{.Names}}" 2>nul | findstr "game-agent" >nul 2>&1
    if not errorlevel 1 (
        echo.
        echo ^⚠️^  Warning: Game Agent container appears to be running.
        echo   Stop it first if it is for %ENVIRONMENT%.
        echo.
    )
)

:: Export environment variables for docker compose
set SERVICE_BASE_PORT=%BASE_PORT%
set SERVICE_FRONTEND_PORT=%FRONTEND_PORT%
set GAME_DATA_HOST_PATH=%GAME_DATA_HOST_PATH%
set GAME_ROOT_PATH=%GAME_ROOT_PATH%

:: Build the docker compose command
:: Map agent argument to compose file name: core->core, gameagnt->game, web->web
set AGENT_COMPOSE_NAME=core
if /i "%AGENT%"=="gameagnt" set AGENT_COMPOSE_NAME=game
if /i "%AGENT%"=="web" set AGENT_COMPOSE_NAME=web

set COMPOSE_COMMAND=docker compose ^
  -f docker-compose.yml ^
  -f docker-compose.%ENVIRONMENT%.yml ^
  -f docker-compose.agent.%AGENT_COMPOSE_NAME%.yml ^
  --project-name sc-oam-app-%ENVIRONMENT% ^
  up --build

:: Display composition info
echo.
echo   Starting compose with:
echo   - Base: docker-compose.yml (exports SERVICE_BASE_PORT, SERVICE_FRONTEND_PORT)
echo   - Profile: docker-compose.%ENVIRONMENT%.yml
echo   - Agent: docker-compose.agent.%AGENT_COMPOSE_NAME%.yml
if not "%GAME_DATA_HOST_PATH%"=="" echo   - Game data path: %GAME_DATA_HOST_PATH% (GAME_ROOT_PATH set)
echo   - SERVICE_BASE_PORT=%BASE_PORT%, SERVICE_FRONTEND_PORT=%FRONTEND_PORT%
for /F "tokens=2,3 delims=()" %%E in ("%ENVIRONMENT%") do (
    echo   - Effective ports - backend: %%E (+2 offset), frontend: %%F (+2 offset)
)

echo.
echo   Launching sc-oam-app %ENVIRONMENT%/%AGENT%...
echo   (Ctrl+C to stop, logs: docker compose logs -f)
echo.

:: Execute the compose command
%COMPOSE_COMMAND%

:: If we get here, compose was stopped
echo.
echo sc-oam-app %ENVIRONMENT%/%AGENT% stopped
echo.

:: Restart instructions
echo To restart with same settings:
echo   run.bat %ENVIRONMENT% %AGENT% --base-port %BASE_PORT% --frontend-port %FRONTEND_PORT%
if not "%GAME_DATA%"=="" echo   run.bat %ENVIRONMENT% %AGENT% --game-data %GAME_DATA%
echo.
echo To restart with defaults:
echo   run.bat %ENVIRONMENT% %AGENT%

goto exit_cleanup

:: === Help ===
:show_help
echo.
echo Usage: run.bat [environment] [agent] [options]
echo.
echo Environments:   dev, qa, prod
echo Agents:         core, gameagnt, web
echo.
echo Options:
echo   --base-port PORT       Set base port (default: 8000)
echo   --frontend-port PORT   Set frontend port (default: 3000)
echo   --game-data PATH       Host path to Star Citizen installation
echo                         (e.g., /Users/colin/Downloads/GameData or
echo                         //C:/Program Files/Roberts Space Industries/StarCitizen)
echo                         When provided, sets GAME_ROOT_PATH for the Game
echo                         Agent to auto-discover environments (LIVE, PTU,
echo                         EPTU, TECH-PREVIEW) on startup.
echo                         To mount the folder into the container, add:
echo                         -v //PATH:/game/data:ro to docker compose
echo.
echo Examples:
echo   run.bat dev core
echo   run.bat qa core
echo   run.bat prod core
echo   run.bat dev gameagnt
echo   run.bat dev gameagnt --game-data /Users/colin/Downloads/GameData
echo   run.bat dev gameagnt --game-data "//C:/Program Files/Roberts Space Industries/StarCitizen"
echo.
goto exit_cleanup

:: === Error ===
:exit_error
echo.
echo Error: %1
goto show_help

:: === Cleanup ===
:exit_cleanup
endlocal