"""History endpoints of the local instance: runs, one run, its kept output, totals, CSV.

Every route answers 404 where the history is off (the hosted site)."""
import mimetypes
import time
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response

from services import history

router = APIRouter(prefix="/api/history", tags=["history"])


def _require_on() -> None:
    if not history.enabled():
        raise HTTPException(status_code=404, detail="The history exists only in the local version of AnonShield.")


@router.get("")
def runs(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    q: str = Query("", max_length=200),
    status: str = Query("", pattern="^(|done|error|cancelled)$"),
    ext: str = Query("", max_length=10),
    strategy: str = Query("", max_length=30),
) -> dict:
    _require_on()
    return history.list_runs(limit=limit, offset=offset, q=q, status=status, ext=ext, strategy=strategy)


@router.get("/summary")
def summary() -> dict:
    _require_on()
    return history.summary()


@router.get("/export.csv")
def export_csv() -> Response:
    _require_on()
    return Response(
        content=history.export_csv(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=anonshield-history_{history.stamp(time.time())}.csv"},
    )


@router.get("/{run_id}")
def run(run_id: UUID) -> dict:
    _require_on()
    found = history.get_run(str(run_id))
    if found is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return found


@router.get("/{run_id}/download")
def download(run_id: UUID) -> FileResponse:
    _require_on()
    if history.get_run(str(run_id)) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    kept = history.stored_output(str(run_id))
    if kept is None:
        raise HTTPException(status_code=410, detail="This run's output is no longer on disk.")
    path, name = kept
    return FileResponse(
        path,
        media_type=mimetypes.guess_type(name)[0] or "application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name, safe='')}"},
    )
