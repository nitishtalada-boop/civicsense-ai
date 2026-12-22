from collections import Counter, defaultdict
from typing import Optional

from fastapi import APIRouter, Query

from app.database.db import db_session, get_active_dataset_id
from app.services.clustering_service import compare_last_two_runs
from app.services.similarity_service import extract_ward

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(
    category: str = Query(default=""),
    priority: str = Query(default=""),
    start_date: str = Query(default=""),
    end_date: str = Query(default=""),
):
    with db_session() as conn:
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {
                "has_dataset": False,
                "has_run": False,
                "kpis": {
                    "total_complaints": 0,
                    "identified_clusters": 0,
                    "multi_complaint_clusters": 0,
                    "duplicate_candidates": 0,
                    "high_priority_incidents": 0,
                    "avg_complaints_per_cluster": 0,
                },
                "charts": {
                    "by_category": [],
                    "by_priority": [],
                    "trends": [],
                    "top_areas": [],
                    "size_distribution": [],
                },
            }

        ds = dict(conn.execute("SELECT * FROM datasets WHERE id = ?", (ds_id,)).fetchone())
        run_row = conn.execute(
            "SELECT * FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
            (ds_id,),
        ).fetchone()
        run = dict(run_row) if run_row else None

        # Filter complaints
        cw = ["dataset_id = ?"]
        cp: list = [ds_id]
        if category.strip():
            cw.append("category = ?")
            cp.append(category.strip())
        if start_date.strip():
            cw.append("submitted_date >= ?")
            cp.append(start_date.strip())
        if end_date.strip():
            cw.append("submitted_date <= ?")
            cp.append(end_date.strip())
        c_clause = " AND ".join(cw)

        comp_rows = conn.execute(
            f"SELECT complaint_id, category, location, submitted_date, urgency FROM complaints WHERE {c_clause}",
            cp,
        ).fetchall()

        cat_counts = Counter(r["category"] for r in comp_rows)
        area_counts = Counter(extract_ward(r["location"]) for r in comp_rows)

        # Weekly/daily trend buckets
        daily_counts = defaultdict(int)
        for r in comp_rows:
            if r["submitted_date"]:
                daily_counts[r["submitted_date"]] += 1
        trends = [
            {"date": d, "complaints": daily_counts[d]}
            for d in sorted(daily_counts.keys())
        ]

        # Cluster stats (filtered)
        clusters = []
        comp_diff = None
        if run:
            clw = ["run_id = ?"]
            clp: list = [run["id"]]
            if category.strip():
                clw.append("primary_category = ?")
                clp.append(category.strip())
            if priority.strip():
                clw.append("priority_level = ?")
                clp.append(priority.strip())
            if start_date.strip():
                clw.append("max_date >= ?")
                clp.append(start_date.strip())
            if end_date.strip():
                clw.append("min_date <= ?")
                clp.append(end_date.strip())
            cl_clause = " AND ".join(clw)

            clusters = conn.execute(
                f"""
                SELECT cluster_id, code, title, primary_category, primary_location,
                       complaint_count, priority_score, priority_level, min_date, max_date
                FROM clusters WHERE {cl_clause}
                ORDER BY priority_score DESC
                """,
                clp,
            ).fetchall()
            comp_diff = compare_last_two_runs(conn, ds_id, current_run_id=int(run["id"]))

        prio_order = ["Critical", "High", "Medium", "Low"]
        prio_counter = Counter(c["priority_level"] for c in clusters)
        by_priority = [{"name": p, "value": int(prio_counter.get(p, 0))} for p in prio_order]

        # Cluster size histogram
        size_buckets = {"1 (Singleton)": 0, "2–3": 0, "4–7": 0, "8–12": 0, "13+": 0}
        for c in clusters:
            n = int(c["complaint_count"])
            if n == 1:
                size_buckets["1 (Singleton)"] += 1
            elif n <= 3:
                size_buckets["2–3"] += 1
            elif n <= 7:
                size_buckets["4–7"] += 1
            elif n <= 12:
                size_buckets["8–12"] += 1
            else:
                size_buckets["13+"] += 1
        size_distribution = [{"bucket": k, "clusters": v} for k, v in size_buckets.items()]

        high_prio = int(prio_counter.get("Critical", 0) + prio_counter.get("High", 0))
        multi_clusters = sum(1 for c in clusters if int(c["complaint_count"]) >= 2)
        total_in_clusters = sum(int(c["complaint_count"]) for c in clusters)
        avg_per_cluster = (
            round(total_in_clusters / len(clusters), 2) if clusters else 0.0
        )

        # Available date bounds
        date_bounds = conn.execute(
            "SELECT MIN(submitted_date) AS min_d, MAX(submitted_date) AS max_d FROM complaints WHERE dataset_id = ?",
            (ds_id,),
        ).fetchone()

        latest_eval = None
        if run:
            ev_row = conn.execute(
                "SELECT precision, recall, f1_score, cluster_purity, eval_mode, threshold, created_at FROM evaluation_runs WHERE run_id = ? ORDER BY id DESC LIMIT 1",
                (run["id"],),
            ).fetchone()
            latest_eval = dict(ev_row) if ev_row else None

    return {
        "has_dataset": True,
        "has_run": run is not None,
        "dataset": {
            "id": ds["id"],
            "name": ds["name"],
            "is_synthetic": bool(ds["is_synthetic"]),
            "record_count": ds["record_count"],
            "min_date": date_bounds["min_d"] if date_bounds else None,
            "max_date": date_bounds["max_d"] if date_bounds else None,
        },
        "run": (dict(run) | {"geo_enabled": bool(run["geo_enabled"])}) if run else None,
        "comparison": comp_diff,
        "latest_evaluation": latest_eval,
        "kpis": {
            "total_complaints": len(comp_rows),
            "identified_clusters": len(clusters),
            "multi_complaint_clusters": multi_clusters,
            "duplicate_candidates": int(run["duplicate_pair_count"]) if run else 0,
            "high_priority_incidents": high_prio,
            "avg_complaints_per_cluster": avg_per_cluster,
        },
        "charts": {
            "by_category": [
                {"name": k, "complaints": v}
                for k, v in cat_counts.most_common()
            ],
            "by_priority": by_priority,
            "trends": trends,
            "top_areas": [
                {"area": k, "complaints": v}
                for k, v in area_counts.most_common(10)
            ],
            "size_distribution": size_distribution,
        },
        "top_incidents": [dict(c) for c in clusters[:6]],
    }
