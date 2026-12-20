"""History of the local instance: what each run keeps, what the API answers, and that
the hosted site, without ANON_HISTORY_DIR, keeps and shows nothing."""
import csv
import hashlib
import io
import sys
import time
import uuid
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from services import history

META = {"filename": "relatorio.txt", "ext": "txt", "size": 22, "strategy": "regex", "lang": "pt",
        "model": "Davlan/xlm-roberta-base-ner-hrl", "entities": ["EMAIL_ADDRESS", "IP_ADDRESS"],
        "slug_length": 8, "ner_score_threshold": 0.5, "ner_aggregation_strategy": "simple",
        "ocr_engine": "tesseract", "anonymization_config": {}, "custom_patterns": None,
        "allow_list": None, "preserve_entities": None}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("ANON_HISTORY_DIR", str(tmp_path / "history"))
    monkeypatch.setenv("ANON_SECRET_KEY", "instance-key")
    return tmp_path / "history"


def _output(tmp_path, text="[EMAIL_ADDRESS_1a2b3c4d] [IP_ADDRESS_5e6f7a8b]", name="anon_relatorio.txt"):
    out = tmp_path / "job" / "output"
    out.mkdir(parents=True, exist_ok=True)
    path = out / name
    path.write_text(text)
    return path


def _done(tmp_path, job_id=None, meta=META, key=None, **kw):
    job_id = job_id or str(uuid.uuid4())
    history.record(job_id, meta, key=key, started_at=time.time() - 2, status="done",
                   result={"entity_count": 2, "entity_counts": {"EMAIL_ADDRESS": 1, "IP_ADDRESS": 1}},
                   input_sha256="ab" * 32, output=kw.pop("output", None) or _output(tmp_path), ms=1500.0, **kw)
    return job_id


def test_done_run_keeps_the_output_with_date_and_time(folder, tmp_path):
    out = _output(tmp_path)
    job_id = _done(tmp_path, output=out)
    run = history.get_run(job_id)
    assert run["status"] == "done" and run["filename"] == "relatorio.txt"
    assert run["entity_count"] == 2 and run["entity_counts"] == {"EMAIL_ADDRESS": 1, "IP_ADDRESS": 1}
    assert run["output_available"] and run["input_sha256"] == "ab" * 32
    assert run["output_name"].startswith("anon_relatorio_") and run["output_name"].endswith("Z.txt")
    path, name = history.stored_output(job_id)
    assert name == run["output_name"] and path.read_text() == out.read_text()
    assert run["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    assert run["settings"]["entities"] == ["EMAIL_ADDRESS", "IP_ADDRESS"]
    # The first download deletes the job's copy; the history's stays.
    out.unlink()
    assert history.stored_output(job_id)[0].read_text().startswith("[EMAIL_ADDRESS_")


def test_the_input_is_never_kept(folder, tmp_path):
    _done(tmp_path)
    kept = [p.name for p in folder.rglob("*") if p.is_file()]
    assert all(not name.startswith("input") for name in kept)
    assert [n for n in kept if not n.startswith("history.db")] == [history.get_run(
        history.list_runs()["runs"][0]["id"])["output_name"]]


def test_key_is_recorded_only_as_a_fingerprint(folder, tmp_path):
    instance = _done(tmp_path)
    own = _done(tmp_path, key="my-own-key")
    none = _done(tmp_path, meta={**META, "slug_length": 0})
    runs = {r: history.get_run(r) for r in (instance, own, none)}
    assert runs[instance]["key_source"] == "instance"
    assert runs[instance]["key_fingerprint"] == history.key_fingerprint("instance-key")
    assert runs[own]["key_source"] == "own" and runs[own]["key_fingerprint"] == history.key_fingerprint("my-own-key")
    assert runs[none]["key_source"] == "none" and runs[none]["key_fingerprint"] is None
    database = (folder / "history.db").read_bytes()
    assert b"my-own-key" not in database and b"instance-key" not in database


def test_errors_and_cancellations_are_recorded_without_output(folder):
    failed, cancelled = str(uuid.uuid4()), str(uuid.uuid4())
    history.record(failed, META, key=None, started_at=time.time(), status="error", error="invalid JSON")
    history.record(cancelled, META, key=None, started_at=time.time(), status="cancelled")
    assert history.get_run(failed)["error"] == "invalid JSON"
    for run_id in (failed, cancelled):
        assert not history.get_run(run_id)["output_available"]
        assert history.stored_output(run_id) is None
    assert history.summary()["errors"] == 1 and history.summary()["cancelled"] == 1


def test_two_runs_in_the_same_second_keep_both_outputs(folder, tmp_path, monkeypatch):
    monkeypatch.setattr(history.time, "time", lambda: 1797800000.0)
    first = _done(tmp_path, output=_output(tmp_path, "first"))
    second = _done(tmp_path, output=_output(tmp_path, "second"))
    assert history.stored_output(first)[0].read_text() == "first"
    assert history.stored_output(second)[0].read_text() == "second"
    assert history.stored_output(first)[0] != history.stored_output(second)[0]


def test_list_filters_and_search_escape_wildcards(folder, tmp_path):
    _done(tmp_path, meta={**META, "filename": "scan_100%.json", "ext": "json"})
    _done(tmp_path, meta={**META, "filename": "scanX100.csv", "ext": "csv", "strategy": "filtered"})
    history.record(str(uuid.uuid4()), META, key=None, started_at=time.time(), status="error", error="x")
    assert history.list_runs()["total"] == 3
    assert [r["filename"] for r in history.list_runs(q="_100%")["runs"]] == ["scan_100%.json"]
    assert history.list_runs(ext="csv")["total"] == 1
    assert history.list_runs(strategy="filtered")["total"] == 1
    assert history.list_runs(status="error")["total"] == 1
    page = history.list_runs(limit=1, offset=1)
    assert page["total"] == 3 and len(page["runs"]) == 1
    assert "settings" not in page["runs"][0] and "input_sha256" not in page["runs"][0]
    assert set(history.list_runs()["options"]["ext"]) == {"json", "csv", "txt"}


def test_summary_adds_up_the_runs(folder, tmp_path):
    _done(tmp_path)
    _done(tmp_path, meta={**META, "ext": "json"})
    totals = history.summary()
    assert totals["runs"] == 2 and totals["done"] == 2 and totals["entities"] == 4
    assert totals["kept_files"] == 2 and totals["kept_bytes"] > 0
    assert {r["entity"]: r["n"] for r in totals["by_type"]} == {"EMAIL_ADDRESS": 2, "IP_ADDRESS": 2}
    assert {r["ext"] for r in totals["by_ext"]} == {"txt", "json"}


def test_csv_export_has_every_run_and_no_spreadsheet_formula(folder, tmp_path):
    _done(tmp_path, meta={**META, "filename": "=HYPERLINK(1).txt"})
    rows = list(csv.DictReader(io.StringIO(history.export_csv())))
    assert len(rows) == 1
    assert rows[0]["filename"] == "'=HYPERLINK(1).txt"
    assert rows[0]["status"] == "done" and rows[0]["started_at"].endswith("Z")
    assert rows[0]["input_sha256"] == "ab" * 32 and len(rows[0]["output_sha256"]) == 64


def test_a_kept_file_outside_the_history_is_never_served(folder, tmp_path):
    job_id = _done(tmp_path)
    import sqlite3
    with sqlite3.connect(folder / "history.db") as db:
        db.execute("UPDATE run SET output_file = '../../etc/passwd' WHERE id = ?", (job_id,))
    assert history.stored_output(job_id) is None


@pytest.mark.parametrize("value", [None, "", "  "])
def test_off_without_the_folder(tmp_path, monkeypatch, value):
    """Unset on the hosted site; `docker run -e ANON_HISTORY_DIR=` turns it off locally."""
    if value is None:
        monkeypatch.delenv("ANON_HISTORY_DIR", raising=False)
    else:
        monkeypatch.setenv("ANON_HISTORY_DIR", value)
    assert not history.enabled()
    history.record(str(uuid.uuid4()), META, key=None, started_at=time.time(), status="done",
                   output=_output(tmp_path))
    assert not (tmp_path / "history").exists()


def test_a_broken_history_never_fails_the_job(tmp_path, monkeypatch):
    blocked = tmp_path / "not-a-folder"
    blocked.write_text("")
    monkeypatch.setenv("ANON_HISTORY_DIR", str(blocked))
    history.record(str(uuid.uuid4()), META, key=None, started_at=time.time(), status="done",
                   output=_output(tmp_path))


# ── API ──────────────────────────────────────────────────────────────────────

@pytest.fixture
def client(monkeypatch):
    from main import app
    from services import limiter
    monkeypatch.setattr(limiter.limiter, "enabled", False)
    return TestClient(app)


def test_hosted_site_has_no_history(client, monkeypatch):
    monkeypatch.delenv("ANON_HISTORY_DIR", raising=False)
    assert client.get("/api/config").json()["history"] is False
    some = uuid.uuid4()
    for path in ("/api/history", "/api/history/summary", "/api/history/export.csv",
                 f"/api/history/{some}", f"/api/history/{some}/download"):
        assert client.get(path).status_code == 404, path


def test_api_lists_shows_and_downloads_a_run(client, folder, tmp_path):
    assert client.get("/api/config").json()["history"] is True
    job_id = _done(tmp_path)
    listed = client.get("/api/history").json()
    assert listed["total"] == 1 and listed["runs"][0]["id"] == job_id
    run = client.get(f"/api/history/{job_id}").json()
    assert run["settings"]["slug_length"] == 8
    response = client.get(f"/api/history/{job_id}/download")
    assert response.status_code == 200 and response.text.startswith("[EMAIL_ADDRESS_")
    assert run["output_name"] in response.headers["content-disposition"]
    assert client.get("/api/history/summary").json()["runs"] == 1
    export = client.get("/api/history/export.csv")
    assert export.status_code == 200 and export.headers["content-type"].startswith("text/csv")
    assert "attachment; filename=anonshield-history_" in export.headers["content-disposition"]


def test_api_answers_gone_when_the_kept_output_was_removed(client, folder, tmp_path):
    job_id = _done(tmp_path)
    history.stored_output(job_id)[0].unlink()
    assert client.get(f"/api/history/{job_id}/download").status_code == 410
    assert client.get(f"/api/history/{job_id}").json()["output_available"] is False


def test_api_refuses_unknown_and_malformed_ids(client, folder):
    assert client.get(f"/api/history/{uuid.uuid4()}").status_code == 404
    assert client.get(f"/api/history/{uuid.uuid4()}/download").status_code == 404
    assert client.get("/api/history/not-a-uuid").status_code == 422
    assert client.get("/api/history?status=deleted").status_code == 422


# ── worker ───────────────────────────────────────────────────────────────────

def test_worker_records_the_run_before_the_job_is_done(folder, tmp_path, monkeypatch):
    """The first download deletes the job's output, and it can start as soon as the
    status says done: the history must have its copy before that."""
    from services import storage
    from workers import tasks

    job_id = str(uuid.uuid4())
    monkeypatch.setattr(storage, "JOBS_ROOT", tmp_path / "jobs")
    storage.create_job_dir(job_id)
    source = storage.input_path(job_id, "txt")
    source.write_text("maria@example.com 10.0.0.1")
    meta = {**META, "size": source.stat().st_size}
    statuses = []

    def set_status(job, status, **fields):
        if status == "done":
            assert history.stored_output(job) is not None, "done before the history kept the output"
        statuses.append(status)

    monkeypatch.setattr(tasks.job_service, "get_meta", lambda job: meta)
    monkeypatch.setattr(tasks.job_service, "pop_key", lambda job: "")
    monkeypatch.setattr(tasks.job_service, "set_status", set_status)
    monkeypatch.setattr(tasks.job_service, "get_status", lambda job: {"status": "running"})
    monkeypatch.setattr("services.metrics.record_job", MagicMock())
    expected_input = hashlib.sha256(source.read_bytes()).hexdigest()
    tasks._execute(job_id)

    assert statuses[-1] == "done"
    run = history.get_run(job_id)
    assert run["input_sha256"] == expected_input
    assert run["entity_count"] == 2 and run["output_available"]
    assert "maria@example.com" not in history.stored_output(job_id)[0].read_text()
    assert not source.exists()


def test_worker_records_a_failed_run(folder, tmp_path, monkeypatch):
    from services import storage
    from workers import tasks

    job_id = str(uuid.uuid4())
    monkeypatch.setattr(storage, "JOBS_ROOT", tmp_path / "jobs")
    storage.create_job_dir(job_id)
    storage.input_path(job_id, "json").write_text("{not json")
    meta = {**META, "filename": "broken.json", "ext": "json"}
    monkeypatch.setattr(tasks.job_service, "get_meta", lambda job: meta)
    monkeypatch.setattr(tasks.job_service, "pop_key", lambda job: "")
    monkeypatch.setattr(tasks.job_service, "set_status", lambda *a, **k: None)
    monkeypatch.setattr(tasks.job_service, "get_status", lambda job: {"status": "running"})
    with pytest.raises(Exception):
        tasks._execute(job_id)
    run = history.get_run(job_id)
    assert run["status"] == "error" and "broken.json" in run["error"]
    assert run["input_sha256"] and not run["output_available"]
