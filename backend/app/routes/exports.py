import io
import json

import pandas as pd
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.database.db import db_session, get_active_dataset_id

router = APIRouter(prefix="/api/exports", tags=["exports"])


def _csv_response(df: pd.DataFrame, filename: str) -> StreamingResponse:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/clusters.csv")
def export_clusters_csv():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            raise HTTPException(status_code=400, detail="No active dataset.")
        run = conn.execute(
            "SELECT id, threshold FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
            (ds_id,),
        ).fetchone()
        if not run:
            raise HTTPException(status_code=400, detail="No clustering run found.")
        rows = conn.execute(
            """
            SELECT code AS cluster_code, title, primary_category, primary_location,
                   complaint_count, avg_similarity, min_date, max_date,
                   center_lat, center_lng, frequency_score, urgency_score,
                   geo_impact_score, priority_score, priority_level, summary
            FROM clusters
            WHERE run_id = ?
            ORDER BY priority_score DESC
            """,
            (run["id"],),
        ).fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    return _csv_response(df, f"civicsense_clusters_t{run['threshold']}.csv")


@router.get("/priority.csv")
def export_priority_csv():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            raise HTTPException(status_code=400, detail="No active dataset.")
        run = conn.execute(
            "SELECT id FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
            (ds_id,),
        ).fetchone()
        if not run:
            raise HTTPException(status_code=400, detail="No clustering run found.")
        rows = conn.execute(
            """
            SELECT code AS cluster_code, title, primary_category, primary_location,
                   complaint_count, frequency_score, urgency_score, geo_impact_score,
                   priority_score, priority_level, priority_reason
            FROM clusters
            WHERE run_id = ?
            ORDER BY priority_score DESC
            """,
            (run["id"],),
        ).fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    return _csv_response(df, "civicsense_priority_report.csv")


@router.get("/evaluation.csv")
def export_evaluation_csv():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            raise HTTPException(status_code=400, detail="No active dataset.")
        rows = conn.execute(
            """
            SELECT e.id, e.run_id, e.eval_mode, e.threshold, e.dataset_size,
                   e.labeled_count, e.total_pairs, e.precision, e.recall,
                   e.f1_score, e.cluster_purity, e.tp, e.fp, e.fn, e.tn, e.created_at
            FROM evaluation_runs e
            JOIN clustering_runs r ON r.id = e.run_id
            WHERE r.dataset_id = ?
            ORDER BY e.id DESC
            """,
            (ds_id,),
        ).fetchall()
    if not rows:
        raise HTTPException(status_code=400, detail="No evaluation results found yet.")
    df = pd.DataFrame([dict(r) for r in rows])
    return _csv_response(df, "civicsense_evaluation_results.csv")
