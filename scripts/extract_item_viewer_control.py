#!/usr/bin/env python3
"""
Step 2 of Phase 2C: Read item definition files from .p4k archives and
store them in the PostgreSQL item_definitions table.

This script runs INSIDE the Game Agent container (sc-oam-app-qa-gameagent-game-agent-1)
because that's where the .p4k archives are located.

It:
1. Connects to PostgreSQL (sc-oam-app-qa-core-db-1)
2. Queries raw_entries for .socpak files that are likely item definitions
3. Opens Data.p4k using scdatatools
4. Reads specific .socpak files from inside the archive
5. Parses them (extracts .xml from .socpak ZIP archives)
6. Inserts into item_definitions table

Run with: docker exec sc-oam-app-qa-gameagent-game-agent-1 python3 /tmp/extract_item_definitions.py [limit]
"""

import sys
import os
import json
import zipfile
import io
import psycopg2
from psycopg2.extras import RealDictCursor, Json

try:
    import scdatatools
    from scdatatools.p4k import P4KFile
except ImportError:
    print("scdatatools not installed. Install with: pip install scdatatools")
    sys.exit(1)

DB_CONFIG = {
    "host": "sc-oam-app-qa-core-db-1",
    "port": 5432,
    "dbname": "sc_oam_qa",
    "user": "oam_user",
    "password": "password",
}

P4K_PATH = "/game/data/LIVE/Data.p4k"


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def get_candidate_files(conn, limit=5):
    """Query raw_entries for .socpak files that are likely item definitions."""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT file_path, source_file, job_id, database_tag
            FROM raw_entries
            WHERE COALESCE(job_id, database_tag) = %s
              AND file_path ILIKE '%.socpak'
              AND (
                file_path ILIKE '%armor%' OR
                file_path ILIKE '%weapon%' OR
                file_path ILIKE '%item%' OR
                file_path ILIKE '%items/%'
              )
            ORDER BY file_path
            LIMIT %s
        """,
            ("extract-4bb2dd852ff0", limit),
        )
        return cur.fetchall()


def read_file_from_p4k(p4k_path: str, internal_path: str) -> bytes | None:
    """Read a file from inside a .p4k archive using scdatatools."""
    try:
        with P4KFile(p4k_path) as p4k:
            for entry in p4k:
                if entry.name == internal_path:
                    return entry.read()
            return None
    except Exception as e:
        print(f"  Error reading {internal_path} from {p4k_path}: {e}")
        return None


def parse_item_definition(raw_bytes: bytes, file_path: str) -> dict | None:
    """Parse a .socpak file into an item definition dict.

    .socpak files are ZIP archives containing .xml files with item definitions.
    """
    try:
        z = zipfile.ZipFile(io.BytesIO(raw_bytes))
    except Exception as e:
        print(f"  Not a ZIP file: {file_path}: {e}")
        return None

    xml_files = [n for n in z.namelist() if n.endswith(".xml")]
    if not xml_files:
        return None

    for xml_name in xml_files:
        try:
            xml_content = z.read(xml_name).decode("utf-8", errors="replace")
            parsed = parse_xml_item(xml_content, xml_name)
            if parsed:
                return parsed
        except Exception as e:
            print(f"    Failed to parse {xml_name}: {e}")
            continue

    return None


def parse_xml_item(xml_content: str, file_name: str) -> dict | None:
    """Parse an XML item definition file into a dict."""
    import xml.etree.ElementTree as ET

    try:
        root = ET.fromstring(xml_content)
    except Exception as e:
        return None

    result = {
        "item_name": file_path.split("/")[-1].replace(".xml", ""),
        "item_type": "unknown",
        "item_subtype": "",
        "description": "",
        "properties": {},
        "requirements": {},
        "tags": [],
    }

    root_name = root.get("name", "")
    if root_name:
        result["item_name"] = root_name

    for tag_elem in root.findall(".//Tag"):
        tag_id = tag_elem.get("TagId", "")
        if tag_id:
            result["tags"].append(tag_id)

    for oc_elem in root.findall(".//OC"):
        oc_name = oc_elem.get("name", "")
        oc_type = oc_elem.get("type", "")
        oc_guid = oc_elem.get("guid", "")

        if oc_name and not result["item_name"]:
            result["item_name"] = oc_name
        if oc_type and not result["item_type"]:
            result["item_type"] = oc_type

        for attr_name, attr_value in oc_elem.attrib.items():
            if attr_name not in ("name", "type", "guid", "staticEntityCount", "radius"):
                result["properties"][attr_name] = attr_value

    for attr_name, attr_value in root.attrib.items():
        if attr_name not in ("version", "name", "tags", "type", "editorBuildChangelist",
                             "entityCountPLA", "entityCountALE", "entityCountStatic",
                             "entityCountDynamic", "entityCountUnique", "minBounds",
                             "maxBounds", "radius", "crcSOC"):
            result["properties"][attr_name] = attr_value

    return result


def store_item_definition(conn, parsed: dict, file_path: str, source_file: str,
                          job_id: str, database_tag: str):
    """Insert item definition into item_definitions table."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO item_definitions (
                record_guid, item_type, item_subtype, item_name,
                description, properties, requirements, tags,
                p4k_path, source_file, database_tag, job_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (record_guid) DO NOTHING
        """,
            (
                parsed.get("record_guid"),
                parsed.get("item_type"),
                parsed.get("item_subtype"),
                parsed.get("item_name"),
                parsed.get("description"),
                Json(parsed.get("properties", {})),
                Json(parsed.get("requirements", {})),
                parsed.get("tags", []),
                file_path,
                source_file,
                database_tag,
                job_id,
            ),
        )


def main(limit: int = 5):
    conn = get_connection()
    try:
        rows = get_candidate_files(conn, limit=limit)
        print(f"Found {len(rows)} candidate .socpak files\n")

        for row in rows:
            file_path = row["file_path"]
            source_file = row["source_file"]
            job_id = row["job_id"]

            print(f"Processing {file_path} from {source_file}...")

            raw_bytes = read_file_from_p4k(P4K_PATH, file_path)
            if raw_bytes is None:
                print(f"  FAILED: Could not read {file_path} from {P4K_PATH}")
                continue

            print(f"  Read {len(raw_bytes)} bytes")

            parsed = parse_item_definition(raw_bytes, file_path)
            if parsed is None:
                print(f"  SKIPPED: Could not parse {file_path}")
                continue

            print(f"  Parsed: {parsed.get('item_name', 'unknown')}")

            store_item_definition(
                conn, parsed, file_path, source_file, job_id,
                database_tag=row["database_tag"],
                p4k_path=P4K_PATH,
            )
            conn.commit()
            print(f"  STORED in item_definitions")

        print(f"\nDone! Processed {len(rows)} file(s).")
    finally:
        conn.close()


if __name__ == "__main__":
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    main(limit=limit)
