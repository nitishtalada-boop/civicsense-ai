"""
Agglomerative Clustering service with geo-aware cosine distance matrix,
interactive threshold recalculation, and run-to-run diff comparison.

IMPORTANT: ground_truth_incident_id is NEVER read or passed into this module.
"""

from __future__ import annotations

import json
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.cluster import AgglomerativeClustering

from app.config import (
    DEFAULT_GEO_MAX_RADIUS_M,
    DEFAULT_GEO_SAME_RADIUS_M,
    DUPLICATE_PAIR_DISPLAY_FLOOR,
    EMBEDDING_MODEL_NAME,
    MAX_STORED_DUPLICATE_PAIRS,
)
from app.database.db import utc_now_iso
from app.services.embedding_service import blob_to_vector, embedding_service, ensure_dataset_embeddings
from app.services.labeling_service import build_cluster_label_and_explanation
from app.services.priority_service import score_clusters
from app.services.similarity_service import compute_geo_adjusted_matrices, evaluate_pair
from app.utils.geo import compute_centroid


def load_config_row(conn) -> Dict:
    row = conn.execute("SELECT * FROM priority_configs WHERE id = 1").fetchone()
    if not row:
        return {
            "frequency_weight": 0.40,
            "urgency_weight": 0.35,
            "geographic_impact_weight": 0.25,
            "critical_min": 75.0,
            "high_min": 55.0,
            "medium_min": 35.0,
            "geo_enabled": 1,
            "geo_same_radius_m": DEFAULT_GEO_SAME_RADIUS_M,
            "geo_max_radius_m": DEFAULT_GEO_MAX_RADIUS_M,
        }
    return dict(row)


def run_agglomerative_clustering(
    embeddings: np.ndarray,
    rows: List[Dict],
    threshold: float,
    geo_enabled: bool = True,
    geo_same_radius_m: float = DEFAULT_GEO_SAME_RADIUS_M,
    geo_max_radius_m: float = DEFAULT_GEO_MAX_RADIUS_M,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Pure clustering function (no DB writes, no ground-truth access).
    Returns (labels, text_sim, eff_sim, dist_m).
    """
    n = len(rows)
    if n == 0:
        return np.array([], dtype=int), np.zeros((0, 0)), np.zeros((0, 0)), np.zeros((0, 0))
    if n == 1:
        return np.array([0], dtype=int), np.ones((1, 1)), np.ones((1, 1)), np.zeros((1, 1))

    text_sim, eff_sim, dist_m, _ = compute_geo_adjusted_matrices(
        embeddings=embeddings,
        lats=[r["latitude"] for r in rows],
        lons=[r["longitude"] for r in rows],
        locations=[r["location"] for r in rows],
        geo_enabled=geo_enabled,
        geo_same_radius_m=geo_same_radius_m,
        geo_max_radius_m=geo_max_radius_m,
    )

    distance_matrix = np.clip(1.0 - eff_sim, 0.0, 1.0)
    np.fill_diagonal(distance_matrix, 0.0)
    distance_threshold = float(max(0.01, min(0.99, 1.0 - threshold)))

    model = AgglomerativeClustering(
        n_clusters=None,
        metric="precomputed",
        linkage="average",
        distance_threshold=distance_threshold,
    )
    labels = model.fit_predict(distance_matrix)
    return labels, text_sim, eff_sim, dist_m


def _build_duplicate_pairs_to_store(
    rows: List[Dict],
    labels: np.ndarray,
    text_sim: np.ndarray,
    eff_sim: np.ndarray,
    dist_m: np.ndarray,
    threshold: float,
    geo_enabled: bool,
    geo_same_radius_m: float,
    geo_max_radius_m: float,
) -> Tuple[int, List[Tuple]]:
    n = len(rows)
    if n < 2:
        return 0, []

    iu_r, iu_c = np.triu_indices(n, k=1)
    # Count exact duplicate candidates (geo-adjusted >= threshold)
    cand_mask = eff_sim[iu_r, iu_c] >= threshold
    total_dup_candidates = int(np.sum(cand_mask))

    # Keep pairs interesting for the UI: either high text similarity OR duplicate candidate
    keep_mask = (text_sim[iu_r, iu_c] >= max(DUPLICATE_PAIR_DISPLAY_FLOOR, threshold - 0.15)) | cand_mask
    kr = iu_r[keep_mask]
    kc = iu_c[keep_mask]
    # Sort descending by text_similarity so both true duplicates AND geo-blocked twins show at the top!
    sort_order = np.argsort(text_sim[kr, kc])[::-1][:MAX_STORED_DUPLICATE_PAIRS]

    pair_rows: List[Tuple] = []
    for pos in sort_order:
        i, j = int(kr[pos]), int(kc[pos])
        ra, rb = rows[i], rows[j]
        ev = evaluate_pair(
            text_a=f"{ra['title']} {ra['description']}",
            text_b=f"{rb['title']} {rb['description']}",
            text_similarity=float(text_sim[i, j]),
            loc_a=ra["location"],
            loc_b=rb["location"],
            lat_a=ra["latitude"],
            lon_a=ra["longitude"],
            lat_b=rb["latitude"],
            lon_b=rb["longitude"],
            threshold=threshold,
            geo_enabled=geo_enabled,
            geo_same_radius_m=geo_same_radius_m,
            geo_max_radius_m=geo_max_radius_m,
        )
        pair_rows.append((
            ra["complaint_id"],
            rb["complaint_id"],
            ev["text_similarity"],
            ev["distance_meters"],
            ev["geo_adjusted_score"],
            ev["location_status"],
            1 if int(labels[i]) == int(labels[j]) else 0,
            1 if ev["is_duplicate_candidate"] else 0,
            ev["match_reason"],
        ))

    return total_dup_candidates, pair_rows


def execute_clustering_run(
    conn,
    dataset_id: int,
    threshold: float,
    geo_enabled: Optional[bool] = None,
    geo_same_radius_m: Optional[float] = None,
    geo_max_radius_m: Optional[float] = None,
    ensure_embeddings: bool = True,
) -> Dict:
    t0 = time.perf_counter()
    cfg = load_config_row(conn)

    use_geo = bool(cfg["geo_enabled"]) if geo_enabled is None else bool(geo_enabled)
    same_r = float(cfg["geo_same_radius_m"]) if geo_same_radius_m is None else float(geo_same_radius_m)
    max_r = float(cfg["geo_max_radius_m"]) if geo_max_radius_m is None else float(geo_max_radius_m)
    if max_r < same_r:
        max_r = same_r + 100.0

    newly_encoded = 0
    if ensure_embeddings:
        newly_encoded, _ = ensure_dataset_embeddings(conn, dataset_id, embedding_service)

    # STRICT LEAKAGE FIREWALL: do NOT SELECT ground_truth_incident_id here!
    raw_rows = conn.execute(
        """
        SELECT complaint_id, title, description, cleaned_text, category,
               location, landmark, latitude, longitude, submitted_date,
               urgency, embedding_blob
        FROM complaints
        WHERE dataset_id = ?
        ORDER BY complaint_id
        """,
        (dataset_id,),
    ).fetchall()

    if not raw_rows:
        raise ValueError("No complaints found in the active dataset. Upload a CSV or seed demo data first.")

    rows = [dict(r) for r in raw_rows]
    vecs = []
    for r in rows:
        vec = blob_to_vector(r["embedding_blob"], expected_dim=0)
        if vec is None:
            raise ValueError(
                f"Complaint {r['complaint_id']} is missing a cached embedding. Run embedding generation first."
            )
        vecs.append(vec)
    embeddings = np.vstack(vecs).astype(np.float32)

    labels, text_sim, eff_sim, dist_m = run_agglomerative_clustering(
        embeddings=embeddings,
        rows=rows,
        threshold=threshold,
        geo_enabled=use_geo,
        geo_same_radius_m=same_r,
        geo_max_radius_m=max_r,
    )

    # Build cluster drafts
    groups: Dict[int, List[int]] = {}
    for idx, lbl in enumerate(labels):
        groups.setdefault(int(lbl), []).append(idx)

    drafts: List[Dict] = []
    for _, member_indices in groups.items():
        member_rows = [rows[i] for i in member_indices]
        sub_text_sim = text_sim[np.ix_(member_indices, member_indices)]
        sub_eff_sim = eff_sim[np.ix_(member_indices, member_indices)]
        (
            medoid_local,
            title,
            summary,
            primary_cat,
            primary_loc,
            affected_locs,
            avg_sim,
            explain,
        ) = build_cluster_label_and_explanation(
            member_rows=member_rows,
            sub_text_sim=sub_text_sim,
            sub_eff_sim=sub_eff_sim,
            threshold=threshold,
            geo_enabled=use_geo,
        )
        c_lat, c_lng = compute_centroid([(m["latitude"], m["longitude"]) for m in member_rows])
        dates = sorted([m["submitted_date"] for m in member_rows if m["submitted_date"]])
        member_sims = [float(sub_text_sim[local_i, medoid_local]) for local_i in range(len(member_indices))]

        drafts.append({
            "members": member_rows,
            "member_sims": member_sims,
            "representative_complaint_id": member_rows[medoid_local]["complaint_id"],
            "title": title,
            "summary": summary,
            "primary_category": primary_cat,
            "primary_location": primary_loc,
            "affected_locations": affected_locs,
            "center_lat": c_lat,
            "center_lng": c_lng,
            "avg_similarity": avg_sim,
            "min_date": dates[0] if dates else None,
            "max_date": dates[-1] if dates else None,
            "explainability": explain,
        })

    # Score priorities with configured weights
    weights = {
        "frequency": cfg["frequency_weight"],
        "urgency": cfg["urgency_weight"],
        "geographic_impact": cfg["geographic_impact_weight"],
    }
    bands = {
        "critical_min": cfg["critical_min"],
        "high_min": cfg["high_min"],
        "medium_min": cfg["medium_min"],
    }
    drafts = score_clusters(drafts, total_complaints=len(rows), weights=weights, bands=bands)
    # Sort descending by priority_score, then complaint_count
    drafts.sort(key=lambda d: (d["priority_score"], len(d["members"])), reverse=True)

    multi_count = sum(1 for d in drafts if len(d["members"]) >= 2)
    singleton_count = sum(1 for d in drafts if len(d["members"]) == 1)
    avg_size = round(len(rows) / max(1, len(drafts)), 2)

    total_dup_pairs, pair_tuples = _build_duplicate_pairs_to_store(
        rows=rows,
        labels=labels,
        text_sim=text_sim,
        eff_sim=eff_sim,
        dist_m=dist_m,
        threshold=threshold,
        geo_enabled=use_geo,
        geo_same_radius_m=same_r,
        geo_max_radius_m=max_r,
    )

    duration_ms = int((time.perf_counter() - t0) * 1000)

    # Persist run snapshot
    cur = conn.execute(
        """
        INSERT INTO clustering_runs (
            dataset_id, threshold, geo_enabled, geo_same_radius_m, geo_max_radius_m,
            linkage, total_complaints, cluster_count, multi_complaint_clusters,
            singleton_count, duplicate_pair_count, avg_cluster_size, duration_ms,
            model_name, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            dataset_id,
            round(float(threshold), 3),
            1 if use_geo else 0,
            same_r,
            max_r,
            "average",
            len(rows),
            len(drafts),
            multi_count,
            singleton_count,
            total_dup_pairs,
            avg_size,
            duration_ms,
            EMBEDDING_MODEL_NAME,
            utc_now_iso(),
        ),
    )
    run_id = int(cur.lastrowid)

    cluster_insert = []
    member_insert = []
    for idx, d in enumerate(drafts, start=1):
        code = f"CL-{idx:03d}"
        cid = f"R{run_id}-{code}"
        cluster_insert.append((
            cid,
            run_id,
            code,
            d["representative_complaint_id"],
            d["title"],
            d["summary"],
            d["primary_category"],
            d["primary_location"],
            json.dumps(d["affected_locations"]),
            d["center_lat"],
            d["center_lng"],
            len(d["members"]),
            d["avg_similarity"],
            d["min_date"],
            d["max_date"],
            d["frequency_score"],
            d["urgency_score"],
            d["geo_impact_score"],
            d["priority_score"],
            d["priority_level"],
            d["priority_reason"],
            json.dumps(d["explainability"]),
        ))
        for m, sim_val in zip(d["members"], d["member_sims"]):
            member_insert.append((run_id, cid, m["complaint_id"], round(sim_val, 4)))

    conn.executemany(
        """
        INSERT INTO clusters (
            cluster_id, run_id, code, representative_complaint_id, title, summary,
            primary_category, primary_location, affected_locations_json, center_lat, center_lng,
            complaint_count, avg_similarity, min_date, max_date,
            frequency_score, urgency_score, geo_impact_score, priority_score,
            priority_level, priority_reason, explainability_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        cluster_insert,
    )
    conn.executemany(
        """
        INSERT INTO cluster_members (run_id, cluster_id, complaint_id, similarity_to_medoid)
        VALUES (?, ?, ?, ?)
        """,
        member_insert,
    )
    if pair_tuples:
        conn.executemany(
            """
            INSERT INTO duplicate_pairs (
                run_id, complaint_a_id, complaint_b_id, text_similarity, distance_meters,
                geo_adjusted_score, location_status, same_cluster, is_duplicate_candidate, match_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [(run_id, *pt) for pt in pair_tuples],
        )

    # Keep only the most recent 12 runs per dataset so SQLite stays nimble
    conn.execute(
        """
        DELETE FROM clustering_runs
        WHERE dataset_id = ? AND id NOT IN (
            SELECT id FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 12
        )
        """,
        (dataset_id, dataset_id),
    )

    run_summary = dict(conn.execute("SELECT * FROM clustering_runs WHERE id = ?", (run_id,)).fetchone())
    run_summary["newly_encoded"] = newly_encoded
    run_summary["comparison"] = compare_last_two_runs(conn, dataset_id, current_run_id=run_id)
    return run_summary


def compare_last_two_runs(
    conn, dataset_id: int, current_run_id: Optional[int] = None, previous_run_id: Optional[int] = None
) -> Optional[Dict]:
    if current_run_id is None:
        rows = conn.execute(
            "SELECT * FROM clustering_runs WHERE dataset_id = ? ORDER BY id DESC LIMIT 2",
            (dataset_id,),
        ).fetchall()
        if len(rows) < 2:
            return None
        cur_run, prev_run = dict(rows[0]), dict(rows[1])
    else:
        cur_row = conn.execute("SELECT * FROM clustering_runs WHERE id = ?", (current_run_id,)).fetchone()
        if not cur_row:
            return None
        cur_run = dict(cur_row)
        if previous_run_id:
            prev_row = conn.execute("SELECT * FROM clustering_runs WHERE id = ?", (previous_run_id,)).fetchone()
        else:
            prev_row = conn.execute(
                "SELECT * FROM clustering_runs WHERE dataset_id = ? AND id < ? ORDER BY id DESC LIMIT 1",
                (dataset_id, current_run_id),
            ).fetchone()
        if not prev_row:
            return None
        prev_run = dict(prev_row)

    # Compute exact complaint reassignment count between runs
    prev_map = {
        r["complaint_id"]: r["cluster_id"]
        for r in conn.execute("SELECT complaint_id, cluster_id FROM cluster_members WHERE run_id = ?", (prev_run["id"],)).fetchall()
    }
    cur_map = {
        r["complaint_id"]: r["cluster_id"]
        for r in conn.execute("SELECT complaint_id, cluster_id FROM cluster_members WHERE run_id = ?", (cur_run["id"],)).fetchall()
    }
    # Count complaints whose neighbor co-membership set changed
    prev_sets: Dict[str, set] = {}
    for cid, cl in prev_map.items():
        prev_sets.setdefault(cl, set()).add(cid)
    cur_sets: Dict[str, set] = {}
    for cid, cl in cur_map.items():
        cur_sets.setdefault(cl, set()).add(cid)

    changed_membership = 0
    for cid in cur_map:
        if cid in prev_map:
            if prev_sets.get(prev_map[cid]) != cur_sets.get(cur_map[cid]):
                changed_membership += 1

    return {
        "previous_run": {
            "id": prev_run["id"],
            "threshold": prev_run["threshold"],
            "cluster_count": prev_run["cluster_count"],
            "multi_complaint_clusters": prev_run["multi_complaint_clusters"],
            "singleton_count": prev_run["singleton_count"],
            "duplicate_pair_count": prev_run["duplicate_pair_count"],
            "avg_cluster_size": prev_run["avg_cluster_size"],
            "geo_enabled": bool(prev_run["geo_enabled"]),
        },
        "current_run": {
            "id": cur_run["id"],
            "threshold": cur_run["threshold"],
            "cluster_count": cur_run["cluster_count"],
            "multi_complaint_clusters": cur_run["multi_complaint_clusters"],
            "singleton_count": cur_run["singleton_count"],
            "duplicate_pair_count": cur_run["duplicate_pair_count"],
            "avg_cluster_size": cur_run["avg_cluster_size"],
            "geo_enabled": bool(cur_run["geo_enabled"]),
        },
        "deltas": {
            "threshold": round(cur_run["threshold"] - prev_run["threshold"], 3),
            "cluster_count": cur_run["cluster_count"] - prev_run["cluster_count"],
            "multi_complaint_clusters": cur_run["multi_complaint_clusters"] - prev_run["multi_complaint_clusters"],
            "singleton_count": cur_run["singleton_count"] - prev_run["singleton_count"],
            "duplicate_pair_count": cur_run["duplicate_pair_count"] - prev_run["duplicate_pair_count"],
            "avg_cluster_size": round(cur_run["avg_cluster_size"] - prev_run["avg_cluster_size"], 2),
            "complaints_regrouped": changed_membership,
        },
    }
