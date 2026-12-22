from typing import Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from app.database.db import db_session, get_active_dataset_id
from app.models.schemas import SemanticCompareRequest
from app.services.embedding_service import (
    ModelUnavailableError,
    embedding_service,
    ensure_dataset_embeddings,
)
from app.services.preprocessing import preprocess_text
from app.services.similarity_service import evaluate_pair

router = APIRouter(prefix="/api/semantic", tags=["semantic"])


@router.post("/compare")
def compare_two_complaints(payload: SemanticCompareRequest):
    try:
        vecs = embedding_service.encode_complaints(
            [payload.complaint_a_title or "", payload.complaint_b_title or ""],
            [payload.complaint_a_description, payload.complaint_b_description],
        )
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "MODEL_UNAVAILABLE",
                "message": str(exc),
                "setup_hint": embedding_service.get_status()["setup_hint"],
            },
        )

    raw_sim = float(np.clip(np.dot(vecs[0], vecs[1]), 0.0, 1.0))
    evaluation = evaluate_pair(
        text_a=f"{payload.complaint_a_title or ''} {payload.complaint_a_description}",
        text_b=f"{payload.complaint_b_title or ''} {payload.complaint_b_description}",
        text_similarity=raw_sim,
        loc_a=payload.complaint_a_location,
        loc_b=payload.complaint_b_location,
        lat_a=payload.complaint_a_lat,
        lon_a=payload.complaint_a_lng,
        lat_b=payload.complaint_b_lat,
        lon_b=payload.complaint_b_lng,
        threshold=payload.threshold,
        geo_enabled=payload.geo_enabled,
        geo_same_radius_m=payload.geo_same_radius_m,
        geo_max_radius_m=payload.geo_max_radius_m,
    )

    return {
        "model_name": embedding_service.model_name,
        "similarity_percentage": round(raw_sim * 100.0, 1),
        "geo_adjusted_percentage": round(evaluation["geo_adjusted_score"] * 100.0, 1),
        "preprocessed_a": preprocess_text(
            f"{payload.complaint_a_title or ''} {payload.complaint_a_description}"
        ),
        "preprocessed_b": preprocess_text(
            f"{payload.complaint_b_title or ''} {payload.complaint_b_description}"
        ),
        **evaluation,
    }


@router.post("/embed")
def embed_active_dataset(dataset_id: Optional[int] = None):
    try:
        with db_session() as conn:
            ds_id = dataset_id or get_active_dataset_id(conn)
            if ds_id is None:
                raise HTTPException(status_code=400, detail="No active dataset found.")
            newly_encoded, total = ensure_dataset_embeddings(conn, ds_id, embedding_service)
        return {
            "status": "ok",
            "dataset_id": ds_id,
            "newly_encoded": newly_encoded,
            "total_complaints": total,
            "model_name": embedding_service.model_name,
        }
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "MODEL_UNAVAILABLE",
                "message": str(exc),
                "setup_hint": embedding_service.get_status()["setup_hint"],
            },
        )


@router.get("/pairs")
def list_duplicate_pairs(
    run_id: Optional[int] = None,
    only_candidates: bool = Query(default=False),
    only_geo_blocked: bool = Query(default=False),
    search: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
):
    with db_session() as conn:
        if run_id is None:
            ds_id = get_active_dataset_id(conn)
            if ds_id is None:
                return {"run_id": None, "total": 0, "items": []}
            run = conn.execute(
                "SELECT id, threshold, geo_enabled FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
                (ds_id,),
            ).fetchone()
            if not run:
                return {"run_id": None, "total": 0, "items": []}
            run_id = int(run["id"])
            threshold = float(run["threshold"])
        else:
            run = conn.execute("SELECT id, threshold FROM clustering_runs WHERE id = ?", (run_id,)).fetchone()
            if not run:
                raise HTTPException(status_code=404, detail="Run not found.")
            threshold = float(run["threshold"])

        where = ["p.run_id = ?"]
        params: list = [run_id]
        if only_candidates:
            where.append("p.is_duplicate_candidate = 1")
        if only_geo_blocked:
            where.append("p.location_status = 'distant' AND p.text_similarity >= ?")
            params.append(threshold)
        if search.strip():
            like = f"%{search.strip()}%"
            where.append(
                "(a.title LIKE ? OR b.title LIKE ? OR a.location LIKE ? OR b.location LIKE ? "
                "OR a.complaint_id LIKE ? OR b.complaint_id LIKE ?)"
            )
            params.extend([like, like, like, like, like, like])
        clause = " AND ".join(where)

        total = int(
            conn.execute(
                f"""
                SELECT COUNT(*) AS c
                FROM duplicate_pairs p
                JOIN complaints a ON a.complaint_id = p.complaint_a_id
                JOIN complaints b ON b.complaint_id = p.complaint_b_id
                WHERE {clause}
                """,
                params,
            ).fetchone()["c"]
        )
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT p.*,
                   a.title AS title_a, a.description AS desc_a, a.category AS category_a, a.location AS location_a,
                   b.title AS title_b, b.description AS desc_b, b.category AS category_b, b.location AS location_b
            FROM duplicate_pairs p
            JOIN complaints a ON a.complaint_id = p.complaint_a_id
            JOIN complaints b ON b.complaint_id = p.complaint_b_id
            WHERE {clause}
            ORDER BY p.text_similarity DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    items = [
        dict(r)
        | {
            "is_duplicate_candidate": bool(r["is_duplicate_candidate"]),
            "same_cluster": bool(r["same_cluster"]),
        }
        for r in rows
    ]
    return {"run_id": run_id, "threshold": threshold, "total": total, "page": page, "page_size": page_size, "items": items}
