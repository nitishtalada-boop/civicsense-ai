"""
Vectorized cosine similarity + geo-aware disambiguation engine.

Ensures CivicSense AI does NOT blindly merge identical complaint descriptions
located in physically distinct parts of the city.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.config import (
    DEFAULT_GEO_DECAY_FLOOR,
    DEFAULT_GEO_MAX_RADIUS_M,
    DEFAULT_GEO_SAME_RADIUS_M,
)
from app.services.preprocessing import extract_shared_meaning_tokens
from app.utils.geo import format_distance, haversine_meters, pairwise_haversine_matrix


def normalize_location_key(loc: Optional[str]) -> str:
    if not loc:
        return ""
    return " ".join(loc.lower().replace("-", " ").split())


def extract_ward(location: Optional[str]) -> str:
    if not location:
        return "Unspecified"
    if " - " in location:
        return location.split(" - ", 1)[0].strip()
    return location.strip()


def compute_text_similarity_matrix(embeddings: np.ndarray) -> np.ndarray:
    """Return NxN cosine similarity matrix clipped to [0, 1]."""
    if embeddings.size == 0:
        return np.zeros((0, 0), dtype=np.float32)
    sim = embeddings @ embeddings.T
    sim = np.clip(sim, 0.0, 1.0)
    np.fill_diagonal(sim, 1.0)
    return sim.astype(np.float32)


def compute_geo_adjusted_matrices(
    embeddings: np.ndarray,
    lats: List[Optional[float]],
    lons: List[Optional[float]],
    locations: List[str],
    geo_enabled: bool = True,
    geo_same_radius_m: float = DEFAULT_GEO_SAME_RADIUS_M,
    geo_max_radius_m: float = DEFAULT_GEO_MAX_RADIUS_M,
    decay_floor: float = DEFAULT_GEO_DECAY_FLOOR,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Returns:
      - text_sim: NxN raw cosine similarity [0, 1]
      - eff_sim: NxN geo-adjusted effective similarity [0, 1]
      - distance_m: NxN Haversine meters (NaN where coords missing)
      - valid_geo_pair: NxN boolean mask
    """
    n = len(embeddings)
    text_sim = compute_text_similarity_matrix(embeddings)
    lat_arr = np.array(
        [float(v) if v is not None and math.isfinite(float(v)) else np.nan for v in lats],
        dtype=np.float64,
    )
    lon_arr = np.array(
        [float(v) if v is not None and math.isfinite(float(v)) else np.nan for v in lons],
        dtype=np.float64,
    )
    dist_m, valid_geo_pair = pairwise_haversine_matrix(lat_arr, lon_arr)

    if not geo_enabled or n == 0:
        return text_sim, text_sim.copy(), dist_m, valid_geo_pair

    eff_sim = text_sim.copy()
    span = max(1.0, geo_max_radius_m - geo_same_radius_m)

    # Apply smooth linear decay between same_radius and max_radius
    in_decay = valid_geo_pair & (dist_m > geo_same_radius_m) & (dist_m <= geo_max_radius_m)
    if np.any(in_decay):
        frac = (dist_m[in_decay] - geo_same_radius_m) / span
        factor = 1.0 - frac * (1.0 - decay_floor)
        eff_sim[in_decay] = text_sim[in_decay] * factor

    # Hard separation beyond max radius so distant identical incidents stay distinct
    too_far = valid_geo_pair & (dist_m > geo_max_radius_m)
    eff_sim[too_far] = 0.0

    # Fallback when coordinates are missing on either complaint: compare ward/locality string
    ward_keys = [normalize_location_key(extract_ward(loc)) for loc in locations]
    missing_idx = np.argwhere(~valid_geo_pair)
    for i, j in missing_idx:
        if i == j:
            continue
        wa, wb = ward_keys[i], ward_keys[j]
        if wa and wb and wa != wb and wa != "unspecified" and wb != "unspecified":
            # Different named wards without coordinates -> prevent false merge
            eff_sim[i, j] = text_sim[i, j] * 0.55

    np.fill_diagonal(eff_sim, 1.0)
    return text_sim, np.clip(eff_sim, 0.0, 1.0).astype(np.float32), dist_m, valid_geo_pair


def evaluate_pair(
    text_a: str,
    text_b: str,
    text_similarity: float,
    loc_a: Optional[str],
    loc_b: Optional[str],
    lat_a: Optional[float],
    lon_a: Optional[float],
    lat_b: Optional[float],
    lon_b: Optional[float],
    threshold: float,
    geo_enabled: bool = True,
    geo_same_radius_m: float = DEFAULT_GEO_SAME_RADIUS_M,
    geo_max_radius_m: float = DEFAULT_GEO_MAX_RADIUS_M,
    decay_floor: float = DEFAULT_GEO_DECAY_FLOOR,
) -> Dict:
    dist_m = haversine_meters(lat_a, lon_a, lat_b, lon_b)
    wa = normalize_location_key(extract_ward(loc_a))
    wb = normalize_location_key(extract_ward(loc_b))

    if dist_m is not None:
        if dist_m <= geo_same_radius_m:
            location_status = "same_vicinity"
        elif dist_m <= geo_max_radius_m:
            location_status = "nearby"
        else:
            location_status = "distant"
    else:
        if wa and wb and wa == wb and wa != "unspecified":
            location_status = "same_ward_no_coords"
        elif wa and wb and wa != wb and wa != "unspecified" and wb != "unspecified":
            location_status = "different_ward_no_coords"
        else:
            location_status = "unknown_coords"

    eff_sim = float(max(0.0, min(1.0, text_similarity)))
    if geo_enabled:
        if location_status == "nearby" and dist_m is not None:
            span = max(1.0, geo_max_radius_m - geo_same_radius_m)
            frac = (dist_m - geo_same_radius_m) / span
            eff_sim *= 1.0 - frac * (1.0 - decay_floor)
        elif location_status == "distant":
            eff_sim = 0.0
        elif location_status == "different_ward_no_coords":
            eff_sim *= 0.55

    eff_sim = round(eff_sim, 4)
    raw_sim = round(float(max(0.0, min(1.0, text_similarity))), 4)
    shared = extract_shared_meaning_tokens(text_a, text_b)

    if raw_sim >= max(0.85, threshold):
        if location_status == "distant":
            classification = "Same Issue Description, Different Location"
        else:
            classification = "Strong Semantic Duplicate"
    elif raw_sim >= threshold:
        if location_status == "distant":
            classification = "Similar Text, Physically Distinct"
        else:
            classification = "Likely Duplicate Candidate"
    elif raw_sim >= max(0.55, threshold - 0.15):
        classification = "Moderately Related"
    else:
        classification = "Distinct Complaints"

    if location_status == "distant" and raw_sim >= threshold:
        reason = (
            f"Descriptions are semantically similar ({raw_sim*100:.1f}%), "
            f"but coordinates are {format_distance(dist_m)} apart (>{int(geo_max_radius_m)} m limit). "
            "Kept separate to prevent merging different physical incidents."
        )
    elif location_status == "same_vicinity":
        kw_note = f" Shared key concepts: {', '.join(shared[:5])}." if shared else " Paraphrased meaning captured via embeddings."
        reason = f"Semantic similarity {raw_sim*100:.1f}% within {format_distance(dist_m)}.{kw_note}"
    elif location_status == "nearby":
        reason = (
            f"Semantic similarity {raw_sim*100:.1f}% adjusted for {format_distance(dist_m)} distance "
            f"(effective score {eff_sim*100:.1f}%)."
        )
    elif location_status == "different_ward_no_coords":
        reason = (
            f"Coordinates missing; ward names differ ('{extract_ward(loc_a)}' vs '{extract_ward(loc_b)}'). "
            f"Applied cautious penalty ({eff_sim*100:.1f}%)."
        )
    else:
        kw_note = f" Shared terms: {', '.join(shared[:5])}." if shared else " Assessed from full sentence meaning."
        reason = f"Semantic similarity {raw_sim*100:.1f}% (coordinates unavailable).{kw_note}"

    return {
        "text_similarity": raw_sim,
        "geo_adjusted_score": eff_sim,
        "distance_meters": round(dist_m, 1) if dist_m is not None else None,
        "distance_label": format_distance(dist_m),
        "location_status": location_status,
        "is_duplicate_candidate": eff_sim >= threshold,
        "match_classification": classification,
        "shared_terms": shared,
        "match_reason": reason,
    }
