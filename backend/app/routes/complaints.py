import shutil
import uuid
from datetime import date
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from app.config import UPLOADS_DIR
from app.database.db import db_session, get_active_dataset_id, utc_now_iso
from app.models.schemas import ComplaintCreate
from app.services.clustering_service import load_config_row
from app.services.dataset_service import seed_synthetic_dataset
from app.services.embedding_service import (
    ModelUnavailableError,
    blob_to_vector,
    embedding_service,
    vector_to_blob,
)
from app.services.preprocessing import preprocess_text
from app.services.similarity_service import evaluate_pair
from app.utils.hashing import compute_content_hash

router = APIRouter(prefix="/api/complaints", tags=["complaints"])

ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


@router.post("/upload-image")
async def upload_complaint_image(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(
            status_code=400, detail="Only PNG, JPG, JPEG, or WEBP images are allowed."
        )
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be smaller than 5 MB.")
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOADS_DIR / filename
    dest.write_bytes(content)
    return {"image_path": f"/uploads/{filename}", "filename": filename}


@router.post("", status_code=201)
def submit_complaint(payload: ComplaintCreate):
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            seeded = seed_synthetic_dataset(conn)
            ds_id = int(seeded["id"])

        year = date.today().year
        seq_row = conn.execute(
            "SELECT COUNT(*) AS c FROM complaints WHERE source = 'citizen_portal'"
        ).fetchone()
        next_num = int(seq_row["c"]) + 1
        complaint_id = f"CS-{year}-{next_num:04d}"
        while conn.execute(
            "SELECT 1 FROM complaints WHERE complaint_id = ?", (complaint_id,)
        ).fetchone():
            next_num += 1
            complaint_id = f"CS-{year}-{next_num:04d}"

        full_location = payload.location.strip()
        if payload.landmark and payload.landmark.strip():
            full_location = f"{full_location} - {payload.landmark.strip()}"

        cleaned = preprocess_text(f"{payload.title}. {payload.description}")
        chash = compute_content_hash(payload.title, payload.description)
        sub_date = payload.submitted_date or date.today().isoformat()

        # Attempt embedding immediately so complaint is ready for live matching & clustering
        embedding_blob = None
        embedded_now = False
        try:
            vec = embedding_service.encode_complaints([payload.title], [payload.description])[0]
            embedding_blob = vector_to_blob(vec)
            embedded_now = True
        except ModelUnavailableError:
            embedding_blob = None

        conn.execute(
            """
            INSERT INTO complaints (
                complaint_id, dataset_id, citizen_name, title, description, cleaned_text,
                category, location, landmark, latitude, longitude, submitted_date,
                urgency, image_path, ground_truth_incident_id, is_synthetic,
                source, embedding_blob, content_hash, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, 'citizen_portal', ?, ?, ?)
            """,
            (
                complaint_id,
                ds_id,
                (payload.citizen_name or "").strip() or None,
                payload.title.strip(),
                payload.description.strip(),
                cleaned,
                payload.category,
                full_location,
                (payload.landmark or "").strip() or None,
                payload.latitude,
                payload.longitude,
                sub_date,
                payload.urgency,
                payload.image_path,
                embedding_blob,
                chash,
                utc_now_iso(),
            ),
        )
        conn.execute(
            "UPDATE datasets SET record_count = record_count + 1, processed_count = processed_count + 1 WHERE id = ?",
            (ds_id,),
        )

    return {
        "status": "ok",
        "complaint_id": complaint_id,
        "dataset_id": ds_id,
        "submitted_date": sub_date,
        "embedded_immediately": embedded_now,
        "message": (
            "Your complaint has been recorded and is queued for AI semantic analysis."
            if not embedded_now
            else "Your complaint has been recorded and semantically indexed."
        ),
    }


@router.get("")
def list_complaints(
    dataset_id: Optional[int] = None,
    search: str = Query(default=""),
    category: str = Query(default=""),
    urgency: str = Query(default=""),
    source: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=5, le=200),
):
    with db_session() as conn:
        ds_id = dataset_id or get_active_dataset_id(conn)
        if ds_id is None:
            return {"total": 0, "page": page, "page_size": page_size, "items": []}

        where = ["dataset_id = ?"]
        params: list = [ds_id]
        if search.strip():
            like = f"%{search.strip()}%"
            where.append("(complaint_id LIKE ? OR title LIKE ? OR description LIKE ? OR location LIKE ?)")
            params.extend([like, like, like, like])
        if category.strip():
            where.append("category = ?")
            params.append(category.strip())
        if urgency.strip():
            where.append("urgency = ?")
            params.append(urgency.strip())
        if source.strip():
            where.append("source = ?")
            params.append(source.strip())
        clause = " AND ".join(where)

        total = int(conn.execute(f"SELECT COUNT(*) AS c FROM complaints WHERE {clause}", params).fetchone()["c"])
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT complaint_id, citizen_name, title, description, cleaned_text, category,
                   location, landmark, latitude, longitude, submitted_date, urgency,
                   image_path, is_synthetic, source, created_at
            FROM complaints
            WHERE {clause}
            ORDER BY submitted_date DESC, created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    items = [dict(r) | {"is_synthetic": bool(r["is_synthetic"])} for r in rows]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/{complaint_id}")
def get_complaint(complaint_id: str):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT complaint_id, dataset_id, citizen_name, title, description, cleaned_text,
                   category, location, landmark, latitude, longitude, submitted_date,
                   urgency, image_path, is_synthetic, source, created_at
            FROM complaints
            WHERE UPPER(complaint_id) = UPPER(?)
            """,
            (complaint_id.strip(),),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Complaint ID '{complaint_id}' was not found.")

        item = dict(row)
        item["is_synthetic"] = bool(item["is_synthetic"])

        # Attach latest assigned cluster (if any)
        cl_row = conn.execute(
            """
            SELECT cl.cluster_id, cl.code, cl.title, cl.priority_level, cl.priority_score,
                   cl.complaint_count, cl.primary_location, cm.similarity_to_medoid
            FROM cluster_members cm
            JOIN clusters cl ON cl.cluster_id = cm.cluster_id
            JOIN clustering_runs r ON r.id = cl.run_id
            WHERE cm.complaint_id = ? AND r.dataset_id = ?
            ORDER BY r.id DESC
            LIMIT 1
            """,
            (row["complaint_id"], row["dataset_id"]),
        ).fetchone()
        item["assigned_cluster"] = dict(cl_row) if cl_row else None

    return item


@router.post("/{complaint_id}/match")
def match_complaint_to_clusters(complaint_id: str, top_k: int = Query(default=3, ge=1, le=10)):
    """
    Compare a complaint (especially a newly submitted citizen report) against
    the latest clustering run's representative clusters to suggest a match or new incident.
    """
    with db_session() as conn:
        comp = conn.execute(
            "SELECT * FROM complaints WHERE UPPER(complaint_id) = UPPER(?)",
            (complaint_id.strip(),),
        ).fetchone()
        if not comp:
            raise HTTPException(status_code=404, detail="Complaint not found.")

        run = conn.execute(
            "SELECT * FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
            (comp["dataset_id"],),
        ).fetchone()
        if not run:
            return {
                "recommendation": "no_existing_run",
                "message": "No clustering run exists yet. Run clustering from the Admin Dashboard first.",
                "matches": [],
            }

        cfg = load_config_row(conn)
        blob = comp["embedding_blob"]
        if blob is None:
            try:
                vec = embedding_service.encode_complaints([comp["title"]], [comp["description"]])[0]
                blob = vector_to_blob(vec)
                conn.execute(
                    "UPDATE complaints SET embedding_blob = ? WHERE complaint_id = ?",
                    (blob, comp["complaint_id"]),
                )
            except ModelUnavailableError as exc:
                raise HTTPException(
                    status_code=503,
                    detail={"code": "MODEL_UNAVAILABLE", "message": str(exc)},
                )
        q_vec = blob_to_vector(blob, expected_dim=0)

        rep_rows = conn.execute(
            """
            SELECT cl.cluster_id, cl.code, cl.title, cl.primary_category, cl.primary_location,
                   cl.center_lat, cl.center_lng, cl.complaint_count, cl.priority_level, cl.priority_score,
                   c.title AS rep_title, c.description AS rep_description, c.embedding_blob
            FROM clusters cl
            JOIN complaints c ON c.complaint_id = cl.representative_complaint_id
            WHERE cl.run_id = ?
            """,
            (run["id"],),
        ).fetchall()

        matches = []
        threshold = float(run["threshold"])
        for rr in rep_rows:
            if rr["embedding_blob"] is None:
                continue
            r_vec = blob_to_vector(rr["embedding_blob"], expected_dim=0)
            sim = float(np.clip(np.dot(q_vec, r_vec), 0.0, 1.0))
            ev = evaluate_pair(
                text_a=f"{comp['title']} {comp['description']}",
                text_b=f"{rr['rep_title']} {rr['rep_description']}",
                text_similarity=sim,
                loc_a=comp["location"],
                loc_b=rr["primary_location"],
                lat_a=comp["latitude"],
                lon_a=comp["longitude"],
                lat_b=rr["center_lat"],
                lon_b=rr["center_lng"],
                threshold=threshold,
                geo_enabled=bool(run["geo_enabled"]),
                geo_same_radius_m=float(cfg["geo_same_radius_m"]),
                geo_max_radius_m=float(cfg["geo_max_radius_m"]),
            )
            matches.append({
                "cluster_id": rr["cluster_id"],
                "code": rr["code"],
                "title": rr["title"],
                "primary_category": rr["primary_category"],
                "primary_location": rr["primary_location"],
                "complaint_count": rr["complaint_count"],
                "priority_level": rr["priority_level"],
                "priority_score": rr["priority_score"],
                **ev,
            })

        matches.sort(key=lambda m: (m["geo_adjusted_score"], m["text_similarity"]), reverse=True)
        top_matches = matches[:top_k]
        best = top_matches[0] if top_matches else None
        is_match = bool(best and best["geo_adjusted_score"] >= threshold)

    return {
        "complaint_id": comp["complaint_id"],
        "threshold": threshold,
        "recommendation": "match_existing_cluster" if is_match else "new_incident_candidate",
        "message": (
            f"Recommended match: {best['code']} — {best['title']} ({best['geo_adjusted_score']*100:.1f}% adjusted similarity)."
            if is_match
            else "No existing incident cluster met the active threshold with location check. Treat as a new incident candidate."
        ),
        "matches": top_matches,
    }
