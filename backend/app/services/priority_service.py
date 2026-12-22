"""
Transparent multi-factor Priority Intelligence Engine.

Formula (all factors normalized to 0-100):
  Priority Score = (w_freq * Frequency) + (w_urg * Urgency) + (w_geo * Geographic Impact)

Default proposed prototype weights (configurable):
  Frequency: 0.40 | Urgency: 0.35 | Geographic Impact: 0.25

Explicit note: priority scores are decision-support recommendations,
NOT automatic final administrative decisions.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

from app.config import DEFAULT_PRIORITY_BANDS, DEFAULT_PRIORITY_WEIGHTS, URGENCY_SCORES
from app.services.similarity_service import extract_ward


def classify_priority(score: float, bands: Dict[str, float]) -> str:
    if score >= bands.get("critical_min", DEFAULT_PRIORITY_BANDS["critical_min"]):
        return "Critical"
    if score >= bands.get("high_min", DEFAULT_PRIORITY_BANDS["high_min"]):
        return "High"
    if score >= bands.get("medium_min", DEFAULT_PRIORITY_BANDS["medium_min"]):
        return "Medium"
    return "Low"


def compute_frequency_scores(counts: List[int]) -> List[float]:
    """
    Log-smoothed normalization to 0-100 so singletons remain visibly low (~0-10)
    while multi-report incidents spread smoothly across the scale.
    """
    if not counts:
        return []
    max_c = max(counts)
    if max_c <= 1:
        return [10.0 for _ in counts]
    denom = math.log1p(max_c) - math.log1p(1)
    scores = []
    for c in counts:
        norm = (math.log1p(max(1, c)) - math.log1p(1)) / denom
        scores.append(round(10.0 + 90.0 * norm, 2))
    return scores


def compute_urgency_score(member_urgencies: List[str]) -> float:
    if not member_urgencies:
        return 50.0
    vals = [URGENCY_SCORES.get(u.capitalize(), 50.0) for u in member_urgencies]
    return round(sum(vals) / len(vals), 2)


def compute_geo_impact_score(
    locations: List[str],
    coords: List[Tuple[float | None, float | None]],
    total_dataset_complaints: int,
) -> float:
    """
    Normalized 0-100 geographic impact factor reflecting:
      - Number of distinct affected landmarks/streets inside cluster
      - Spatial spread / footprint (distinct coordinates)
      - Whether cluster concentrates across a meaningful share of ward reports
    """
    if not locations:
        return 0.0
    unique_locs = len({loc.strip().lower() for loc in locations if loc})
    unique_wards = len({extract_ward(loc).lower() for loc in locations if loc})
    valid_coords = [
        (float(lat), float(lon))
        for lat, lon in coords
        if lat is not None and lon is not None and math.isfinite(float(lat)) and math.isfinite(float(lon))
    ]

    # Footprint score from max spread in meters (capped at 1200m for single incident)
    spread_score = 20.0
    if len(valid_coords) >= 2:
        lats = [c[0] for c in valid_coords]
        lons = [c[1] for c in valid_coords]
        d_lat_m = (max(lats) - min(lats)) * 111_320.0
        d_lon_m = (max(lons) - min(lons)) * 111_320.0 * math.cos(math.radians(sum(lats) / len(lats)))
        diag_m = math.hypot(d_lat_m, d_lon_m)
        spread_score = min(100.0, 20.0 + (diag_m / 600.0) * 80.0)

    loc_breadth = min(100.0, 25.0 + (unique_locs - 1) * 20.0 + (unique_wards - 1) * 25.0)
    volume_share = min(100.0, (len(locations) / max(10, total_dataset_complaints * 0.035)) * 100.0)

    score = 0.45 * spread_score + 0.30 * loc_breadth + 0.25 * volume_share
    return round(min(100.0, max(5.0, score)), 2)


def score_clusters(
    cluster_drafts: List[Dict],
    total_complaints: int,
    weights: Dict[str, float] | None = None,
    bands: Dict[str, float] | None = None,
) -> List[Dict]:
    w = weights or DEFAULT_PRIORITY_WEIGHTS
    b = bands or DEFAULT_PRIORITY_BANDS
    wf = float(w.get("frequency", 0.40))
    wu = float(w.get("urgency", 0.35))
    wg = float(w.get("geographic_impact", 0.25))
    w_sum = wf + wu + wg
    if w_sum <= 0:
        wf, wu, wg = 0.40, 0.35, 0.25
    else:
        wf, wu, wg = wf / w_sum, wu / w_sum, wg / w_sum

    counts = [len(d["members"]) for d in cluster_drafts]
    freq_scores = compute_frequency_scores(counts)

    for draft, freq_score in zip(cluster_drafts, freq_scores):
        members = draft["members"]
        urg_score = compute_urgency_score([m["urgency"] for m in members])
        geo_score = compute_geo_impact_score(
            [m["location"] for m in members],
            [(m["latitude"], m["longitude"]) for m in members],
            total_complaints,
        )
        final_score = round(wf * freq_score + wu * urg_score + wg * geo_score, 2)
        level = classify_priority(final_score, b)

        # Build concise explanation identifying dominant contributor
        contribs = [
            ("complaint frequency", wf * freq_score, f"{len(members)} report(s)"),
            ("urgency severity", wu * urg_score, f"avg {urg_score:.0f}/100"),
            ("geographic impact", wg * geo_score, f"{geo_score:.0f}/100 footprint"),
        ]
        contribs.sort(key=lambda x: x[1], reverse=True)
        lead = contribs[0]
        draft["frequency_score"] = freq_score
        draft["urgency_score"] = urg_score
        draft["geo_impact_score"] = geo_score
        draft["priority_score"] = final_score
        draft["priority_level"] = level
        draft["priority_reason"] = (
            f"Classified {level} ({final_score:.1f}/100), led by {lead[0]} "
            f"({lead[2]}, +{lead[1]:.1f} pts). Formula: "
            f"{wf:.2f}×{freq_score:.1f} + {wu:.2f}×{urg_score:.1f} + {wg:.2f}×{geo_score:.1f}."
        )

    return cluster_drafts
