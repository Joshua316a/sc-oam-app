#!/usr/bin/env python3
"""Load a run.sh profile JSON file and output shell variable assignments."""

import json
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: load_profile.py <profile_name>", file=sys.stderr)
        sys.exit(1)
    
    profile_name = sys.argv[1]
    profile_file = f"profiles/{profile_name}.json"
    
    try:
        with open(profile_file) as f:
            profile = json.load(f)
    except FileNotFoundError:
        print(f"Profile '{profile_name}' not found", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in profile: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Output shell variable assignments
    env = profile.get('environment', '')
    agent = profile.get('agent', '')
    base_port = profile.get('base_port', '')
    frontend_port = profile.get('frontend_port', '')
    game_data = profile.get('game_data', '')
    
    # Print as shell export statements
    if env:
        print(f'export OAM_ENV="{env}"')
    if agent:
        print(f'export OAM_AGENT="{agent}"')
    if base_port:
        print(f'export SERVICE_BASE_PORT="{base_port}"')
    if frontend_port:
        print(f'export SERVICE_FRONTEND_PORT="{frontend_port}"')
    if game_data:
        print(f'export GAME_DATA_HOST_PATH="{game_data}"')
        print(f'export GAME_ROOT_PATH="/game/data"')

if __name__ == "__main__":
    main()