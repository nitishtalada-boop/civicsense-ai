import io
import json

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.database.db import db_session, get_active_dataset_id
from app.services.dataset_service import export_dataset_csv, ingest_dataframe, seed_synthetic_dataset

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


def _serialize_dataset(row) -> dict:
    d = dict(row)
    d["is_synthetic"] = bool(d.get("is_synthetic"))
    d["is_active"] = bool(d.get("is_active"))
    d["missing_summary"] = json.loads(d.pop("missing_summary_json", "{}") or "{}")
    d["validation_warnings"] = json.loads(d.pop("validation_warnings_json", "[]") or "[]")
    return d


@router.get("")
def list_datasets():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM datasets ORDER BY id DESC").fetchall()
        result = []
        for r in rows:
            item = _serialize_dataset(r)
            item["embedded_count"] = int(
                conn.execute(
                    "SELECT COUNT(*) AS c FROM complaints WHERE dataset_id = ? AND embedding_blob IS NOT NULL",
                    (r["id"],),
                ).fetchone()["c"]
            )
            item["labeled_count"] = int(
                conn.execute(
                    "SELECT COUNT(*) AS c FROM complaints WHERE dataset_id = ? AND ground_truth_incident_id IS NOT NULL AND TRIM(ground_truth_incident_id) != ''",
                    (r["id"],),
                ).fetchone()["c"]
            )
            result.append(item)
    return {"datasets": result}


@router.post("/seed-synthetic")
def seed_demo(force_regenerate: bool = Query(default=False)):
    with db_session() as conn:
        saved = seed_synthetic_dataset(conn, force_regenerate=force_regenerate)
    return {"status": "ok", "dataset": _serialize_dataset(saved)}


@router.post("/{dataset_id}/activate")
def activate_dataset(dataset_id: int):
    with db_session() as conn:
        row = conn.execute("SELECT id FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Dataset not found.")
        conn.execute("UPDATE datasets SET is_active = 0")
        conn.execute("UPDATE datasets SET is_active = 1 WHERE id = ?", (dataset_id,))
        updated = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
    return {"status": "ok", "dataset": _serialize_dataset(updated)}


@router.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    try:
        df = pd.read_csv(io.StringIO(text))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")

    try:
        with db_session() as conn:
            saved = ingest_dataframe(
                conn=conn,
                df=df,
                dataset_name=file.filename,
                source_type="csv_upload",
                is_synthetic=False,
                replace_active=True,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {"status": "ok", "dataset": _serialize_dataset(saved)}


@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=5, le=200),
    search: str = Query(default=""),
    category: str = Query(default=""),
):
    with db_session() as conn:
        ds = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found.")

        where = ["dataset_id = ?"]
        params: list = [dataset_id]
        if search.strip():
            like = f"%{search.strip()}%"
            where.append("(complaint_id LIKE ? OR title LIKE ? OR description LIKE ? OR location LIKE ?)")
            params.extend([like, like, like, like])
        if category.strip():
            where.append("category = ?")
            params.append(category.strip())
        clause = " AND ".join(where)

        total = int(conn.execute(f"SELECT COUNT(*) AS c FROM complaints WHERE {clause}", params).fetchone()["c"])
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT complaint_id, title, description, cleaned_text, category, location,
                   latitude, longitude, submitted_date, urgency, ground_truth_incident_id,
                   is_synthetic, source, (embedding_blob IS NOT NULL) AS is_embedded
            FROM complaints
            WHERE {clause}
            ORDER BY complaint_id
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    items = []
    for r in rows:
        item = dict(r)
        item["is_synthetic"] = bool(item["is_synthetic"])
        item["is_embedded"] = bool(item["is_embedded"])
        items.append(item)

    return {
        "dataset": _serialize_dataset(ds),
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


@router.get("/{dataset_id}/export")
def download_dataset_csv(dataset_id: int):
    with db_session() as conn:
        ds = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found.")
        csv_data = export_dataset_csv(conn, dataset_id)
    filename = f"civicsense_dataset_{dataset_id}.csv"
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
