import numpy as np

from app.services.clustering_service import run_agglomerative_clustering
from app.services.evaluation_service import compute_exact_metrics


def test_clustering_ignores_ground_truth_labels():
    rng = np.random.default_rng(42)
    embs = rng.normal(size=(8, 16)).astype(np.float32)
    embs /= np.linalg.norm(embs, axis=1, keepdims=True)
    rows_a = [
        {
            "complaint_id": f"C{i}",
            "location": "Indiranagar",
            "latitude": 12.9719 + i * 0.0001,
            "longitude": 77.6412,
            "ground_truth_incident_id": "SAME-FOR-ALL",
        }
        for i in range(8)
    ]
    rows_b = [
        {k: v for k, v in r.items() if k != "ground_truth_incident_id"}
        for r in rows_a
    ]
    labels_a, _, _, _ = run_agglomerative_clustering(embs, rows_a, threshold=0.65)
    labels_b, _, _, _ = run_agglomerative_clustering(embs, rows_b, threshold=0.65)
    assert np.array_equal(labels_a, labels_b)


def test_evaluation_exact_metrics_hand_computed():
    # Ground truth: [G1, G1, G2, G2]
    # Predicted:    [P1, P1, P1, P2]
    # Pairs (6 total):
    #   (0,1): GT=same, PR=same -> TP
    #   (0,2): GT=diff, PR=same -> FP
    #   (0,3): GT=diff, PR=diff -> TN
    #   (1,2): GT=diff, PR=same -> FP
    #   (1,3): GT=diff, PR=diff -> TN
    #   (2,3): GT=same, PR=diff -> FN
    m = compute_exact_metrics(["P1", "P1", "P1", "P2"], ["G1", "G1", "G2", "G2"])
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (1, 2, 1, 2)
    assert m["precision"] == round(1 / 3, 4)
    assert m["recall"] == round(1 / 2, 4)
    # Purity: P1 has {G1:2, G2:1} -> 2; P2 has {G2:1} -> 1; Total = 3/4 = 0.75
    assert m["cluster_purity"] == 0.75
