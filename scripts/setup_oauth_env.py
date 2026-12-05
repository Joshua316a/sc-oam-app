#!/usr/bin/env python3
"""
Setup OAuth environment variables from Google client secret JSON.

Reads config/client_secret.json and writes a .env file with the
GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET variables needed by the
backend (api/routes/auth.py and api/routes/settings.py).

Usage:
    python scripts/setup_oauth_env.py

This will create/update .env in the project root with:
    GOOGLE_CLIENT_ID=...
    GOOGLE_CLIENT_SECRET=...

The .env file is gitignored and should never be committed.
"""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLIENT_SECRET_PATH = PROJECT_ROOT / "config" / "client_secret.json"
ENV_PATH = PROJECT_ROOT / ".env"


def load_client_secret(path: Path) -> dict:
    """Load and parse the Google OAuth client secret JSON file."""
    try:
        with open(path, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Error: Client secret file not found at {path}", file=sys.stderr)
        print(
            "Download it from Google Cloud Console and place it at config/client_secret.json",
            file=sys.stderr,
        )
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in {path}: {e}", file=sys.stderr)
        sys.exit(1)

    # Google OAuth client secret JSON can be "web" or "installed" type
    client_data = data.get("web") or data.get("installed")
    if not client_data:
        print(
            "Error: Could not find 'web' or 'installed' key in client secret JSON",
            file=sys.stderr,
        )
        sys.exit(1)

    client_id = client_data.get("client_id")
    client_secret = client_data.get("client_secret")

    if not client_id or not client_secret:
        print(
            "Error: Missing client_id or client_secret in client secret JSON",
            file=sys.stderr,
        )
        sys.exit(1)

    return client_id, client_secret


def write_env_file(client_id: str, client_secret: str, env_path: Path) -> None:
    """Write the .env file with OAuth credentials."""
    env_lines = [
        "# Google OAuth credentials - DO NOT COMMIT",
        f"GOOGLE_CLIENT_ID={client_id}",
        f"GOOGLE_CLIENT_SECRET={client_secret}",
    ]
    env_path.write_text("\n".join(env_lines) + "\n")
    print(f"Wrote {env_path}")


def main() -> None:
    client_id, client_secret = load_client_secret(CLIENT_SECRET_PATH)
    write_env_file(client_id, client_secret, ENV_PATH)
    print("")
    print("To use these credentials in the backend, source the .env file:")
    print("  source .env")
    print("")
    print("Or add them to your Docker environment via docker-compose.qa.yml:")
    print("  environment:")
    print("    - GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID}")
    print("    - GOOGLE_CLIENT_SECRET=${GOOGLE_CLIENT_SECRET}")


if __name__ == "__main__":
    main()
