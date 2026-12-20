"""History of the local instance: every anonymization it ran, kept for review and audit.

On only where ANON_HISTORY_DIR is set; the local image (anonshield/anon:web) sets it to
/data/history. The hosted site leaves it unset, so there nothing about a job outlives
its download.

Each run records when it ran, the file name, size and SHA-256 of the input, the
settings, how many values of each type were replaced, how long it took, which key made
the pseudonyms (a fingerprint, never the key) and the SHA-256 of the output. The output
itself is kept, with the date and time in its name, to download again later. The input
is never kept.
"""
import csv
import hashlib
import io
import json
import logging
import os
import shutil
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

logger = logging.getLogger(__name__)

STATUSES = ("done", "error", "cancelled")

_COLUMNS = (
    "id", "started_at", "finished_at", "status", "error", "filename", "ext", "input_bytes",
    "input_sha256", "output_name", "output_file", "output_bytes", "output_sha256", "strategy",
    "lang", "model", "key_source", "key_fingerprint", "settings_json", "entity_count",
    "entity_counts_json", "files_processed", "files_skipped", "ms",
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS run (
    id TEXT PRIMARY KEY,
    started_at REAL NOT NULL,
    finished_at REAL NOT NULL,
    status TEXT NOT NULL,
    error TEXT,
    filename TEXT,
    ext TEXT,
    input_bytes INTEGER,
    input_sha256 TEXT,
    output_name TEXT,
    output_file TEXT,
    output_bytes INTEGER,
    output_sha256 TEXT,
    strategy TEXT,
    lang TEXT,
    model TEXT,
    key_source TEXT,
    key_fingerprint TEXT,
    settings_json TEXT,
    entity_count INTEGER,
    entity_counts_json TEXT,
    files_processed INTEGER,
    files_skipped INTEGER,
    ms REAL
);
CREATE INDEX IF NOT EXISTS run_started_at ON run(started_at);
"""

# What a list shows; the hashes, key fingerprint and settings stay for the detail of one run.
_LIST_COLUMNS = ("id, started_at, finished_at, status, error, filename, ext, input_bytes, "
                 "output_name, output_file, output_bytes, strategy, lang, model, key_source, "
                 "entity_count, entity_counts_json, files_processed, files_skipped, ms")

_CSV_COLUMNS = ("started_at", "finished_at", "status", "filename", "ext", "input_bytes",
                "input_sha256", "output_name", "output_bytes", "output_sha256", "strategy",
                "lang", "model", "key_source", "key_fingerprint", "entity_count",
                "entity_counts", "files_processed", "files_skipped", "ms", "error", "id")


def root() -> Path | None:
    value = os.getenv("ANON_HISTORY_DIR", "").strip()
    return Path(value) if value else None


def enabled() -> bool:
    return root() is not None


def _files_dir(base: Path) -> Path:
    return base / "files"


@contextmanager
def _db(base: Path) -> Iterator[sqlite3.Connection]:
    base.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(base / "history.db", timeout=10)
    try:
        connection.row_factory = sqlite3.Row
        # The worker writes while the API reads, from two processes.
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript(_SCHEMA)
        with connection:
            yield connection
    finally:
        connection.close()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def key_fingerprint(key: str) -> str:
    """Tells runs made with different keys apart without revealing the key."""
    return hashlib.sha256(b"anonshield-key-fingerprint\0" + key.encode()).hexdigest()[:16]


def _key_info(key: str | None, slug_length) -> tuple[str, str | None]:
    if slug_length == 0:
        return "none", None
    if key:
        return "own", key_fingerprint(key)
    instance_key = os.getenv("ANON_SECRET_KEY", "")
    return "instance", key_fingerprint(instance_key) if instance_key else None


def stamp(ts: float) -> str:
    """UTC date and time for file names: ISO 8601 with hyphens, valid on every system."""
    return time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(ts))


def output_name(filename: str | None, output: Path, ts: float) -> str:
    stem = Path(filename or "output").stem or "output"
    return f"anon_{stem}_{stamp(ts)}{output.suffix}"


def _settings(meta: dict) -> dict:
    return {
        "entities": meta.get("entities"),
        "slug_length": meta.get("slug_length"),
        "ner_score_threshold": meta.get("ner_score_threshold"),
        "ner_aggregation_strategy": meta.get("ner_aggregation_strategy"),
        "ocr_engine": meta.get("ocr_engine"),
        "anonymization_config": meta.get("anonymization_config") or None,
        "custom_patterns": meta.get("custom_patterns") or None,
        "allow_list": meta.get("allow_list") or None,
        "preserve_entities": meta.get("preserve_entities") or None,
    }


def _keep_output(base: Path, output: Path, name: str, run_id: str, ts: float) -> Path:
    folder = _files_dir(base) / time.strftime("%Y-%m", time.gmtime(ts))
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    if target.exists():
        target = folder / f"{Path(name).stem}_{run_id[:8]}{Path(name).suffix}"
    # A copy, not a hard link: a link would change with the job's file, and the
    # SHA-256 recorded for the run would stop matching what the history serves.
    shutil.copyfile(output, target)
    os.chmod(target, 0o444)
    return target


def record(job_id: str, meta: dict, *, key: str | None, started_at: float, status: str,
           result: dict | None = None, input_sha256: str | None = None,
           output: Path | None = None, ms: float | None = None, error: str | None = None) -> None:
    """Add one run. Never raises: the history must not fail the job."""
    base = root()
    if base is None:
        return
    try:
        finished_at = time.time()
        result = result or {}
        name = kept = output_bytes = output_sha256 = None
        if status == "done" and output is not None and output.is_file():
            name = output_name(meta.get("filename"), output, finished_at)
            target = _keep_output(base, output, name, job_id, finished_at)
            kept = str(target.relative_to(base))
            output_bytes = target.stat().st_size
            output_sha256 = sha256_file(target)
        source, fingerprint = _key_info(key, meta.get("slug_length"))
        counts = result.get("entity_counts")
        values = {
            "id": job_id, "started_at": started_at, "finished_at": finished_at,
            "status": status, "error": error, "filename": meta.get("filename"),
            "ext": meta.get("ext"), "input_bytes": meta.get("size"),
            "input_sha256": input_sha256, "output_name": name, "output_file": kept,
            "output_bytes": output_bytes, "output_sha256": output_sha256,
            "strategy": meta.get("strategy"), "lang": meta.get("lang"),
            "model": None if meta.get("strategy") == "regex" else meta.get("model"),
            "key_source": source, "key_fingerprint": fingerprint,
            "settings_json": json.dumps(_settings(meta), ensure_ascii=False),
            "entity_count": result.get("entity_count"),
            "entity_counts_json": json.dumps(counts) if counts else None,
            "files_processed": result.get("files_processed"),
            "files_skipped": result.get("files_skipped"), "ms": ms,
        }
        with _db(base) as connection:
            connection.execute(
                f"INSERT OR REPLACE INTO run ({', '.join(_COLUMNS)}) "  # nosec B608
                f"VALUES ({', '.join('?' * len(_COLUMNS))})",
                [values[c] for c in _COLUMNS])
    except Exception:
        logger.warning("Could not add job %s to the history", job_id, exc_info=True)


def _filters(q: str, status: str, ext: str, strategy: str) -> tuple[str, list]:
    clauses, args = [], []
    if q:
        clauses.append("filename LIKE ? ESCAPE '\\'")
        args.append("%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    for column, value in (("status", status), ("ext", ext), ("strategy", strategy)):
        if value:
            clauses.append(f"{column} = ?")
            args.append(value)
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", args


def _public(row: sqlite3.Row, base: Path) -> dict:
    run = dict(row)
    counts = run.pop("entity_counts_json", None)
    run["entity_counts"] = json.loads(counts) if counts else None
    if "settings_json" in run:
        settings = run.pop("settings_json")
        run["settings"] = json.loads(settings) if settings else None
    kept = run.pop("output_file", None)
    run["output_available"] = bool(kept) and (base / kept).is_file()
    return run


def list_runs(limit: int = 50, offset: int = 0, q: str = "", status: str = "",
              ext: str = "", strategy: str = "") -> dict:
    base = root()
    where, args = _filters(q, status, ext, strategy)
    with _db(base) as connection:
        total = connection.execute(f"SELECT COUNT(*) FROM run{where}", args).fetchone()[0]  # nosec B608
        rows = connection.execute(
            f"SELECT {_LIST_COLUMNS} FROM run{where} ORDER BY started_at DESC LIMIT ? OFFSET ?",  # nosec B608
            [*args, limit, offset]).fetchall()
        options = {
            "ext": [r[0] for r in connection.execute(
                "SELECT DISTINCT ext FROM run WHERE ext IS NOT NULL ORDER BY ext")],
            "strategy": [r[0] for r in connection.execute(
                "SELECT DISTINCT strategy FROM run WHERE strategy IS NOT NULL ORDER BY strategy")],
        }
    return {"total": total, "runs": [_public(r, base) for r in rows], "options": options}


def get_run(run_id: str) -> dict | None:
    base = root()
    with _db(base) as connection:
        row = connection.execute("SELECT * FROM run WHERE id = ?", (run_id,)).fetchone()
    return _public(row, base) if row else None


def stored_output(run_id: str) -> tuple[Path, str] | None:
    """The kept output of a run and the name it downloads as, if it is still on disk."""
    base = root()
    with _db(base) as connection:
        row = connection.execute(
            "SELECT output_file, output_name FROM run WHERE id = ?", (run_id,)).fetchone()
    if not row or not row["output_file"]:
        return None
    files = _files_dir(base).resolve()
    path = (base / row["output_file"]).resolve()
    if not path.is_relative_to(files) or not path.is_file():
        return None
    return path, row["output_name"]


def summary() -> dict:
    base = root()
    by_type: dict[str, int] = {}
    with _db(base) as connection:
        totals = dict(connection.execute(
            "SELECT COUNT(*) runs, SUM(status = 'done') done, SUM(status = 'error') errors,"
            " SUM(status = 'cancelled') cancelled, COALESCE(SUM(input_bytes), 0) input_bytes,"
            " COALESCE(SUM(entity_count), 0) entities, MIN(started_at) first_at,"
            " MAX(started_at) last_at FROM run").fetchone())
        kept = [base / k for (k,) in connection.execute(
            "SELECT output_file FROM run WHERE output_file IS NOT NULL")]
        for (counts,) in connection.execute(
                "SELECT entity_counts_json FROM run WHERE entity_counts_json IS NOT NULL"):
            for entity, n in json.loads(counts).items():
                by_type[entity] = by_type.get(entity, 0) + n
        by_ext = [dict(r) for r in connection.execute(
            "SELECT ext, COUNT(*) n, COALESCE(SUM(entity_count), 0) entities"
            " FROM run GROUP BY ext ORDER BY n DESC")]
        by_strategy = [dict(r) for r in connection.execute(
            "SELECT strategy, COUNT(*) n, COALESCE(SUM(entity_count), 0) entities"
            " FROM run GROUP BY strategy ORDER BY n DESC")]
    for column in ("done", "errors", "cancelled"):
        totals[column] = totals[column] or 0
    on_disk = [path for path in kept if path.is_file()]
    totals["kept_files"] = len(on_disk)
    totals["kept_bytes"] = sum(path.stat().st_size for path in on_disk)
    totals["by_type"] = sorted(({"entity": k, "n": v} for k, v in by_type.items()), key=lambda r: -r["n"])
    totals["by_ext"] = by_ext
    totals["by_strategy"] = by_strategy
    return totals


def export_csv() -> str:
    """Every run as one CSV row, oldest first, for a spreadsheet or an audit."""
    base = root()
    with _db(base) as connection:
        rows = connection.execute("SELECT * FROM run ORDER BY started_at").fetchall()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(_CSV_COLUMNS)
    for row in rows:
        values = dict(row)
        values["entity_counts"] = values.pop("entity_counts_json") or ""
        for field in ("started_at", "finished_at"):
            values[field] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(values[field]))
        writer.writerow([_cell(values.get(c)) for c in _CSV_COLUMNS])
    return buffer.getvalue()


def _cell(value) -> str:
    """A text cell starting with =, +, - or @ would run as a formula in a spreadsheet."""
    if value is None:
        return ""
    text = str(value)
    return "'" + text if isinstance(value, str) and text[:1] in ("=", "+", "-", "@") else text
