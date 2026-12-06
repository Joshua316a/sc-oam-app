#!/usr/bin/env python3
"""
Step 1 of Phase 2C: Discover candidate item definition files inside .p4k archives.

Queries raw_entries in PostgreSQL (running in Docker) for files that are likely
item definition files, then shows them so we know what to read next.

Usage:
    python3 scripts/discover_item_definitions.py [job_id]

If no job_id is provided, discovers the most recent job_id from raw_entries.
"""

import subprocess
import sys


def run_psql(query: str) -> list[dict]:
    """Run a SQL query via docker exec psql and return results as list of dicts."""
    sql = query.replace("'", "\\'")  # basic escaping for shell
    cmd = [
        "docker", "exec", "sc-oam-app-qa-core-db-1",
        "psql", "-U", "oam_user", "-d", "sc_oam_qa",
        "-t", "-A", "-F", "|",  # tab-separated, no header
        "-c", sql,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        print(f"psql error: {result.stderr}")
        return []

    lines = result.stdout.strip().split("\n")
    results = []
    for line in lines:
        if not line.strip():
            continue
        parts = line.split("|")
        if len(parts) >= 4:
            results.append({
                "file_path": parts[0].strip(),
                "source_file": parts[1].strip(),
                "job_id": parts[2].strip(),
                "database_tag": parts[3].strip(),
            })
    return results


def discover_item_definition_files(job_id: str | None = None):
    """Find files inside .p4k archives that are likely item definitions."""

    # First, find available job_ids if none provided
    if job_id is None:
        rows = run_psql("""
            SELECT DISTINCT job_id, COUNT(*) as cnt
            FROM raw_entries
            GROUP BY job_id
            ORDER BY cnt DESC
            LIMIT 5
        """)
        if not rows:
            print("No databases found in raw_entries.")
            return []
        print("Available jobs (by row count):")
        for r in rows:
            print(f"  {r['job_id']}: {r['cnt']} rows")
        job_id = rows[0]["job_id"]
        print(f"\nUsing job_id: {job_id}\n")

    rows = run_psql(f"""
        SELECT file_path, source_file, job_id, database_tag
        FROM raw_entries
        WHERE COALESCE(job_id, database_tag) = '{job_id}'
          AND (
            file_path ILIKE '%armor%' OR
            file_path ILIKE '%weapon%' OR
            file_path ILIKE '%item%' OR
            file_path ILIKE '%.socpak' OR
            file_path ILIKE '%.xml' OR
            file_path ILIKE '%.json'
          )
        ORDER BY file_path
        LIMIT 50
    """)

    return rows


def main():
    job_id = sys.argv[1] if len(sys.argv) > 1 else None
    items = discover_item_definition_files(job_id)

    if not items:
        print("No candidate item definition files found.")
        return

    print(f"\nFound {len(items)} candidate file(s):\n")
    print(f"{'FILE_PATH':<80} | {'SOURCE_FILE':<20} | {'JOB_ID'}")
    print("-" * 120)
    for item in items:
        print(
            f"{item['file_path']:<80} | {item['source_file']:<20} | {item['job_id']}"
        )

    print(f"\nTotal: {len(items)} candidate file(s)")
    print("\nNext step: Pick one file_path and read it from inside the .p4k archive.")
    print("The source_file column tells you which .p4k archive contains it.")


if __name__ == "__main__":
    main()
