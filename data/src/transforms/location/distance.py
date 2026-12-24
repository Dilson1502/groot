"""Great-circle distances."""

import numpy as np

EARTH_RADIUS_KM = 6371.0


def distances_km(
    lat_a: np.ndarray, lon_a: np.ndarray, lat_b: np.ndarray, lon_b: np.ndarray
) -> np.ndarray:
    """Distance between each point of A (rows) and of B (columns)."""
    lat_a, lon_a, lat_b, lon_b = (
        np.radians(np.asarray(v, dtype=float)) for v in (lat_a, lon_a, lat_b, lon_b))
    d_lat = lat_a[:, None] - lat_b[None, :]
    d_lon = lon_a[:, None] - lon_b[None, :]
    a = (np.sin(d_lat / 2) ** 2
         + np.cos(lat_a)[:, None] * np.cos(lat_b)[None, :] * np.sin(d_lon / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
