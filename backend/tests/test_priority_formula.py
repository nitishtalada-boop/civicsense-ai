from app.services.priority_service import classify_priority, score_clusters


def test_priority_formula_exact_weights():
    drafts = [
        {
            "members": [
                {"urgency": "Critical", "location": "Indiranagar - CMH", "latitude": 12.9719, "longitude": 77.6412}
                for _ in range(10)
            ]
        },
        {
            "members": [
                {"urgency": "Low", "location": "Malleshwaram - Park", "latitude": 13.0031, "longitude": 77.5643}
            ]
        },
    ]
    scored = score_clusters(
        drafts,
        total_complaints=100,
        weights={"frequency": 0.40, "urgency": 0.35, "geographic_impact": 0.25},
        bands={"critical_min": 75.0, "high_min": 55.0, "medium_min": 35.0},
    )
    high, low = scored[0], scored[1]
    expected_high = round(0.40 * high["frequency_score"] + 0.35 * high["urgency_score"] + 0.25 * high["geo_impact_score"], 2)
    expected_low = round(0.40 * low["frequency_score"] + 0.35 * low["urgency_score"] + 0.25 * low["geo_impact_score"], 2)

    assert abs(high["priority_score"] - expected_high) <= 0.02
    assert abs(low["priority_score"] - expected_low) <= 0.02
    assert high["urgency_score"] == 100.0
    assert low["urgency_score"] == 25.0
    assert high["priority_score"] > low["priority_score"]
    assert classify_priority(80.0, {"critical_min": 75, "high_min": 55, "medium_min": 35}) == "Critical"
    assert classify_priority(60.0, {"critical_min": 75, "high_min": 55, "medium_min": 35}) == "High"
    assert classify_priority(40.0, {"critical_min": 75, "high_min": 55, "medium_min": 35}) == "Medium"
    assert classify_priority(20.0, {"critical_min": 75, "high_min": 55, "medium_min": 35}) == "Low"
