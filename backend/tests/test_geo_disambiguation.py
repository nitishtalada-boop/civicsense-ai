import numpy as np

from app.services.clustering_service import run_agglomerative_clustering
from app.services.similarity_service import evaluate_pair


def test_identical_text_distant_locations_never_merge():
    # Two identical embeddings representing identical complaint wording
    emb = np.array([[0.6, 0.8], [0.6, 0.8]], dtype=np.float32)
    rows = [
        {
            "complaint_id": "A",
            "location": "Yelahanka - Main Signal",
            "latitude": 13.1007,
            "longitude": 77.5963,
        },
        {
            "complaint_id": "B",
            "location": "Electronic City - Konappana Signal",
            "latitude": 12.8456,
            "longitude": 77.6603,
        },
    ]
    labels, text_sim, eff_sim, dist_m = run_agglomerative_clustering(
        embeddings=emb,
        rows=rows,
        threshold=0.60,
        geo_enabled=True,
        geo_same_radius_m=400.0,
        geo_max_radius_m=1500.0,
    )
    assert float(text_sim[0, 1]) > 0.99
    assert float(eff_sim[0, 1]) == 0.0
    assert float(dist_m[0, 1]) > 20000.0
    assert int(labels[0]) != int(labels[1])


def test_identical_text_same_vicinity_does_merge():
    emb = np.array([[0.6, 0.8], [0.6, 0.8]], dtype=np.float32)
    rows = [
        {"complaint_id": "A", "location": "Indiranagar - CMH", "latitude": 12.9719, "longitude": 77.6412},
        {"complaint_id": "B", "location": "Indiranagar - CMH Metro", "latitude": 12.9724, "longitude": 77.6415},
    ]
    labels, _, eff_sim, _ = run_agglomerative_clustering(
        embeddings=emb, rows=rows, threshold=0.75, geo_enabled=True
    )
    assert float(eff_sim[0, 1]) > 0.99
    assert int(labels[0]) == int(labels[1])


def test_missing_coords_different_ward_penalized():
    ev = evaluate_pair(
        text_a="Large pothole on road",
        text_b="Large pothole on road",
        text_similarity=0.95,
        loc_a="Indiranagar - 100ft Rd",
        loc_b="Whitefield - Hope Farm",
        lat_a=None, lon_a=None, lat_b=None, lon_b=None,
        threshold=0.75,
        geo_enabled=True,
    )
    assert ev["location_status"] == "different_ward_no_coords"
    assert ev["distance_meters"] is None
    assert ev["geo_adjusted_score"] < 0.75
    assert ev["is_duplicate_candidate"] is False
