import numpy as np

from app.services.clustering_service import run_agglomerative_clustering


def _unit(vec):
    v = np.array(vec, dtype=np.float32)
    return v / np.linalg.norm(v)


def test_threshold_changes_actual_cluster_membership():
    # Three co-located complaints forming a similarity gradient: ~0.92 and ~0.68
    e0 = _unit([1.0, 0.0, 0.0])
    e1 = _unit([0.92, 0.39, 0.0])   # sim(0,1) ~ 0.92
    e2 = _unit([0.68, 0.73, 0.0])   # sim(0,2) ~ 0.68, sim(1,2) ~ 0.91
    embs = np.vstack([e0, e1, e2])
    rows = [
        {"complaint_id": f"C{i}", "location": "Indiranagar", "latitude": 12.9719, "longitude": 77.6412}
        for i in range(3)
    ]

    l_low, _, _, _ = run_agglomerative_clustering(embs, rows, threshold=0.60, geo_enabled=True)
    l_high, _, _, _ = run_agglomerative_clustering(embs, rows, threshold=0.95, geo_enabled=True)

    assert len(set(l_low)) == 1
    assert len(set(l_high)) == 3
    assert len(set(l_high)) > len(set(l_low))
