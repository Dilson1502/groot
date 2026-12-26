"""Compute great-circle distances."""

import numpy as np
import numpy.typing as npt

EARTH_RADIUS_KM = 6371.0


def compute_distances_km(
    lat_a: npt.ArrayLike,
    lon_a: npt.ArrayLike,
    lat_b: npt.ArrayLike,
    lon_b: npt.ArrayLike,
) -> np.ndarray:
    """Compute the great-circle distance between two groups of points.

    Args:
        lat_a: Latitudes of the first group.
        lon_a: Longitudes of the first group.
        lat_b: Latitudes of the second group.
        lon_b: Longitudes of the second group.

    Returns:
        Kilometers, with the first group as rows and the second as columns.
    """
    lat_a, lon_a, lat_b, lon_b = (
        np.radians(np.asarray(v, dtype=float))
        for v in (lat_a, lon_a, lat_b, lon_b)
    )
    d_lat = lat_a[:, None] - lat_b[None, :]
    d_lon = lon_a[:, None] - lon_b[None, :]
    a = (
        np.sin(d_lat / 2) ** 2
        + np.cos(lat_a)[:, None]
        * np.cos(lat_b)[None, :]
        * np.sin(d_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
