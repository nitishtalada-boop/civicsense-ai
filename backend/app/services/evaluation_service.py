"""
Isolated ground-truth evaluation service.

Uses ground_truth_incident_id ONLY to score already-computed clustering outputs
or duplicate predictions. Never feeds labels back into the model.

Computes exact:
  - Precision, Recall, F1-score over all unordered pairs (i < j)
  - Full TP / FP / FN / TN confusion matrix
  - Cluster Purity: (1/N) * sum_k max_j |c_k ∩ g_j|
  - Per-category breakdown and honest model limitation notes
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from typing import Dict, List

import numpy as np

from app.database.db import utc_now_iso
from app.services.embedding_service import blob_to_vector
from app.services.similarity_service import compute_geo_adjusted_matrices


def compute_exact_metrics(
    pred_labels: List[str],
    gt_labels: List[str],
    pred_pair_matrix: np.ndarray | None = None,
) -> Dict:
    """
    Vectorized exact pair metrics across all N*(N-1)/2 unordered pairs.
    If pred_pair_matrix is supplied (boolean NxN), uses it for pairwise prediction;
    otherwise uses cluster co-membership (pred_labels[i] == pred_labels[j]).
    """
    n = len(gt_labels)
    if n < 2:
        raise ValueError("At least 2 labeled complaints are required for evaluation.")

    # Map labels to integer IDs for fast matrix comparison
    gt_map = {lbl: idx for idx, lbl in enumerate(sorted(set(gt_labels)))}
    gt_arr = np.array([gt_map[l] for l in gt_labels], dtype=np.int32)

    pr_map = {lbl: idx for idx, lbl in enumerate(sorted(set(pred_labels)))}
    pr_arr = np.array([pr_map[l] for l in pred_labels], dtype=np.int32)

    iu_r, iu_c = np.triu_indices(n, k=1)
    y_true = gt_arr[iu_r] == gt_arr[iu_c]
    if pred_pair_matrix is not None:
        y_pred = pred_pair_matrix[iu_r, iu_c].astype(bool)
    else:
        y_pred = pr_arr[iu_r] == pr_arr[iu_c]

    tp = int(np.sum(y_true & y_pred))
    fp = int(np.sum(~y_true & y_pred))
    fn = int(np.sum(y_true & ~y_pred))
    tn = int(np.sum(~y_true & ~y_pred))

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Cluster Purity computed against predicted cluster membership
    clusters: Dict[str, Counter] = defaultdict(Counter)
    for p, g in zip(pred_labels, gt_labels):
        clusters[p][g] += 1
    dominant_sum = sum(cnt.most_common(1)[0][1] for cnt in clusters.values())
    purity = dominant_sum / n

    return {
        "labeled_count": n,
        "total_pairs": int(len(iu_r)),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "cluster_purity": round(purity, 4),
        "predicted_clusters": len(clusters),
        "ground_truth_incidents": len(gt_map),
    }


def run_evaluation(conn, run_id: int, eval_mode: str = "cluster_co_membership") -> Dict:
    run = conn.execute("SELECT * FROM clustering_runs WHERE id = ?", (run_id,)).fetchone()
    if not run:
        raise ValueError(f"Clustering run {run_id} not found.")
    run_dict = dict(run)

    rows = conn.execute(
        """
        SELECT c.complaint_id, c.category, c.location, c.latitude, c.longitude,
               c.ground_truth_incident_id, c.embedding_blob, cm.cluster_id
        FROM cluster_members cm
        JOIN complaints c ON c.complaint_id = cm.complaint_id
        WHERE cm.run_id = ?
        ORDER BY c.complaint_id
        """,
        (run_id,),
    ).fetchall()

    dataset_size = len(rows)
    labeled = [
        dict(r)
        for r in rows
        if r["ground_truth_incident_id"] is not None and str(r["ground_truth_incident_id"]).strip() != ""
    ]
    if len(labeled) < 2:
        raise ValueError(
            "Evaluation requires at least 2 complaints with ground_truth_incident_id labels."
        )

    pred_labels = [r["cluster_id"] for r in labeled]
    gt_labels = [str(r["ground_truth_incident_id"]).strip() for r in labeled]

    pair_matrix = None
    if eval_mode == "pairwise_threshold":
        vecs = np.vstack([blob_to_vector(r["embedding_blob"], expected_dim=0) for r in labeled]).astype(np.float32)
        _, eff_sim, _, _ = compute_geo_adjusted_matrices(
            embeddings=vecs,
            lats=[r["latitude"] for r in labeled],
            lons=[r["longitude"] for r in labeled],
            locations=[r["location"] for r in labeled],
            geo_enabled=bool(run_dict["geo_enabled"]),
            geo_same_radius_m=float(run_dict["geo_same_radius_m"]),
            geo_max_radius_m=float(run_dict["geo_max_radius_m"]),
        )
        pair_matrix = eff_sim >= float(run_dict["threshold"])

    metrics = compute_exact_metrics(pred_labels, gt_labels, pred_pair_matrix=pair_matrix)

    # Identify worst split/merge error examples honestly for transparency
    gt_to_clusters: Dict[str, Counter] = defaultdict(Counter)
    cluster_to_gts: Dict[str, Counter] = defaultdict(Counter)
    for r in labeled:
        gt = str(r["ground_truth_incident_id"]).strip()
        cl = r["cluster_id"]
        gt_to_clusters[gt][cl] += 1
        cluster_to_gts[cl][gt] += 1

    split_incidents = sum(1 for g, ctrs in gt_to_clusters.items() if len(ctrs) > 1)
    mixed_clusters = sum(1 for cl, ctrs in cluster_to_gts.items() if len(ctrs) > 1)

    details = {
        "eval_mode": eval_mode,
        "split_ground_truth_incidents": split_incidents,
        "mixed_predicted_clusters": mixed_clusters,
        "geo_enabled": bool(run_dict["geo_enabled"]),
        "geo_max_radius_m": float(run_dict["geo_max_radius_m"]),
        "metric_definitions": {
            "precision": "TP / (TP + FP) — share of predicted duplicate pairs that truly belong to the same incident.",
            "recall": "TP / (TP + FN) — share of actual same-incident pairs successfully detected.",
            "f1_score": "Harmonic mean of Precision and Recall.",
            "cluster_purity": "(1/N) × Σ max_j |Cluster_k ∩ GroundTruth_j| — average dominance of the true incident inside each cluster.",
        },
        "limitations": [
            "Evaluation uses synthetic demonstration labels when no external labeled municipal dataset is uploaded.",
            "all-MiniLM-L6-v2 is a general-purpose English model; local slang or non-English complaints may reduce recall.",
            "Records missing latitude/longitude fall back to ward-name matching, which is coarser than GPS proximity.",
            "Average-linkage Agglomerative Clustering is sensitive to the chosen similarity threshold; explore trade-offs across 0.60–0.90.",
        ],
    }

    cur = conn.execute(
        """
        INSERT INTO evaluation_runs (
            run_id, eval_mode, dataset_size, labeled_count, total_pairs,
            threshold, precision, recall, f1_score, cluster_purity,
            tp, fp, fn, tn, details_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id,
            eval_mode,
            dataset_size,
            metrics["labeled_count"],
            metrics["total_pairs"],
            float(run_dict["threshold"]),
            metrics["precision"],
            metrics["recall"],
            metrics["f1_score"],
            metrics["cluster_purity"],
            metrics["tp"],
            metrics["fp"],
            metrics["fn"],
            metrics["tn"],
            json.dumps(details),
            utc_now_iso(),
        ),
    )
    eval_id = int(cur.lastrowid)
    saved = dict(conn.execute("SELECT * FROM evaluation_runs WHERE id = ?", (eval_id,)).fetchone())
    saved["details"] = details
    return saved
