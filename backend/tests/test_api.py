"""Test the API from the outside."""

import http

from fastapi import testclient
import httpx
import pytest
from tests import conftest

_API = "/api/v1"
_ASSESSMENT = f"{_API}/assessment"
_HEALTH = f"{_API}/health"
_METADATA = f"{_API}/metadata"
_MUNICIPALITIES = f"{_API}/municipalities"


def _assess(
    client: testclient.TestClient,
    lat: float,
    lon: float,
    crop: str = "coffee",
    **chosen: str,
) -> httpx.Response:
    """Request the assessment of a site.

    Args:
        client: Client of the API.
        lat: Latitude in decimal degrees.
        lon: Longitude in decimal degrees.
        crop: Crop.
        **chosen: Code of the municipality, if one was chosen.

    Returns:
        The response.
    """
    body = {"lat": lat, "lon": lon, "crop": crop, **chosen}
    return client.post(_ASSESSMENT, json=body)


def test_classifies_a_zone_in_every_period(
    client: testclient.TestClient,
) -> None:
    body = _assess(client, 5.2, -75).json()
    assert body["status"] == "classified"
    assert {p: z["yield_class"] for p, z in body["zone"].items()} == {
        "old": "low",
        "new": "high",
        "all": "medium",
    }
    assert body["zone"]["new"]["mean_t_ha"] == pytest.approx(1.32)
    assert body["neighbor_elevation"] == {"min_m": 1500, "max_m": 1509}
    assert body["crop_record"]["history"][0]["flag"] == "no_harvest"
    assert [year["year"] for year in body["forecast"]] == [2026, 2027]
    assert body["forecast"][0] == {
        "year": 2026,
        "low_t_ha": 0.8,
        "inner_low_t_ha": 1,
        "yield_t_ha": 1.1,
        "inner_high_t_ha": 1.2,
        "high_t_ha": 1.4,
    }


def test_the_forecast_comes_with_its_test_in_past_years(
    client: testclient.TestClient,
) -> None:
    predicted = _assess(client, 5.2, -75, "coffee").json()["forecast"]
    validation = client.get(_METADATA).json()["crops"]["coffee"]
    tested = validation["forecast"]["years"]
    assert [y["coverage_pct"] for y in tested] == [79, 78]
    assert [y["year"] for y in tested] == [y["year"] for y in predicted]


def test_the_comparison_comes_with_how_often_the_favorite_won(
    client: testclient.TestClient,
) -> None:
    validation = client.get(_METADATA).json()["crops"]["coffee"]
    first, second = validation["forecast"]["years"]
    assert second["comparison"] is None
    assert first["comparison"]["favorite_supported"]
    assert not first["comparison"]["ceiling_supported"]
    assert first["comparison"]["odds"][1] == {
        "min_gap_pct": 40,
        "win_pct": 75,
        "tie_pct": 2,
        "verdict": "clear",
    }


def test_the_chosen_municipality_rules_over_the_nearest_one(
    client: testclient.TestClient,
) -> None:
    nearest = _assess(client, 5.2, -75).json()
    assert nearest["municipality"]["code"] == "05004"
    chosen = _assess(client, 5.2, -75, municipality="05009").json()
    assert chosen["municipality"]["code"] == "05009"
    assert chosen["municipality"]["distance_km"] == pytest.approx(27.8, abs=0.1)
    assert chosen["nearest_with_crop"]["code"] == "05004"
    # Expect its forecast, not the one of the nearest seat.
    assert nearest["forecast"][0]["yield_t_ha"] == pytest.approx(1.1)
    assert chosen["forecast"][0]["yield_t_ha"] == pytest.approx(1.15)
    # Expect the zone to be still that of the point.
    assert chosen["zone"] == nearest["zone"]


def test_rejects_an_unknown_municipality(
    client: testclient.TestClient,
) -> None:
    body = _assess(client, 5.2, -75, municipality="99999").json()
    assert body["status"] == "invalid_site"
    assert body["code"] == "unknown_municipality"


def test_does_not_classify_far_from_the_data(
    client: testclient.TestClient,
) -> None:
    body = _assess(client, 0, -70).json()
    assert body["status"] == "too_far"
    assert body["zone"] is None


def test_does_not_classify_without_support_and_reloads_new_data(
    client: testclient.TestClient, source: conftest.FakeSource
) -> None:
    assert _assess(client, 5.2, -75).json()["status"] == "classified"
    _assess(client, 5.2, -75)
    assert source.reads == 1
    source.publish(supported=False)
    body = _assess(client, 5.2, -75).json()
    assert body["status"] == "not_supported"
    assert body["zone"] is None


@pytest.mark.parametrize(
    "lat, lon, code, suggestion",
    [
        (-75, 5.2, "swapped_coordinates", {"lat": 5.2, "lon": -75}),
        (5.2, 75, "positive_longitude", {"lat": 5.2, "lon": -75}),
        (48, 2, "outside_colombia", None),
        (365.2, -75, "outside_colombia", None),
    ],
)
def test_explains_rejected_sites(
    client: testclient.TestClient,
    lat: float,
    lon: float,
    code: str,
    suggestion: dict[str, float] | None,
) -> None:
    response = _assess(client, lat, lon)
    assert response.status_code == http.HTTPStatus.OK
    assert response.json() == {
        "status": "invalid_site",
        "code": code,
        "suggestion": suggestion,
    }


@pytest.mark.parametrize(
    "body",
    [
        {"lat": "x", "lon": -75, "crop": "coffee"},
        {"lat": "nan", "lon": -75, "crop": "coffee"},
        {"lat": 5, "lon": -75, "crop": "tea"},
        {"lat": 5, "lon": -75},
    ],
)
def test_rejects_malformed_queries(
    client: testclient.TestClient, body: dict[str, str | float]
) -> None:
    response = client.post(_ASSESSMENT, json=body)
    assert response.status_code == http.HTTPStatus.UNPROCESSABLE_ENTITY


def test_does_not_accept_coordinates_in_the_address(
    client: testclient.TestClient,
) -> None:
    query = {"lat": 5.2, "lon": -75, "crop": "coffee"}
    read = client.get(_ASSESSMENT, params=query)
    assert read.status_code == http.HTTPStatus.METHOD_NOT_ALLOWED
    sent = client.post(_ASSESSMENT, params=query)
    assert sent.status_code == http.HTTPStatus.UNPROCESSABLE_ENTITY


def test_lists_and_metadata(client: testclient.TestClient) -> None:
    first = client.get(_MUNICIPALITIES).json()[0]
    assert first == {
        "code": "05000",
        "name": "M0",
        "department": "X",
        "lat": 5.0,
        "lon": -75,
        "elevation_m": 1500,
        "crops": ["coffee"],
        "zone_classes": {"coffee": "medium"},
    }
    assert client.get(_METADATA).json()["last_year"] == 2025


def test_the_list_has_the_class_that_the_assessment_gives(
    client: testclient.TestClient, source: conftest.FakeSource
) -> None:
    for place in client.get(_MUNICIPALITIES).json():
        zone = _assess(client, place["lat"], place["lon"]).json()["zone"]
        assert place["zone_classes"]["coffee"] == zone["all"]["yield_class"]
    source.publish(supported=False)
    again = client.get(_MUNICIPALITIES).json()
    assert all(place["zone_classes"] == {} for place in again)


def test_answers_503_without_data(
    client: testclient.TestClient, source: conftest.FakeSource
) -> None:
    assert client.get(_HEALTH).json() == {"status": "ok"}
    source.available = False
    unavailable = client.get(_HEALTH).status_code
    assert unavailable == http.HTTPStatus.SERVICE_UNAVAILABLE
