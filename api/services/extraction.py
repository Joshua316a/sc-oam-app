"""Extraction Pipeline for Data.p4k Files.

Parses Star Citizen Data.p4k archive files using the scdatatools library
(https://github.com/Joshua316a/scdatatools) and creates reference SQLite
databases for use in the new sc-oam-app.

OAMv2 design principle: capture EVERYTHING in the generated database with no
filtering or categorisation during extraction. Once all data has been 'mined'
from the Game data files then filtering and categorisation commences downstream.

Phase 1: File metadata map — captures every file entry from .p4k archives
with path, compressed/uncompressed sizes. No filtering, no categorisation.
Takes minutes.

Phase 2: Content parsing — opens relevant files (XML item defs, socpak
object containers, etc.) and extracts structured game data into typed
database tables (ships, weapons, components, armor, etc.). Takes 1-2 hours.

Phase 3 (downstream): Filtering and cataloguing into manageable OAM-usable form.

SECTIONED PROCESSING & CACHING:
- Each .p4k file is processed as a section — committed to SQLite individually
- A state file tracks which p4k files have been processed (caching)
- On crash/restart, extraction resumes from the last completed section
- Small yield sleep between sections balances load on the system
- Records stream directly into SQLite — no intermediate lists (OOM-safe)
"""

import io
import json
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import psycopg2
from sqlalchemy.exc import IntegrityError

# ─── PostgreSQL Models ─────────────────────────────────────────────────────
from api.models.raw_entry import RawEntry, ParsedContent
from api.models.oam_record import OamRecord
from api.models.extraction_database import ExtractionDatabase
from core.database import SessionLocal

# ─── scdatatools Integration ───────────────────────────────────────────────
# Uses scdatatools.p4k.P4KFile for parsing Star Citizen Data.p4k archives.
# This handles ZIP, ZIP64, and JiJi v2 formats correctly, with proper
# magic byte detection, extra field handling, and streaming reads.
try:
    from scdatatools.p4k import P4KFile
    from scdatatools.forge import DataCoreBinary
    HAS_SCDATATOOLS = True
except ImportError:  # pragma: no cover - fallback only when scdatatools missing
    HAS_SCDATATOOLS = False


# ─── State File Management (Caching) ───────────────────────────────

def _load_state(state_path: Path) -> Dict:
    """Load extraction state from JSON file for caching/resume support."""
    if not state_path.exists():
        return {"processed_files": {}, "total_records": 0, "last_updated": 0}
    try:
        with open(state_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"processed_files": {}, "total_records": 0, "last_updated": 0}


def _save_state(state_path: Path, state: Dict) -> None:
    """Save extraction state to JSON file."""
    state["last_updated"] = time.time()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(state_path, "w") as f:
        json.dump(state, f, indent=2)


# ─── Phase 1: File Metadata Extraction (Streaming) ───────────────


def parse_p4k_archive_streaming(
    filepath: Path,
    db_session_factory: Optional[callable] = None,
    commit_every: int = 10000,
    record_progress_callback: Optional[callable] = None,
    postgres_sync_callback: Optional[callable] = None,
    post_commit_callback: Optional[callable] = None,
    job_id: str | None = None,
    skip_count: int = 0,
    phase_id: str | None = None,
) -> int:
    """Phase 1: Stream ALL file entries from a .p4k archive directly to PostgreSQL.

    Uses scdatatools.p4k.P4KFile which handles ZIP, ZIP64, and JiJi v2
    formats correctly. Records are inserted one at a time — no intermediate
    list is built, so memory stays bounded regardless of archive size.

    Commits to PostgreSQL every `commit_every` records for crash safety.
    Calls `record_progress_callback(current_count, total_entries)` every
    `commit_every` records so callers can report intra-file progress.
    Calls `postgres_sync_callback(current_count, total_entries)` every
    `commit_every` records so callers can report sync progress.
    Calls `post_commit_callback(count, total_entries)` after every commit
    so callers can checkpoint state to disk (intra-file crash recovery).

    Each record is tagged with `job_id` for partitioning (separation between
    extraction jobs). `database_tag` is stored separately for human-readable
    display/management.

    If `skip_count` > 0, the first `skip_count` non-directory entries are
    skipped — used for intra-file resume after a crash.

    Returns the number of records inserted (excluding skipped entries).
    """
    count = 0
    total_entries = 0
    skipped = 0
    db = None

    def _commit_and_expunge() -> None:
        """Commit the current batch and clear the SQLAlchemy identity map.

        expunge_all() is critical for OOM prevention: without it, SQLAlchemy
        retains every inserted RawEntry in its session identity map even after
        commit, causing unbounded memory growth across 1M+ row archives.
        """
        if db:
            db.commit()
            db.expunge_all()
        if record_progress_callback:
            record_progress_callback(count, total_entries)
        if postgres_sync_callback:
            postgres_sync_callback(count, total_entries)
        if post_commit_callback:
            post_commit_callback(count, total_entries)

    try:
        if db_session_factory:
            db = db_session_factory()

        if HAS_SCDATATOOLS:
            with P4KFile(filepath) as p4k:
                total_entries = len([m for m in p4k.filelist if not m.is_dir()])
                for member in p4k.filelist:
                    if member.is_dir():
                        continue

                    # Skip already-processed entries on intra-file resume
                    if skipped < skip_count:
                        skipped += 1
                        continue

                    if db:
                        db_entry = RawEntry(
                            job_id=job_id,
                            file_path=member.filename,
                            compressed_size=member.compress_size,
                            file_size=member.file_size,
                            source_file=filepath.name,
                            phase_id=phase_id,
                        )
                        db.add(db_entry)
                    count += 1

                    if count % commit_every == 0:
                        try:
                            _commit_and_expunge()
                        except (MemoryError, psycopg2.OperationalError) as exc:
                            print(
                                f"⚠️  Memory/connection error at entry {count} in {filepath.name}: {exc}",
                                flush=True,
                            )
                            if db:
                                try:
                                    db.rollback()
                                except Exception:
                                    pass
                            # Re-raise so the caller can checkpoint partial progress
                            raise
                        except IntegrityError as exc:
                            # Duplicate entries on resume — rollback this batch
                            # and continue. At most commit_every entries lost.
                            print(
                                f"⚠️  Duplicate key at entry {count} in {filepath.name}: {exc}",
                                flush=True,
                            )
                            if db:
                                try:
                                    db.rollback()
                                    db.expunge_all()
                                except Exception:
                                    pass
                            # Continue — non-duplicate entries in this batch
                            # are lost, but the job survives
        else:
            # Fallback: stdlib zipfile (does not support BZIP2 method 100)
            import zipfile as _zipfile

            with _zipfile.ZipFile(filepath, "r") as zf:
                all_members = [m for m in zf.infolist() if not m.is_dir()]
                total_entries = len(all_members)
                for member in all_members:
                    # Skip already-processed entries on intra-file resume
                    if skipped < skip_count:
                        skipped += 1
                        continue

                    if db:
                        db_entry = RawEntry(
                            job_id=job_id,
                            file_path=member.filename,
                            compressed_size=member.compress_size,
                            file_size=member.file_size,
                            source_file=filepath.name,
                            phase_id=phase_id,
                        )
                        db.add(db_entry)
                    count += 1

                    if count % commit_every == 0:
                        try:
                            _commit_and_expunge()
                        except (MemoryError, psycopg2.OperationalError) as exc:
                            print(
                                f"⚠️  Memory/connection error at entry {count} in {filepath.name}: {exc}",
                                flush=True,
                            )
                            if db:
                                try:
                                    db.rollback()
                                except Exception:
                                    pass
                            raise

    finally:
        if db:
            try:
                db.commit()
                db.expunge_all()
            except Exception:
                try:
                    db.rollback()
                except Exception:
                    pass
            db.close()

    return count


# ─── Phase 2: Content Parsing ────────────────────────────────────


def _read_file_from_p4k(filepath: Path, member) -> Optional[bytes]:
    """Read and decompress a single file entry from a p4k archive using scdatatools."""
    if not HAS_SCDATATOOLS:
        return None

    try:
        with P4KFile(filepath) as p4k:
            return p4k.read(member)
    except Exception:
        return None


def parse_xml_content(filepath: Path, member) -> Optional[dict]:
    """Parse an XML file from the p4k archive and extract structured data.

    Uses ElementTree.iterparse() with elem.clear() for streaming, low-memory
    parsing instead of ET.fromstring() which loads the entire DOM into RAM.
    This is critical for large XML item definition files.
    """
    import xml.etree.ElementTree as ET

    content = _read_file_from_p4k(filepath, member)
    if content is None:
        return None

    try:
        root_tag = None
        root_attrs: Dict[str, str] = {}
        element_count = 0
        extracted: Dict[str, str] = {}

        for event, elem in ET.iterparse(
            io.BytesIO(content), events=("start", "end")
        ):
            if event == "start":
                if root_tag is None:
                    root_tag = elem.tag
                    root_attrs = dict(elem.attrib)
                    # Extract root-level attributes of interest
                    for key, value in elem.attrib.items():
                        kl = key.lower()
                        if any(
                            kw in kl
                            for kw in [
                                "name", "id", "type", "class", "manufacturer",
                                "size", "cost", "mass", "tier", "category",
                                "displayname", "description",
                            ]
                        ):
                            extracted[key] = value
                element_count += 1
            elif event == "end":
                # Collect attributes from non-root elements before clearing
                if elem.tag != root_tag:
                    for key, value in elem.attrib.items():
                        kl = key.lower()
                        if kl in (
                            "name", "displayname", "manufacturer", "size", "mass",
                            "cost", "itemtype", "componentclass", "tier", "category",
                        ):
                            extracted.setdefault(key, []).append(value)
                            if len(extracted[key]) > 50:
                                extracted[key] = extracted[key][:50]
                # Free memory: clear element and remove from tree
                elem.clear()
                while elem.getprevious() is not None:
                    try:
                        del elem.getparent()[0]
                    except Exception:
                        break

        return {
            "file_path": getattr(member, "filename", str(filepath)),
            "root_tag": root_tag or "",
            "root_attributes": root_attrs,
            "element_count": element_count,
            "content_length": len(content),
            "extracted_fields": extracted,
        }
    except ET.ParseError:
        return {
            "file_path": getattr(member, "filename", str(filepath)),
            "content_length": len(content),
            "parse_error": "not_valid_xml",
        }


def parse_socpak_content(filepath: Path, member) -> Optional[dict]:
    """Parse a .socpak (object container) file from the p4k archive."""
    content = _read_file_from_p4k(filepath, member)
    if content is None:
        return None

    try:
        socpak_zip = zipfile.ZipFile(io.BytesIO(content))
    except (zipfile.BadZipFile, Exception):
        return {
            "file_path": getattr(member, 'filename', str(filepath)),
            "content_length": len(content),
            "parse_error": "not_valid_socpak_zip",
        }

    entries = []
    for zip_member in socpak_zip.infolist():
        if zip_member.is_dir():
            continue
        entries.append({
            "file_path": zip_member.filename,
            "compressed_size": zip_member.compress_size,
            "file_size": zip_member.file_size,
        })

    object_xmls = [e for e in entries if e["file_path"].lower().endswith(".xml")]

    return {
        "file_path": getattr(member, 'filename', str(filepath)),
        "content_length": len(content),
        "inner_entries": len(entries),
        "inner_files": entries[:20],
        "object_xmls": [e["file_path"] for e in object_xmls[:20]],
    }


# ─── Database Creation ────────────────────────────────────────────


def _init_database(db_session_factory: Optional[callable] = None) -> None:
    """Initialize database tables (idempotent).

    PostgreSQL tables are created via SQLAlchemy models at startup.
    This function is kept for API compatibility but is now a no-op
    since all data is written directly to PostgreSQL.
    """
    if db_session_factory:
        db = db_session_factory()
        try:
            # Tables already exist via SQLAlchemy models
            # Just verify they're accessible
            from api.models.raw_entry import RawEntry
            from api.models.parsed_content import ParsedContent
            from api.models.oam_record import OamRecord
            db.query(RawEntry).first()
            db.query(ParsedContent).first()
            db.query(OamRecord).first()
        except Exception as e:
            print(f"   ⚠️  PostgreSQL table check warning: {e}", flush=True)
        finally:
            db.close()


# ─── Phase Status Recording ─────────────────────────────────────────────

def _record_phase_status(
    phase_name: str,
    section_file: Optional[str] = None,
    records_count: int = 0,
    status: str = "completed",
    started_at: Optional[float] = None,
    completed_at: Optional[float] = None,
    details: Optional[Dict[str, Any]] = None,
    db_session_factory: Optional[callable] = None,
    entries_list: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Record a phase status entry.

    Phase status is tracked via the job status API and phase_complete_callback.
    If entries_list is provided, the entry dict is appended to it for collection
    and later storage in the ExtractionDatabase PostgreSQL row.
    """
    import json as _json
    import time as _time

    entry: Dict[str, Any] = {
        "id": f"{phase_name}_{int((started_at or _time.time()) * 1000)}",
        "phase_name": phase_name,
        "status": status,
        "records_count": records_count,
        "started_at": started_at,
        "completed_at": completed_at,
        "section_file": section_file,
        "details": details or {},
    }
    details_str = _json.dumps(details) if details else "{}"
    print(
        f"   📊 Phase: {phase_name} | Status: {status} | "
        f"Records: {records_count} | File: {section_file or 'N/A'} | "
        f"Details: {details_str[:100]}",
        flush=True,
    )

    if entries_list is not None:
        entries_list.append(entry)


def _read_phase_status(db_path: Path = None, db_session_factory: Optional[callable] = None,
                        build_number: Optional[int] = None,
                        database_name: Optional[str] = None) -> List[Dict[str, Any]]:
    """Read phase status entries.

    Phase status is tracked via the job status API and extraction_databases
    table in PostgreSQL. Reads from the ExtractionDatabase.phase_status column.
    If build_number and database_name are provided with a db_session_factory,
    queries PostgreSQL directly. Otherwise returns empty list.
    """
    if db_session_factory and build_number is not None and database_name is not None:
        try:
            from api.models.extraction_database import ExtractionDatabase
            db = db_session_factory()
            try:
                row = db.query(ExtractionDatabase).filter(
                    ExtractionDatabase.build_number == build_number,
                    ExtractionDatabase.database_name == database_name,
                ).first()
                if row and row.phase_status:
                    return row.phase_status
            finally:
                db.close()
        except Exception as e:
            print(f"⚠️  Failed to read phase_status from PostgreSQL: {e}", flush=True)
    return []


# ─── API-Integrated Extraction (Sectioned + Cached + Streaming) ─



# ─── PostgreSQL Sync Callbacks ───────────────────────────────────────
def _sync_metadata_to_postgres(count, total, output_db_path):
    """Sync metadata summary to PostgreSQL extraction_databases table."""
    try:
        from api.models.extraction_database import ExtractionDatabase
        from api.database import SessionLocal, engine
        from sqlalchemy.orm import Session
        
        db = SessionLocal()
        try:
            db_row = db.query(ExtractionDatabase).filter(
                ExtractionDatabase.database_path == str(output_db_path)
            ).first()
            
            if not db_row:
                db_row = ExtractionDatabase(
                    database_path=str(output_db_path),
                    record_counts={"raw": count, "content": total - count if total > count else 0},
                    database_name=getattr(output_db_path, 'name', str(output_db_path)),
                    enabled=True,
                )
                db.add(db_row)
            
            db_row.record_counts = {"raw": count, "content": total - count if total > count else 0}
            db_row.extracted_at = time.time()
            db.commit()
        except Exception as e:
            print(f"⚠️  PostgreSQL metadata sync failed: {e}", flush=True)
        finally:
            db.close()
    except ImportError:
        pass


def _sync_dcb_to_postgres(dcb_records_dict, output_db_path):
    """Sync DCB records to PostgreSQL oam_records table."""
    try:
        from api.models.oam_record import OamRecord
        from api.database import SessionLocal, engine
        
        db = SessionLocal()
        try:
            if dcb_records_dict:
                sync_count = 0
                for guid, rec_dict in list(dcb_records_dict.items())[:5000]:
                    try:
                        existing = db.query(OamRecord).filter(
                            OamRecord.record_guid == guid
                        ).first()
                        if not existing:
                            oam_rec = OamRecord(
                                record_guid=guid,
                                record_type=rec_dict.get("__type", ""),
                                item_type_id=rec_dict.get("__type", ""),
                                p4k_path=rec_dict.get("__path", ""),
                                is_valid=True,
                                ingest_timestamp=time.time(),
                            )
                            db.add(oam_rec)
                            sync_count += 1
                    except Exception:
                        pass
                
                if sync_count > 0:
                    db.commit()
                    print(f"   💾 Synced {sync_count} DCB records to PostgreSQL", flush=True)
        except Exception as e:
            print(f"⚠️  PostgreSQL DCB sync failed: {e}", flush=True)
        finally:
            db.close()
    except ImportError:
        pass


def _sync_parsed_content_to_postgres(parsed_content_records, output_db_path):
    """Sync parsed content to PostgreSQL parsed_content table."""
    try:
        from api.models.parsed_content import ParsedContent
        from api.database import SessionLocal, engine
        
        db = SessionLocal()
        try:
            if parsed_content_records:
                sync_count = 0
                for rec in parsed_content_records[:2000]:
                    try:
                        existing = db.query(ParsedContent).filter(
                            ParsedContent.file_path == rec.get("file_path", "")
                        ).first()
                        if not existing:
                            db_record = ParsedContent(
                                file_path=rec.get("file_path", ""),
                                content_type=rec.get("content_type"),
                                root_tag=rec.get("root_tag"),
                                element_count=rec.get("element_count", 0),
                                content_length=rec.get("content_length", 0),
                                parse_error=rec.get("parse_error"),
                                extracted_fields=rec.get("extracted_fields"),
                            )
                            db.add(db_record)
                            sync_count += 1
                    except Exception:
                        pass
                
                if sync_count > 0:
                    db.commit()
                    print(f"   💾 Synced {sync_count} parsed content records to PostgreSQL", flush=True)
        except Exception as e:
            print(f"⚠️  PostgreSQL parsed content sync failed: {e}", flush=True)
        finally:
            db.close()
    except ImportError:
        pass



# ─── PostgreSQL Direct Write Functions ─────────────────────────────────────

def _write_raw_entries_to_postgres(
    records: list[dict],
    db_session: SessionLocal,
    job_id: str | None = None,
    phase_id: str | None = None,
) -> int:
    """Write raw file metadata entries directly to PostgreSQL.

    Each record is tagged with job_id for partitioning (separation between
    extraction jobs). database_tag is stored separately for
    human-readable display/management. phase_id identifies which
    phase/sub-phase extracted the record.
    """
    from sqlalchemy.exc import IntegrityError
    count = 0
    errors = 0
    conflicts = 0
    for rec in records:
        file_path = rec["file_path"]
        source_file = rec.get("source_file", "")
        try:
            existing = db_session.query(RawEntry).filter(
                RawEntry.file_path == file_path,
                RawEntry.source_file == source_file,
                RawEntry.job_id == job_id,
                RawEntry.phase_id == phase_id,
            ).first()
            if existing:
                conflicts += 1
                print(
                    f"   🔄 EXISTING RawEntry: file_path={file_path} "
                    f"source_file={source_file} job_id={job_id} phase_id={phase_id} "
                    f"(skipping, already in DB)",
                    flush=True,
                )
                continue
            db_entry = RawEntry(
                job_id=job_id,
                file_path=file_path,
                compressed_size=rec.get("compressed_size", 0),
                file_size=rec.get("file_size", 0),
                source_file=source_file,
                phase_id=phase_id,
            )
            db_session.add(db_entry)
            count += 1
        except IntegrityError:
            db_session.rollback()
            errors += 1
            print(
                f"   ❌ CONFLICT RawEntry: file_path={file_path} "
                f"source_file={source_file} job_id={job_id} phase_id={phase_id} "
                f"(IntegrityError on insert)",
                flush=True,
            )
            continue

    try:
        db_session.commit()
    except IntegrityError:
        db_session.rollback()
        errors += 1

    if errors > 0 or conflicts > 0:
        print(
            f"   📊 Raw entries sync: {count} inserted, {conflicts} existing skipped, "
            f"{errors} errors for phase_id={phase_id} job_id={job_id}",
            flush=True,
        )
    return count


def _write_parsed_content_to_postgres(
    records: list[dict],
    db_session: SessionLocal,
    job_id: str | None = None,
    phase_id: str | None = None,
) -> int:
    """Write parsed content directly to PostgreSQL.

    Each record is tagged with job_id for partitioning (separation between
    extraction jobs). database_tag is stored separately for
    human-readable display/management. phase_id identifies which
    phase/sub-phase extracted the record.
    """
    from sqlalchemy.exc import IntegrityError
    count = 0
    errors = 0
    conflicts = 0
    for rec in records:
        file_path = rec.get("file_path", "")
        try:
            existing = db_session.query(ParsedContent).filter(
                ParsedContent.file_path == file_path,
                ParsedContent.job_id == job_id,
                ParsedContent.phase_id == phase_id,
            ).first()
            if existing:
                conflicts += 1
                print(
                    f"   🔄 EXISTING ParsedContent: file_path={file_path} "
                    f"job_id={job_id} phase_id={phase_id} (skipping, already in DB)",
                    flush=True,
                )
                continue
            db_entry = ParsedContent(
                job_id=job_id,
                file_path=file_path,
                content_type=rec.get("content_type"),
                root_tag=rec.get("root_tag"),
                element_count=rec.get("element_count", 0),
                content_length=rec.get("content_length", 0),
                parse_error=rec.get("parse_error"),
                extracted_fields=rec.get("extracted_fields", {}),
                phase_id=phase_id,
            )
            db_session.add(db_entry)
            count += 1
        except IntegrityError:
            db_session.rollback()
            errors += 1
            print(
                f"   ❌ CONFLICT ParsedContent: file_path={file_path} "
                f"job_id={job_id} phase_id={phase_id} (IntegrityError on insert)",
                flush=True,
            )
            continue

    try:
        db_session.commit()
    except IntegrityError:
        db_session.rollback()
        errors += 1

    if errors > 0 or conflicts > 0:
        print(
            f"   📊 Parsed content sync: {count} inserted, {conflicts} existing skipped, "
            f"{errors} errors for phase_id={phase_id} job_id={job_id}",
            flush=True,
        )
    return count


def _write_dcb_records_to_postgres(
    dcb_records_dict: dict,
    db_session: SessionLocal,
    job_id: str | None = None,
    phase_id: str | None = None,
) -> int:
    """Write DCB records directly to PostgreSQL oam_records table.

    Each record is tagged with job_id for partitioning (separation between
    extraction jobs). database_tag is stored separately for
    human-readable display/management. phase_id identifies which
    phase/sub-phase extracted the record.

    Duplicate record_guid values (primary key) are skipped gracefully.
    Commits in batches of 1000 so only conflicting records are lost,
    not the entire batch.
    """
    import uuid
    from uuid import UUID as UUIDType
    from sqlalchemy.exc import IntegrityError
    count = 0
    errors = 0
    conflicts = 0
    batch_size = 1000
    batch_count = 0
    for guid, rec_dict in dcb_records_dict.items():
        try:
            record_type = rec_dict.get("__type", "")
            p4k_path = rec_dict.get("__path", "")
            record_guid_str = str(guid)

            # Try to parse as UUID for the UUID column
            try:
                guid_uuid = UUIDType(record_guid_str)
            except (ValueError, AttributeError):
                guid_uuid = None

            # Check if already exists
            existing = db_session.query(OamRecord).filter(
                OamRecord.record_guid == record_guid_str,
                OamRecord.job_id == job_id,
                OamRecord.phase_id == phase_id,
            ).first()
            if existing:
                conflicts += 1
                print(
                    f"   🔄 EXISTING OamRecord: record_guid={record_guid_str} "
                    f"p4k_path={p4k_path} job_id={job_id} phase_id={phase_id} "
                    f"(skipping, already in DB)",
                    flush=True,
                )
                continue
            db_entry = OamRecord(
                record_guid=guid_uuid if guid_uuid else record_guid_str,
                job_id=job_id,
                record_type=record_type,
                p4k_path=p4k_path,
                is_valid=True,
                phase_id=phase_id,
            )
            db_session.add(db_entry)
            count += 1
            batch_count += 1

            # Commit in batches so only conflicting records are lost,
            # not the entire batch
            if batch_count >= batch_size:
                try:
                    db_session.commit()
                except IntegrityError:
                    db_session.rollback()
                    errors += 1
                batch_count = 0
        except IntegrityError:
            # Duplicate record_guid (primary key) - rollback poisoned session
            db_session.rollback()
            errors += 1
            print(
                f"   ❌ CONFLICT OamRecord: record_guid={record_guid_str} "
                f"p4k_path={p4k_path} job_id={job_id} phase_id={phase_id} "
                f"(IntegrityError on insert)",
                flush=True,
            )
            continue

    # Final commit for remaining records
    try:
        db_session.commit()
    except IntegrityError:
        db_session.rollback()
        errors += 1

    if errors > 0 or conflicts > 0:
        print(
            f"   📊 DCB records sync: {count} inserted, {conflicts} existing skipped, "
            f"{errors} errors for phase_id={phase_id} job_id={job_id}",
            flush=True,
        )
    return count


# ─── Phase 2 Cherry-Pick Helpers ──────────────────────────────────────

def _resolve_dcb_paths_to_filter(
    db_session_factory: Optional[callable],
    job_id: Optional[str],
    content_filter: Dict[str, Any],
) -> Set[str]:
    """Resolve DCB record filters to a set of p4k paths that Phase 2 should process.

    Queries the oam_records table (populated by Phase 0) for records matching
    the content_filter criteria, then returns their p4k_path values. Phase 2
    will only parse files whose paths are in this set.

    Args:
        db_session_factory: PostgreSQL session factory
        job_id: Extraction job ID (for partitioning)
        content_filter: Filter dict with keys:
            - record_types: list of DCB record_type values (e.g. ["ItemTypeDefinition"])
            - item_type_ids: list of SItemDefinition.Type integer values
            - subtype_ids: list of SItemDefinition.SubType integer values
            - path_patterns: list of glob-style path patterns (e.g. ["*/Items/*"])

    Returns:
        Set of p4k_path strings to include in Phase 2 parsing.
        Empty set means no DCB-based filtering (path_patterns only).
    """
    if not db_session_factory:
        return set()

    paths: Set[str] = set()

    # Build query conditions from filter criteria
    conditions = []
    params: Dict[str, Any] = {}

    record_types = content_filter.get("record_types", [])
    item_type_ids = content_filter.get("item_type_ids", [])
    subtype_ids = content_filter.get("subtype_ids", [])

    if record_types:
        conditions.append("record_type = ANY(:record_types)")
        params["record_types"] = record_types
    if item_type_ids:
        conditions.append("item_type_id = ANY(:item_type_ids)")
        params["item_type_ids"] = item_type_ids
    if subtype_ids:
        conditions.append("subtype_id = ANY(:subtype_ids)")
        params["subtype_ids"] = subtype_ids

    if not conditions:
        return paths  # No DCB-based filtering

    where_clause = " AND ".join(conditions)
    if job_id:
        where_clause += " AND job_id = :job_id"
        params["job_id"] = job_id

    try:
        db = db_session_factory()
        try:
            from sqlalchemy import text
            query = text(f"SELECT DISTINCT p4k_path FROM oam_records WHERE {where_clause} AND p4k_path IS NOT NULL")
            result = db.execute(query, params).fetchall()
            for row in result:
                if row[0]:
                    paths.add(row[0])
        finally:
            db.close()
    except Exception as exc:
        print(f"⚠️  DCB path resolution failed: {exc}", flush=True)

    return paths


def _path_matches_filter(
    file_path: str,
    content_filter: Dict[str, Any],
    dcb_paths: Set[str],
) -> bool:
    """Check if a file path matches the Phase 2 content filter.

    A file passes if:
    1. Its path is in the DCB-resolved path set (if DCB filtering was configured), OR
    2. Its path matches any of the path_patterns glob patterns

    If neither DCB filtering nor path_patterns are configured, all files pass.

    Args:
        file_path: The file path from the p4k archive (e.g. "Data/Items/Weapons/AEGS_Gladius.xml")
        content_filter: Filter dict (may contain "path_patterns")
        dcb_paths: Pre-resolved set of p4k paths from DCB filtering

    Returns:
        True if the file should be processed in Phase 2.
    """
    path_patterns = content_filter.get("path_patterns", [])
    has_dcb_filter = bool(dcb_paths)
    has_pattern_filter = bool(path_patterns)

    # No filters configured → process everything
    if not has_dcb_filter and not has_pattern_filter:
        return True

    # DCB path match
    if has_dcb_filter and file_path in dcb_paths:
        return True

    # Path pattern match (glob-style)
    if has_pattern_filter:
        import fnmatch
        lower_path = file_path.lower()
        for pattern in path_patterns:
            if fnmatch.fnmatch(lower_path, pattern.lower()):
                return True

    return False


def run_extraction_pipeline(
    input_folder: Path,
    output_db_path: Path,
    overwrite: bool = False,
    max_files: int = 0,
    max_records: int = 0,
    parse_content: bool = True,
    max_content_files: int = 500,
    state_dir: Optional[Path] = None,
    section_yield_sleep: float = 0.05,
    commit_every: int = 10000,
    pause_at_transition: bool = False,
    pause_check_callback: Optional[callable] = None,
    progress_callback: Optional[callable] = None,
    postgres_sync_callback: Optional[callable] = None,
    parse_dcb: bool = True,
    dcb_sync_callback: Optional[callable] = None,
    phase_complete_callback: Optional[callable] = None,
    db_session_factory: Optional[callable] = None,  # PostgreSQL session factory
    job_id: Optional[str] = None,  # Job ID for extraction partitioning
    phase_config: Optional[Dict[str, bool]] = None,  # Which phases to run: {"phase_0_dcb": true, "phase_1_metadata": true, "phase_2_content": false}
    completed_phases: Optional[list] = None,  # Phases already completed in a previous run
    content_filter: Optional[Dict[str, Any]] = None,  # Phase 2 cherry-pick filter: {"path_patterns": [...], "record_types": [...], "item_type_ids": [...], "subtype_ids": [...]}
    validate_correct: Optional[Dict[str, bool]] = None,  # {phase: True} means phase was already completed, do validate/correct instead of full re-extraction
) -> Dict[str, str]:
    """Run the full OAMv2 extraction pipeline with sectioned processing, caching, and streaming.

    Phase 0: Parse Game2.dcb from within Data.p4k — extracts GUID-keyed DataCore
    records (identifiers + path fields) BEFORE Data.p4k resolution, mirroring
    the Star Citizen client load order (CDataCoreLoader::InitializeBinary).

    Phase 1: File metadata for ALL entries in .p4k archives — streamed directly
    into SQLite with no intermediate list (OOM-safe).

    Phase 2: Content parsing for XML/socpak files (optional).

    PHASE CONFIGURATION:
    - phase_config controls which phases run. If omitted, defaults to phase_0_dcb + phase_1_metadata.
    - Phase ordering is enforced: phase_2_content requires phase_0_dcb AND phase_1_metadata.
    - phase_2_content cannot run without phase_0_dcb and phase_1_metadata first.

    SECTIONED PROCESSING:
    - Each .p4k file is processed as an individual section
    - Commit to SQLite after every `commit_every` records (crash-safe)
    - Small sleep between sections balances system load
    - Memory stays bounded regardless of archive size

    CACHING / RESUME:
    - State JSON file tracks which p4k files have been fully processed
    - State JSON also tracks which phases have been completed
    - On crash/restart, extraction skips already-processed files
    - On crash/restart, extraction skips already-completed phases
    - Use `state_dir` to specify where state JSON is stored

    Args:
        input_folder: Path containing .p4k files to extract
        output_db_path: Base path for output databases
        overwrite: Whether to overwrite existing databases
        max_files: Maximum .p4k files to process (0 = unlimited)
        max_records: Maximum metadata records to keep (0 = unlimited)
        parse_content: Whether to parse XML/socpak content (Phase 2)
        max_content_files: Maximum content files to parse (0 = unlimited)
        state_dir: Directory for caching state (default: next to output_db)
        section_yield_sleep: Seconds to sleep between sections (load balancing)
        commit_every: Commit to SQLite every N records
        pause_at_transition: Whether to pause at each phase transition
        pause_check_callback: Callback to check if pause was requested
        progress_callback: Callback to report progress
        postgres_sync_callback: Callback to sync extracted data to PostgreSQL
        parse_dcb: Whether to parse Game2.dcb from within Data.p4k (Phase 0)
        dcb_sync_callback: Callback to sync DCB records to PostgreSQL
        phase_complete_callback: Callback to report phase completion to backend
        db_session_factory: Optional[callable] = None,  # PostgreSQL session factory
        job_id: Optional[str] = None,  # Job ID for extraction partitioning
        phase_config: Optional[Dict[str, bool]] = None — which phases to run (default: phase_0_dcb + phase_1_metadata)
        completed_phases: Optional[list] = None — phases already completed (for restart/resume)

    Returns:
        Dict with status, counts, and database paths
    """
    import sqlite3
    import os

    # ── Phase configuration validation and defaults ──
    DEFAULT_PHASE_CONFIG = {
        "phase_0_dcb": True,
        "phase_1_metadata": True,
        "phase_2_content": False,
    }
    phase_config = phase_config if phase_config is not None else dict(DEFAULT_PHASE_CONFIG)

    # Validate ordering: phase_2_content requires phase_0_dcb AND phase_1_metadata
    if phase_config.get("phase_2_content", False):
        if not phase_config.get("phase_0_dcb", False):
            raise ValueError("phase_2_content requires phase_0_dcb to be enabled")
        if not phase_config.get("phase_1_metadata", False):
            raise ValueError("phase_2_content requires phase_1_metadata to be enabled")

    # Determine which phases are enabled
    phase_0_enabled = phase_config.get("phase_0_dcb", False)
    phase_1_enabled = phase_config.get("phase_1_metadata", False)
    phase_2_enabled = phase_config.get("phase_2_content", False)

    # Build set of already-completed phases (cache + passed-in)
    completed_phases: Set[str] = set(completed_phases or [])

    # Validate/correct phases: phases already completed but re-requested for validation
    validate_correct_map: Dict[str, bool] = validate_correct or {}

    # ── Step 1: Discover .p4k files
    all_p4k_files = sorted(input_folder.rglob("*.p4k"))

    if max_files > 0:
        p4k_files = all_p4k_files[:max_files]
    else:
        p4k_files = all_p4k_files

    if not p4k_files:
        return {"status": "no_files", "message": f"No .p4k files found in {input_folder}"}

    # ② Setup state file for caching/resume
    if state_dir is None:
        state_dir = output_db_path.parent
    state_path = state_dir / f"{output_db_path.stem}_extraction_state.json"
    state = _load_state(state_path)

    # Build set of already-processed file paths (cache)
    processed_cache: Set[str] = set()
    for fp in state.get("processed_files", {}):
        processed_cache.add(fp)

    # When overwrite=True, clear processed cache so all files are re-processed
    if overwrite:
        processed_cache.clear()
        # Also clear completed phases so Phase 0 (DCB) and other phases
        # are re-evaluated on full re-extraction
        completed_phases.clear()
        print("🔄 Overwrite mode: clearing processed file cache and completed phases for full re-extraction")

    # Filter out already-processed files (resume from cache)
    remaining_files = [
        f for f in p4k_files
        if str(f.resolve()) not in processed_cache
    ]

    skipped_count = len(p4k_files) - len(remaining_files)
    if skipped_count > 0:
        print(f"⏭️  Skipping {skipped_count} already-processed p4k files (cached)")

    # Report which phases are already complete
    if completed_phases:
        print(f"✅ Already completed phases: {', '.join(sorted(completed_phases))}")

    # Report which phases are enabled/disabled
    enabled_phases = [p for p in ["phase_0_dcb", "phase_1_metadata", "phase_2_content"] if phase_config.get(p, False)]
    print(f"📋 Enabled phases: {', '.join(enabled_phases)}")

    if not remaining_files:
        return {
            "status": "success",
            "p4k_files_scanned": len(p4k_files),
            "total_metadata_records": state.get("total_records", 0),
            "total_content_records": state.get("total_content_records", 0),
            "total_dcb_records": state.get("total_dcb_records", 0),
            "databases_created": {
                "raw_entries": "postgresql://raw_entries",
                "parsed_content": "postgresql://parsed_content",
                "oam_records": "postgresql://oam_records",
            },
            "message": f"All {len(p4k_files)} p4k files already processed (cached)",
        }

    # ── Phase status entries collection ──
    phase_status_entries: List[Dict[str, Any]] = []

    # ③ Phase 0: Parse Game2.dcb from within Data.p4k (DCB-first order per client)
    total_dcb_records = state.get("total_dcb_records", 0)
    dcb_records: Dict[str, Any] = {}
    dcb_obj = None
    phase_0_complete = "phase_0_dcb" in completed_phases

    if phase_0_enabled and parse_dcb and (not phase_0_complete or validate_correct.get("phase_0_dcb", False)):
        dcb_found = False
        for p4k_file in p4k_files:
            try:
                with P4KFile(p4k_file) as p4k:
                    for member in p4k.filelist:
                        if member.is_dir():
                            continue
                        if member.filename.lower().endswith(('game.dcb', 'game2.dcb')):
                            print(f"📦 Phase 0: Parsing {member.filename} from {p4k_file.name} ({member.file_size:,} bytes uncompressed)")
                            dcb_content = p4k.read(member)
                            dcb_obj = DataCoreBinary(dcb_content)
                            dcb_records = dcb_obj.records_by_guid
                            total_dcb_records = len(dcb_records)
                            dcb_found = True
                            print(f"   ✅ Parsed {total_dcb_records:,} DCB records")
                            print(f"🔍 DCB records count: {len(dcb_records)}, type: {type(dcb_records)}")
                            break
                    if dcb_found:
                        break
            except Exception as e:
                print(f"   ⚠️  DCB parse skipped for {p4k_file.name}: {e}")
                continue

        if not dcb_found:
            print("   ℹ️  Game2.dcb not found in any .p4k archive — skipping Phase 0")

    # Store DCB records in SQLite dcb_records table
    dcb_records_dict = {}
    if dcb_records and dcb_obj is not None:
        # Convert RecordV8 objects to dicts for storage
        # Use direct attribute access (rec.id, rec.type, rec.properties.__path)
        # instead of record_to_dict() which recursively converts all nested
        # properties - much faster for 100k+ records
        dcb_records_dict = {}
        for guid, rec in dcb_records.items():
            try:
                rec_id = str(getattr(rec, 'id', guid))
                rec_type = str(getattr(rec, 'type', ''))
                properties = getattr(rec, 'properties', {}) or {}
                rec_path = str(properties.get('__path', '')) if isinstance(properties, dict) else ''
                dcb_records_dict[rec_id] = {
                    '__id': rec_id,
                    '__type': rec_type,
                    '__path': rec_path,
                }
            except Exception:
                dcb_records_dict[str(guid)] = {
                    '__id': str(guid),
                    '__type': '',
                    '__path': '',
                }
            if len(dcb_records_dict) % 20000 == 0:
                print(f"🔍 DCB dict conversion: {len(dcb_records_dict)}/{len(dcb_records)} records converted")

        # Write DCB records directly to PostgreSQL oam_records table
        if db_session_factory:
            db = db_session_factory()
            try:
                count = _write_dcb_records_to_postgres(dcb_records_dict, db, job_id=job_id, phase_id="phase_0_dcb")
                print(f"   💾 Stored {count:,} DCB records in PostgreSQL oam_records")
            except Exception as exc:
                print(f"   ⚠️  Failed to store DCB records in PostgreSQL: {exc}", flush=True)
            finally:
                db.close()
        else:
            print(f"   ⚠️  No PostgreSQL session factory - DCB records not synced")

    # ④ Create PostgreSQL session factory for direct writes (no SQLite intermediate)
    if not db_session_factory:
        print("   ⚠️  No PostgreSQL session factory - data will not be written to PostgreSQL")
    else:
        print(f"   💾 Writing directly to PostgreSQL via session factory")

    # ── Get job_id for tagging rows ──
    # Use the caller-supplied job_id if provided (e.g., from game_agent.py);
    # otherwise fall back to looking it up from the ExtractionDatabase row
    # (which only exists after a prior registration).
    if job_id is None and db_session_factory:
        db_q = db_session_factory()
        try:
            db_row = db_q.query(ExtractionDatabase).filter(
                ExtractionDatabase.database_name == Path(output_db_path).name
            ).first()
            if db_row:
                job_id = db_row.job_id
                print(f"   📋 Job ID: {job_id}")
        finally:
            db_q.close()
    elif job_id is not None:
        print(f"   📋 Job ID: {job_id}")

    # ── Phase 0 Complete ──
    completed_phases.add("phase_0_dcb")
    phase_status_entries.append({
        "id": f"phase_0_dcb_{int(time.time() * 1000)}",
        "phase_name": "phase_0_dcb",
        "status": "completed",
        "records_count": total_dcb_records,
        "started_at": None,
        "completed_at": time.time(),
        "section_file": None,
        "details": {
            "phase": "phase_0_dcb",
            "phase_name": "DCB Parsing",
            "description": "Game2.dcb metadata extraction",
            "records_count": total_dcb_records,
        },
    })
    if phase_complete_callback:
        try:
            phase_complete_callback(
                phase="phase_0_dcb",
                status="completed",
                progress=10.0,
                records_count=total_dcb_records,
                completed_phases=list(completed_phases),
                details={
                    "phase": "phase_0_dcb",
                    "phase_name": "DCB Parsing",
                    "description": "Game2.dcb metadata extraction",
                    "records_count": total_dcb_records,
                },
            )
        except Exception as cb_exc:
            print(f"⚠️  Phase 0 callback failed: {cb_exc}", flush=True)

    state["completed_phases"] = list(completed_phases)
    _save_state(state_path, state)

    # ⑤ Process each p4k file as a section
    total_metadata = state.get("total_records", 0)
    total_content = state.get("total_content_records", 0)
    files_processed_this_run = 0

    for p4k_file in remaining_files:
        # Cap total records
        if max_records > 0 and total_metadata >= max_records:
            break

        try:
            # Intra-file progress callback — shared by both code paths
            files_total_entries = 0

            def record_progress(current_count: int, total_entries: int) -> None:
                nonlocal files_total_entries
                if total_entries > 0 and files_total_entries == 0:
                    files_total_entries = total_entries
                # Overall progress: completed files + current file fraction
                if files_total_entries > 0:
                    file_frac = current_count / files_total_entries
                else:
                    file_frac = 0.0
                overall_pct = (
                    (files_processed_this_run + file_frac)
                    / len(remaining_files)
                    * 100
                ) if remaining_files else 100
                # Log to container stdout so progress is visible in docker logs
                print(
                    f"📦 Processing {p4k_file.name}: {current_count}/{files_total_entries} entries "
                    f"({overall_pct:.1f}% overall)",
                    flush=True,
                )
                if progress_callback:
                    progress_callback(round(overall_pct, 1), str(p4k_file.name))

            # ── Phase 1: File Metadata Extraction ──
            if phase_1_enabled and ("phase_1_metadata" not in completed_phases or validate_correct_map.get("phase_1_metadata", False)):
                # Compute file key for state tracking (intra-file resume)
                file_key = str(p4k_file.resolve())
                file_state = state.get("processed_files", {}).get(file_key, {})
                skip_count = file_state.get("entries_processed", 0) or 0

                def post_commit_checkpoint(current_count: int, total_entries: int) -> None:
                    """Save intra-file progress to state at each commit boundary."""
                    state.setdefault("processed_files", {})[file_key] = {
                        "processed_at": time.time(),
                        "entries_processed": current_count,
                        "total_entries": total_entries,
                    }
                    state["total_records"] = total_metadata
                    _save_state(state_path, state)

                # Stream metadata directly into SQLite with intra-file progress
                files_start = total_metadata
                inserted = parse_p4k_archive_streaming(
                    p4k_file,
                    db_session_factory=db_session_factory,
                    commit_every=commit_every,
                    record_progress_callback=record_progress,
                    post_commit_callback=post_commit_checkpoint,
                    job_id=job_id,
                    skip_count=skip_count,
                    phase_id="phase_1_metadata",
                )
                total_metadata += inserted

                # Record Phase 1 status (file metadata extraction complete)
                _record_phase_status(
                    phase_name="phase_1_metadata",
                    section_file=str(p4k_file.name),
                    records_count=inserted,
                    status="completed",
                    entries_list=phase_status_entries,
                    details={
                        "p4k_file": str(p4k_file),
                        "phase": "file_metadata_extraction",
                        "records_inserted": inserted,
                    },
                )
                # Phase 1 completion is reported after the loop (all files processed),
                # not per-file inside the loop

            # ── Phase 2: Content Parsing ──
            if phase_2_enabled and ("phase_2_content" not in completed_phases or validate_correct_map.get("phase_2_content", False)):
                # Requires Phase 0 (DCB) to be completed first.
                # Phase 1 metadata extraction runs in parallel per-file;
                # Phase 1 completion is reported after the loop.
                phase_0_done = "phase_0_dcb" in completed_phases or validate_correct_map.get("phase_0_dcb", False)
                if not phase_0_done:
                    print(
                        f"   ⚠️  Phase 2 content parsing skipped for {p4k_file.name}: "
                        f"Phase 0 (DCB) not yet completed",
                        flush=True,
                    )
                else:
                    content_count = 0
                    sub_phase_counts: Dict[str, int] = {}

                    # ── Cherry-pick: resolve DCB paths for content filter and sub-phases ──
                    dcb_filter_paths: Set[str] = set()
                    sub_phase_paths: Dict[str, Set[str]] = {}
                    if content_filter and db_session_factory:
                        # Global content filter paths
                        if not hasattr(run_extraction_pipeline, "_dcb_filter_paths"):
                            run_extraction_pipeline._dcb_filter_paths = (
                                _resolve_dcb_paths_to_filter(
                                    db_session_factory,
                                    job_id,
                                    content_filter,
                                )
                            )
                            dcb_filter_paths = run_extraction_pipeline._dcb_filter_paths
                            if dcb_filter_paths:
                                print(
                                    f"   🔍 Phase 2 cherry-pick: {len(dcb_filter_paths)} "
                                    f"DCB paths matched global content filter",
                                    flush=True,
                                )

                        # Per-sub-phase DCB paths
                        sub_phases = content_filter.get("sub_phases", []) or []
                        for sp in sub_phases:
                            if not sp.get("enabled", True):
                                continue
                            sp_name = sp.get("name", "unnamed")
                            sp_paths = _resolve_dcb_paths_to_filter(
                                db_session_factory,
                                job_id,
                                {
                                    "record_types": sp.get("record_types", []),
                                    "item_type_ids": sp.get("item_type_ids", []),
                                    "subtype_ids": sp.get("subtype_ids", []),
                                },
                            )
                            sub_phase_paths[sp_name] = sp_paths
                            if sp_paths:
                                print(
                                    f"   🔍 Phase 2 sub-phase '{sp_name}': {len(sp_paths)} "
                                    f"DCB paths matched",
                                    flush=True,
                                )

                    with P4KFile(p4k_file) as p4k:
                        for member in p4k.filelist:
                            if content_count >= max_content_files:
                                break
                            if member.is_dir():
                                continue

                            fp = member.filename.lower()

                            # ── Determine which sub-phases this file matches ──
                            matching_sub_phases: list[str] = []
                            if content_filter:
                                sub_phases = content_filter.get("sub_phases", []) or []
                                if sub_phases:
                                    # File must match at least one sub-phase to be parsed
                                    for sp in sub_phases:
                                        if not sp.get("enabled", True):
                                            continue
                                        sp_name = sp.get("name", "unnamed")
                                        if _path_matches_filter(
                                            fp,
                                            sp,
                                            sub_phase_paths.get(sp_name, set()),
                                        ):
                                            matching_sub_phases.append(sp_name)

                                    if not matching_sub_phases:
                                        # Also check global filter if no sub-phases matched
                                        if not _path_matches_filter(
                                            fp,
                                            content_filter,
                                            dcb_filter_paths,
                                        ):
                                            continue
                                else:
                                    # No sub-phases defined, use global filter
                                    if not _path_matches_filter(
                                        fp,
                                        content_filter,
                                        dcb_filter_paths,
                                    ):
                                        continue

                            if fp.endswith(".xml"):
                                try:
                                    parsed = parse_xml_content(p4k_file, member)
                                except Exception as exc:
                                    print(
                                        f"   ⚠️  Phase 2 XML parse error for {member.filename}: {exc}",
                                        flush=True,
                                    )
                                    parsed = None
                                if parsed and db_session_factory:
                                    # Store once per matching sub-phase
                                    phases_to_store = matching_sub_phases or ["phase_2_content"]
                                    for sp_name in phases_to_store:
                                        try:
                                            db = db_session_factory()
                                            db_entry = ParsedContent(
                                                file_path=parsed.get("file_path", ""),
                                                content_type=parsed.get("content_type", "unknown"),
                                                root_tag=parsed.get("root_tag", ""),
                                                element_count=parsed.get("element_count", 0),
                                                content_length=parsed.get("content_length", 0),
                                                parse_error=parsed.get("parse_error", None),
                                                extracted_fields={
                                                    **parsed.get("extracted_fields", {}),
                                                    "_sub_phase": sp_name,
                                                },
                                                phase_id=sp_name,
                                            )
                                            db.add(db_entry)
                                            db.commit()
                                            db.close()
                                        except Exception:
                                            pass
                                    content_count += 1
                                    for sp_name in phases_to_store:
                                        sub_phase_counts[sp_name] = (
                                            sub_phase_counts.get(sp_name, 0) + 1
                                        )
                            elif fp.endswith(".socpak"):
                                try:
                                    parsed = parse_socpak_content(p4k_file, member)
                                except Exception as exc:
                                    print(
                                        f"   ⚠️  Phase 2 SocPak parse error for {member.filename}: {exc}",
                                        flush=True,
                                    )
                                    parsed = None
                                if parsed and db_session_factory:
                                    phases_to_store = matching_sub_phases or ["phase_2_content"]
                                    for sp_name in phases_to_store:
                                        try:
                                            db = db_session_factory()
                                            db_entry = ParsedContent(
                                                file_path=parsed.get("file_path", ""),
                                                content_type=parsed.get("content_type", "unknown"),
                                                root_tag=parsed.get("root_tag", ""),
                                                element_count=parsed.get("element_count", 0),
                                                content_length=parsed.get("content_length", 0),
                                                parse_error=parsed.get("parse_error", None),
                                                extracted_fields={
                                                    **parsed.get("extracted_fields", {}),
                                                    "_sub_phase": sp_name,
                                                },
                                                phase_id=sp_name,
                                            )
                                            db.add(db_entry)
                                            db.commit()
                                            db.close()
                                        except Exception:
                                            pass
                                    content_count += 1
                                    for sp_name in phases_to_store:
                                        sub_phase_counts[sp_name] = (
                                            sub_phase_counts.get(sp_name, 0) + 1
                                        )

                    total_content += content_count
                    if sub_phase_counts:
                        counts_str = ", ".join(
                            f"{k}={v}" for k, v in sub_phase_counts.items()
                        )
                        print(
                            f"   📊 Phase 2 sub-phase counts for {p4k_file.name}: {counts_str}",
                            flush=True,
                        )

                    # Record Phase 2 status (content parsing complete)
                    _record_phase_status(
                        phase_name="phase_2_content",
                        section_file=str(p4k_file.name),
                        records_count=content_count,
                        status="completed",
                        entries_list=phase_status_entries,
                        details={
                            "p4k_file": str(p4k_file),
                            "phase": "content_parsing",
                            "content_files_parsed": content_count,
                        },
                    )
            elif not phase_2_enabled:
                # Phase 2 not enabled - run Phase 1 metadata-only parsing
                if phase_1_enabled and "phase_1_metadata" not in completed_phases:
                    # Compute file key for state tracking (intra-file resume)
                    file_key = str(p4k_file.resolve())
                    file_state = state.get("processed_files", {}).get(file_key, {})
                    skip_count = file_state.get("entries_processed", 0) or 0

                    def post_commit_checkpoint(current_count: int, total_entries: int) -> None:
                        """Save intra-file progress to state at each commit boundary."""
                        state.setdefault("processed_files", {})[file_key] = {
                            "processed_at": time.time(),
                            "entries_processed": current_count,
                            "total_entries": total_entries,
                        }
                        state["total_records"] = total_metadata
                        _save_state(state_path, state)

                    inserted = parse_p4k_archive_streaming(
                        p4k_file,
                        db_session_factory=db_session_factory,
                        commit_every=commit_every,
                        record_progress_callback=record_progress,
                        post_commit_callback=post_commit_checkpoint,
                        job_id=job_id,
                        skip_count=skip_count,
                        phase_id="phase_1_metadata",
                    )
                    total_metadata += inserted

                    # Record Phase 1 status (file metadata extraction complete, no content parsing)
                    _record_phase_status(
                        phase_name="phase_1_metadata",
                        section_file=str(p4k_file.name),
                        records_count=inserted,
                        status="completed",
                        entries_list=phase_status_entries,
                        details={
                            "p4k_file": str(p4k_file),
                            "phase": "file_metadata_extraction",
                            "records_inserted": inserted,
                            "content_parsing_skipped": True,
                        },
                    )

            # Commit after each section (file) — crash-safe boundary

            # Sync extracted data to PostgreSQL as it runs
            if postgres_sync_callback:
                try:
                    postgres_sync_callback(inserted if 'inserted' in locals() else 0, 0)
                except Exception as sync_exc:
                    print(f"⚠️  PostgreSQL sync failed for {p4k_file.name}: {sync_exc}", flush=True)

            # Update state cache
            file_key = str(p4k_file.resolve())
            state["processed_files"][file_key] = {
                "processed_at": time.time(),
            }
            state["total_records"] = total_metadata
            state["total_content_records"] = total_content
            _save_state(state_path, state)

            files_processed_this_run += 1

            # Pause-at-transition check (if enabled)
            if pause_at_transition:
                should_pause = pause_check_callback() if pause_check_callback else False
                if should_pause:
                    pause_file = Path(state_dir) / ".pause_extraction"
                    pause_file.touch()
                    print(
                        "⏸️  Pause requested at section boundary — awaiting resume",
                        flush=True,
                    )
                    # Wait for resume file to be removed
                    while pause_file.exists():
                        time.sleep(1.0)
                    print("▶️  Resumed extraction", flush=True)

            # Yield between sections to balance system load
            if section_yield_sleep > 0:
                time.sleep(section_yield_sleep)

            # Report progress after each section
            if progress_callback:
                progress = (files_processed_this_run / len(remaining_files)) * 100 if remaining_files else 100
                progress_callback(progress, str(p4k_file.name))

        except Exception as exc:
            print(f"⚠️  Error processing {p4k_file}: {exc}")
            # Record error phase status
            try:
                _record_phase_status(
                    phase_name="phase_error",
                    section_file=str(p4k_file.name),
                    records_count=0,
                    status="error",
                    entries_list=phase_status_entries,
                    details={
                        "p4k_file": str(p4k_file),
                        "error": str(exc),
                    },
                )
            except Exception:
                pass
            file_key = str(p4k_file.resolve())
            state["processed_files"][file_key] = {
                "processed_at": time.time(),
                "error": str(exc),
            }
            state["total_records"] = total_metadata
            state["total_content_records"] = total_content
            _save_state(state_path, state)
            continue


    # ── Phase 1 & 2 Complete ──
    # Phase 1 (metadata) and Phase 2 (content) complete together after all p4k files processed
    if "phase_1_metadata" not in completed_phases:
        completed_phases.add("phase_1_metadata")
        phase_status_entries.append({
            "id": f"phase_1_metadata_{int(time.time() * 1000)}",
            "phase_name": "phase_1_metadata",
            "status": "completed",
            "records_count": total_metadata,
            "started_at": None,
            "completed_at": time.time(),
            "section_file": None,
            "details": {
                "phase": "phase_1_metadata",
                "phase_name": "File Metadata Extraction",
                "description": "All p4k file metadata extracted",
                "records_count": total_metadata,
                "files_processed": files_processed_this_run,
            },
        })
        if phase_complete_callback:
            try:
                phase_complete_callback(
                    phase="phase_1_metadata",
                    status="completed",
                    progress=60.0,
                    records_count=total_metadata,
                    completed_phases=list(completed_phases),
                    details={
                        "phase": "phase_1_metadata",
                        "phase_name": "File Metadata Extraction",
                        "description": "All p4k file metadata extracted",
                        "records_count": total_metadata,
                        "files_processed": files_processed_this_run,
                    },
                )
            except Exception as cb_exc:
                print(f"⚠️  Phase 1 callback failed: {cb_exc}", flush=True)

    if phase_2_enabled and "phase_2_content" not in completed_phases:
        completed_phases.add("phase_2_content")
        phase_status_entries.append({
            "id": f"phase_2_content_{int(time.time() * 1000)}",
            "phase_name": "phase_2_content",
            "status": "completed",
            "records_count": total_content,
            "started_at": None,
            "completed_at": time.time(),
            "section_file": None,
            "details": {
                "phase": "phase_2_content",
                "phase_name": "Content Parsing",
                "description": "XML/socpak content parsing complete",
                "records_count": total_content,
            },
        })
        if phase_complete_callback:
            try:
                phase_complete_callback(
                    phase="phase_2_content",
                    status="completed",
                    progress=90.0,
                    records_count=total_content,
                    completed_phases=list(completed_phases),
                    details={
                        "phase": "phase_2_content",
                        "phase_name": "Content Parsing",
                        "description": "XML/socpak content parsing complete",
                        "records_count": total_content,
                    },
                )
            except Exception as cb_exc:
                print(f"⚠️  Phase 2 callback failed: {cb_exc}", flush=True)

    state["completed_phases"] = list(completed_phases)
    _save_state(state_path, state)

    return {
        "status": "success",
        "p4k_files_scanned": files_processed_this_run,
        "p4k_files_skipped": skipped_count,
        "total_metadata_records": total_metadata,
        "total_content_records": total_content,
        "total_dcb_records": total_dcb_records,
        "completed_phases": list(completed_phases),
        "databases_created": {
            "raw_entries": "postgresql://raw_entries",
            "parsed_content": "postgresql://parsed_content",
            "oam_records": "postgresql://oam_records",
        },
        "phase_status": phase_status_entries,
        "message": (
            f"Processed {files_processed_this_run} p4k files "
            f"({skipped_count} cached), {total_metadata:,} metadata records, "
            f"{total_content:,} content records, "
            f"{total_dcb_records:,} DCB records, "
            f"{len(phase_status_entries)} phase status entries recorded"
        ),
    }


# ─── CLI Entrypoint ──────────────────────────────────────────────


def main_cli() -> None:
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="Extract Data.p4k files for sc-oam-app")
    parser.add_argument("input_folder", type=Path, help="Folder containing .p4k files")
    parser.add_argument("output_db", type=Path, help="Base path for output database")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing database")
    parser.add_argument("--max-files", type=int, default=0, help="Max .p4k files (0=unlimited)")
    parser.add_argument("--max-records", type=int, default=0, help="Max records (0=unlimited)")
    parser.add_argument("--no-content", action="store_true", help="Skip Phase 2 content parsing")
    parser.add_argument("--max-content", type=int, default=500, help="Max content files to parse")
    parser.add_argument("--state-dir", type=Path, default=None, help="State cache directory")
    parser.add_argument("--pause-at-transition", action="store_true", default=False, help="Pause at each phase transition point (section boundary) awaiting resume signal")

    args = parser.parse_args()

    if not args.input_folder.exists():
        print(f"Error: Input folder does not exist: {args.input_folder}")
        sys.exit(1)

    result = run_extraction_pipeline(
        args.input_folder,
        args.output_db,
        overwrite=args.overwrite,
        max_files=args.max_files,
        max_records=args.max_records,
        parse_content=not args.no_content,
        max_content_files=args.max_content,
        state_dir=args.state_dir,
        pause_at_transition=args.pause_at_transition,
    )

    if result["status"] == "success":
        print("✅ Extraction complete!")
        print(f"  • .p4k files scanned: {result['p4k_files_scanned']}")
        print(f"  • .p4k files skipped (cached): {result.get('p4k_files_skipped', 0)}")
        print(f"  • Metadata records: {result['total_metadata_records']:,}")
        print(f"  • Content records: {result['total_content_records']:,}")
        print(f"  • Databases: {list(result['databases_created'].values())}")
    else:
        print(f"❌ Extraction failed: {result.get('message', 'unknown error')}")
        sys.exit(1)


# ─── Pause-at-Transition Support ────────────────────────────────────────
def _check_pause_signal(state_dir: Path) -> bool:
    """Check if a pause has been requested.

    Returns True if extraction should continue, False if paused.
    Checks for a pause flag file in the state directory.
    If a pause is detected, waits until the flag file is removed (resume signal).
    """
    pause_file = state_dir / ".pause_extraction"
    if pause_file.exists():
        # Wait for the pause file to be removed (resume signal)
        print("⏸️  Pause requested — awaiting resume signal")
        while pause_file.exists():
            import time
            time.sleep(1.0)
        print("▶️  Resumed extraction")
        return True  # Resumed
    return True  # No pause requested, continue


def _wait_for_resume_signal(state_dir: Path, check_interval: float = 5.0, timeout: Optional[float] = None) -> None:
    """Wait for a resume signal to continue extraction.

    Checks for the pause flag file every `check_interval` seconds.
    If `timeout` is set, raises an error if not resumed within that time.
    """
    pause_file = state_dir / ".pause_extraction"
    elapsed = 0.0
    while pause_file.exists():
        import time
        time.sleep(check_interval)
        elapsed += check_interval
        if timeout is not None and elapsed >= timeout:
            raise TimeoutError(
                f"Extraction pause timed out after {timeout:.1f}s. "
                f"Remove the .pause_extraction file to resume."
            )


if __name__ == "__main__":
    main_cli()
