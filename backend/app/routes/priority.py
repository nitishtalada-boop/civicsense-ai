from fastapi import APIRouter, HTTPException

from app.database.db import db_session, get_active_dataset_id, utc_now_iso
from app.models.schemas import PriorityConfigUpdate
from app.services.clustering_service import load_config_row
from app.services.priority_service import classify_priority

router = APIRouter(prefix="/api/priority", tags=["priority"])


@router.get("/config")
def get_priority_config():
    with db_session() as conn:
        cfg = load_config_row(conn)
    cfg["geo_enabled"] = bool(cfg["geo_enabled"])
    cfg["decision_support_notice"] = (
        "Priority scores are transparent decision-support recommendations derived from complaint "
        "frequency, urgency, and geographic impact. They do not replace final municipal judgment."
    )
    return cfg


@router.put("/config")
def update_priority_config(payload: PriorityConfigUpdate):
    w_sum = payload.frequency_weight + payload.urgency_weight + payload.geographic_impact_weight
    if abs(w_sum - 1.0) > 0.015:
        raise HTTPException(
            status_code=400,
            detail=f"Weights must sum to 1.00 (100%). Current sum is {w_sum:.2f}.",
        )
    if not (payload.critical_min > payload.high_min > payload.medium_min):
        raise HTTPException(
            status_code=400,
            detail="Priority thresholds must satisfy Critical > High > Medium.",
        )

    with db_session() as conn:
        conn.execute(
            """
            UPDATE priority_configs
            SET frequency_weight = ?, urgency_weight = ?, geographic_impact_weight = ?,
                critical_min = ?, high_min = ?, medium_min = ?,
                geo_enabled = ?, geo_same_radius_m = ?, geo_max_radius_m = ?,
                updated_at = ?
            WHERE id = 1
            """,
            (
                round(payload.frequency_weight, 4),
                round(payload.urgency_weight, 4),
                round(payload.geographic_impact_weight, 4),
                round(payload.critical_min, 2),
                round(payload.high_min, 2),
                round(payload.medium_min, 2),
                1 if payload.geo_enabled else 0,
                round(payload.geo_same_radius_m, 1),
                round(payload.geo_max_radius_m, 1),
                utc_now_iso(),
            ),
        )

        # Immediately re-score all clusters in the latest active clustering run
        ds_id = get_active_dataset_id(conn)
        recalculated = 0
        if ds_id is not None:
            run = conn.execute(
                "SELECT id FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
                (ds_id,),
            ).fetchone()
            if run:
                bands = {
                    "critical_min": payload.critical_min,
                    "high_min": payload.high_min,
                    "medium_min": payload.medium_min,
                }
                wf = payload.frequency_weight / w_sum
                wu = payload.urgency_weight / w_sum
                wg = payload.geographic_impact_weight / w_sum
                clusters = conn.execute(
                    "SELECT cluster_id, complaint_count, frequency_score, urgency_score, geo_impact_score FROM clusters WHERE run_id = ?",
                    (run["id"],),
                ).fetchall()
                updates = []
                for c in clusters:
                    f_s = float(c["frequency_score"])
                    u_s = float(c["urgency_score"])
                    g_s = float(c["geo_impact_score"])
                    score = round(wf * f_s + wu * u_s + wg * g_s, 2)
                    level = classify_priority(score, bands)
                    contribs = sorted(
                        [
                            ("complaint frequency", wf * f_s, f"{c['complaint_count']} report(s)"),
                            ("urgency severity", wu * u_s, f"avg {u_s:.0f}/100"),
                            ("geographic impact", wg * g_s, f"{g_s:.0f}/100 footprint"),
                        ],
                        key=lambda x: x[1],
                        reverse=True,
                    )
                    lead = contribs[0]
                    reason = (
                        f"Classified {level} ({score:.1f}/100), led by {lead[0]} "
                        f"({lead[2]}, +{lead[1]:.1f} pts). Formula: "
                        f"{wf:.2f}×{f_s:.1f} + {wu:.2f}×{u_s:.1f} + {wg:.2f}×{g_s:.1f}."
                    )
                    updates.append((score, level, reason, c["cluster_id"]))
                conn.executemany(
                    "UPDATE clusters SET priority_score = ?, priority_level = ?, priority_reason = ? WHERE cluster_id = ?",
                    updates,
                )
                recalculated = len(updates)

        cfg = load_config_row(conn)
    cfg["geo_enabled"] = bool(cfg["geo_enabled"])
    cfg["recalculated_clusters"] = recalculated
    return cfg


@router.get("/clusters")
def priority_cluster_breakdown():
    with db_session() as conn:
        cfg = load_config_row(conn)
        ds_id = get_active_dataset_id(conn)
        if ds_id is None:
            return {"config": cfg, "items": []}
        run = conn.execute(
            "SELECT id, threshold, cluster_count FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 1",
            (ds_id,),
        ).fetchone()
        if not run:
            return {"config": cfg, "items": []}
        rows = conn.execute(
            """
            SELECT cluster_id, code, title, primary_category, primary_location,
                   complaint_count, frequency_score, urgency_score, geo_impact_score,
                   priority_score, priority_level, priority_reason, min_date, max_date
            FROM clusters
            WHERE run_id = ?
            ORDER BY priority_score DESC, complaint_count DESC
            """,
            (run["id"],),
        ).fetchall()
    cfg["geo_enabled"] = bool(cfg["geo_enabled"])
    return {
        "config": cfg,
        "run_id": int(run["id"]),
        "threshold": float(run["threshold"]),
        "decision_support_notice": (
            "Priority rankings are decision-support recommendations, not automatic final administrative orders."
        ),
        "items": [dict(r) for r in rows],
    }
