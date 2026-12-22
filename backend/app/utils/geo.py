import math
from typing import Iterable, Optional, Tuple
import numpy as np

EARTH_RADIUS_M = 6371000.0


def haversine_meters(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
) -> Optional[float]:
    """Return great-circle distance in meters, or None if any coordinate is missing."""
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None
    if any(math.isnan(v) for v in (lat1, lon1, lat2, lon2)):
        return None
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_M * c


def pairwise_haversine_matrix(
    lats: np.ndarray, lons: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute NxN Haversine distance matrix (meters) and boolean validity mask.
    Missing values should be NaN in lats/lons.
    """
    valid = np.isfinite(lats) & np.isfinite(lons)
    valid_pair = np.outer(valid, valid)

    safe_lats = np.where(valid, np.radians(lats), 0.0)
    safe_lons = np.where(valid, np.radians(lons), 0.0)

    d_lat = safe_lats[:, None] - safe_lats[None, :]
    d_lon = safe_lons[:, None] - safe_lons[None, :]

    sin_dlat = np.sin(d_lat / 2.0)
    sin_dlon = np.sin(d_lon / 2.0)
    a = sin_dlat ** 2 + np.cos(safe_lats)[:, None] * np.cos(safe_lats)[None, :] * (sin_dlon ** 2)
    a = np.clip(a, 0.0, 1.0)
    c = 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))
    dist = EARTH_RADIUS_M * c
    dist = np.where(valid_pair, dist, np.nan)
    return dist.astype(np.float32), valid_pair


def compute_centroid(coords: Iterable[Tuple[Optional[float], Optional[float]]]) -> Tuple[Optional[float], Optional[float]]:
    valid = [
        (float(lat), float(lon))
        for lat, lon in coords
        if lat is not None and lon is not None and math.isfinite(lat) and math.isfinite(lon)
    ]
    if not valid:
        return None, None
    return (
        round(sum(c[0] for c in valid) / len(valid), 6),
        round(sum(c[1] for c in valid) / len(valid), 6),
    )


def format_distance(meters: Optional[float]) -> str:
    if meters is None or not math.isfinite(meters):
        return "Unknown distance"
    if meters < 1000:
        return f"{int(round(meters))} m"
    return f"{meters / 1000.0:.2f} km"
