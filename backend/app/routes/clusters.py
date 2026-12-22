import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.database.db import db_session, get_active_dataset_id
from app.models.schemas import ClusteringRunRequest
from app.services.clustering_service import compare_last_two_runs, execute_clustering_run
from app.services.embedding_service import ModelUnavailableError, embedding_service

router = APIRouter(prefix="/api/clusters", tags=["clusters"])


def _serialize_cluster(row) -> dict:
    d = dict(row)
    d["affected_locations"] = json.loads(d.pop("affected_locations_json", "[]") or "[]")
    d["explainability"] = json.loads(d.pop("explainability_json", "{}") or "{}")
    return d


@router.post("/run")
def run_clustering(payload: ClusteringRunRequest):
    try:
        with db_session() as conn:
            ds_id = payload.dataset_id or get_active_dataset_id(conn)
            if ds_id is None:
                raise HTTPException(
                    status_code=400,
                    detail="No active dataset found. Seed the demo dataset or upload a CSV first.",
                )
            result = execute_clustering_run(
                conn=conn,
                dataset_id=ds_id,
                threshold=payload.threshold,
                geo_enabled=payload.geo_enabled,
                geo_same_radius_m=payload.geo_same_radius_m,
                geo_max_radius_m=payload.geo_max_radius_m,
            )
        return result
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "MODEL_UNAVAILABLE",
                "message": str(exc),
                "setup_hint": embedding_service.get_status()["setup_hint"],
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/compare")
def compare_runs(
    current_run_id: Optional[int] = None, previous_run_id: Optional[int] = None
):
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"comparison": None}
        comp = compare_last_two_runs(conn, ds_id, current_run_id, previous_run_id)
    return {"comparison": comp}


@router.get("/runs")
def list_runs():
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"runs": []}
        rows = conn.execute(
            "SELECT * FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 12",
            (ds_id,),
        ).fetchall()
    return {"runs": [dict(r) | {"geo_enabled": bool(r["geo_enabled"])} for r in rows]}


@router.get("")
def list_clusters(
    run_id: Optional[int] = None,
    search: str = Query(default=""),
    category: str = Query(default=""),
    priority: str = Query(default=""),
    min_count: int = Query(default=1, ge=1),
    sort_by: str = Query(default="priority_score"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=18, ge=1, le=200),
):
    allowed_sorts = {
        "priority_score": "priority_score",
        "complaint_count": "complaint_count",
        "avg_similarity": "avg_similarity",
        "max_date": "max_date",
        "code": "code",
    }
    order_col = allowed_sorts.get(sort_by, "priority_score")
    order_dir = "ASC" if sort_dir.lower() == "asc" else "DESC"

    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"run": None, "total": 0, "items": []}

        if run_id is None:
            run = conn.execute(
                "SELECT * FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
                (ds_id,),
            ).fetchone()
        else:
            run = conn.execute("SELECT * FROM clustering_runs WHERE id = ?", (run_id,)).fetchone()
        if not run:
            return {"run": None, "total": 0, "items": []}

        where = ["run_id = ?", "complaint_count >= ?"]
        params: list = [run["id"], min_count]
        if search.strip():
            like = f"%{search.strip()}%"
            where.append("(code LIKE ? OR title LIKE ? OR summary LIKE ? OR primary_location LIKE ?)")
            params.extend([like, like, like, like])
        if category.strip():
            where.append("primary_category = ?")
            params.append(category.strip())
        if priority.strip():
            where.append("priority_level = ?")
            params.append(priority.strip())
        clause = " AND ".join(where)

        total = int(conn.execute(f"SELECT COUNT(*) AS c FROM clusters WHERE {clause}", params).fetchone()["c"])
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT * FROM clusters
            WHERE {clause}
            ORDER BY {order_col} {order_dir}, complaint_count DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

        comp = compare_last_two_runs(conn, int(run["dataset_id"]), current_run_id=int(run["id"]))

    return {
        "run": dict(run) | {"geo_enabled": bool(run["geo_enabled"])},
        "comparison": comp,
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_serialize_cluster(r) for r in rows],
    }


@router.get("/{cluster_id}")
def get_cluster_detail(cluster_id: str):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM clusters WHERE cluster_id = ?", (cluster_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Cluster not found.")

        members = conn.execute(
            """
            SELECT c.complaint_id, c.citizen_name, c.title, c.description, c.cleaned_text,
                   c.category, c.location, c.landmark, c.latitude, c.longitude,
                   c.submitted_date, c.urgency, c.image_path, c.is_synthetic, c.source,
                   cm.similarity_to_medoid
            FROM cluster_members cm
            JOIN complaints c ON c.complaint_id = cm.complaint_id
            WHERE cm.cluster_id = ?
            ORDER BY cm.similarity_to_medoid DESC, c.submitted_date DESC
            """,
            (cluster_id,),
        ).fetchall()

        # Build cluster evolution (cumulative counts by date)
        by_date: dict[str, int] = {}
        for m in members:
            d = m["submitted_date"] or "Unknown"
            by_date[d] = by_date.get(d, 0) + 1
        cumulative = 0
        evolution = []
        for d in sorted(by_date.keys()):
            cumulative += by_date[d]
            evolution.append({"date": d, "daily_reports": by_date[d], "cumulative_reports": cumulative})

    detail = _serialize_cluster(row)
    detail["members"] = [dict(m) | {"is_synthetic": bool(m["is_synthetic"])} for m in members]
    detail["evolution"] = evolution
    return detail
