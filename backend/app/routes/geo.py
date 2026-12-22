from collections import Counter, defaultdict

from fastapi import APIRouter, Query

from app.database.db import db_session, get_active_dataset_id
from app.services.similarity_service import extract_ward

router = APIRouter(prefix="/api/geo", tags=["geo"])


@router.get("/incidents")
def get_geo_incidents(
    category: str = Query(default=""),
    priority: str = Query(default=""),
    area: str = Query(default=""),
):
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"has_run": False, "markers": [], "area_summary": [], "missing_coords_count": 0}

        ds = conn.execute("SELECT is_synthetic FROM datasets WHERE id = ?", (ds_id,)).fetchone()
        is_synthetic = bool(ds["is_synthetic"]) if ds else False

        run = conn.execute(
            "SELECT id, threshold FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
            (ds_id,),
        ).fetchone()
        if not run:
            return {"has_run": False, "is_synthetic": is_synthetic, "markers": [], "area_summary": [], "missing_coords_count": 0}

        rows = conn.execute(
            """
            SELECT cluster_id, code, title, summary, primary_category, primary_location,
                   center_lat, center_lng, complaint_count, avg_similarity,
                   priority_score, priority_level, min_date, max_date
            FROM clusters
            WHERE run_id = ?
            ORDER BY priority_score DESC
            """,
            (run["id"],),
        ).fetchall()

        missing_coords_complaints = int(
            conn.execute(
                "SELECT COUNT(*) AS c FROM complaints WHERE dataset_id = ? AND (latitude IS NULL OR longitude IS NULL)",
                (ds_id,),
            ).fetchone()["c"]
        )

        # Aggregate area summary across all clusters
        area_stats: dict[str, dict] = defaultdict(
            lambda: {"area": "", "incidents": 0, "complaints": 0, "high_priority": 0, "categories": Counter()}
        )
        markers = []
        missing_cluster_coords = 0
        available_areas = set()

        for r in rows:
            ward = extract_ward(r["primary_location"])
            available_areas.add(ward)
            st = area_stats[ward]
            st["area"] = ward
            st["incidents"] += 1
            st["complaints"] += int(r["complaint_count"])
            if r["priority_level"] in ("Critical", "High"):
                st["high_priority"] += 1
            st["categories"][r["primary_category"]] += int(r["complaint_count"])

            if category.strip() and r["primary_category"] != category.strip():
                continue
            if priority.strip() and r["priority_level"] != priority.strip():
                continue
            if area.strip() and ward.lower() != area.strip().lower():
                continue

            if r["center_lat"] is None or r["center_lng"] is None:
                missing_cluster_coords += 1
                continue

            markers.append(
                dict(r) | {"ward": ward, "is_synthetic_coords": is_synthetic}
            )

        area_summary = []
        for ward, st in area_stats.items():
            top_cat = st["categories"].most_common(1)[0][0] if st["categories"] else "Other civic issues"
            area_summary.append({
                "area": ward,
                "incidents": st["incidents"],
                "complaints": st["complaints"],
                "high_priority": st["high_priority"],
                "top_category": top_cat,
            })
        area_summary.sort(key=lambda x: x["complaints"], reverse=True)

        # Calculate map center from valid markers
        if markers:
            avg_lat = round(sum(m["center_lat"] for m in markers) / len(markers), 5)
            avg_lng = round(sum(m["center_lng"] for m in markers) / len(markers), 5)
        else:
            avg_lat, avg_lng = 12.9716, 77.5946

    return {
        "has_run": True,
        "run_id": int(run["id"]),
        "threshold": float(run["threshold"]),
        "is_synthetic_coords": is_synthetic,
        "center": [avg_lat, avg_lng],
        "markers": markers,
        "available_areas": sorted(available_areas),
        "area_summary": area_summary,
        "missing_coords_complaints": missing_coords_complaints,
        "missing_coords_clusters": missing_cluster_coords,
    }
