"""Converts TopoJSON geometries into coordinate rings."""

import numpy as np

_COLOMBIA_ID = "170"


def country_rings(topology: dict, country_id: str = _COLOMBIA_ID) -> list[list[list[float]]]:
    """Rings [lon, lat] of a country in a Natural Earth topology."""
    countries = topology["objects"]["countries"]["geometries"]
    country = next(c for c in countries if str(c.get("id")) == country_id)
    return topojson_rings(topology, country)


def topojson_rings(topology: dict, geometry: dict) -> list[list[list[float]]]:
    """Converts a TopoJSON geometry into rings.

    Each arc stores differences between integer points; a negative index (~i) means that
    arc i is traversed backwards.
    """
    scale = np.array(topology["transform"]["scale"])
    origin = np.array(topology["transform"]["translate"])

    def arc(index: int) -> np.ndarray:
        points = np.cumsum(topology["arcs"][index if index >= 0 else ~index], axis=0)
        points = points * scale + origin
        return points if index >= 0 else points[::-1]

    polygons = geometry["arcs"]
    if geometry["type"] == "Polygon":
        polygons = [polygons]
    rings = []
    for polygon in polygons:
        for ring in polygon:
            parts = [arc(i) for i in ring]
            points = np.concatenate([parts[0], *(p[1:] for p in parts[1:])])
            rings.append(np.round(points, 3).tolist())
    return rings
