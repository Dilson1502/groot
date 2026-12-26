"""Tests of the API from the outside."""

from fastapi import testclient
import httpx
import pytest
from tests import conftest


def _assess(
    client: testclient.TestClient, lat: float, lon: float, crop: str = "coffee"
) -> httpx.Response:
    return client.post(
        "/api/v1/assessment", json={"lat": lat, "lon": lon, "crop": crop}
    )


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
    validation = client.get("/api/v1/metadata").json()["crops"]["coffee"]
    tested = validation["forecast"]["years"]
    assert [y["coverage_pct"] for y in tested] == [79, 78]
    assert [y["year"] for y in tested] == [y["year"] for y in predicted]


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
    assert response.status_code == 200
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
    assert client.post("/api/v1/assessment", json=body).status_code == 422


def test_does_not_accept_coordinates_in_the_address(
    client: testclient.TestClient,
) -> None:
    query = {"lat": 5.2, "lon": -75, "crop": "coffee"}
    address = "/api/v1/assessment"
    assert client.get(address, params=query).status_code == 405
    assert client.post(address, params=query).status_code == 422


def test_lists_and_metadata(client: testclient.TestClient) -> None:
    first = client.get("/api/v1/municipalities").json()[0]
    assert first == {
        "code": "05000",
        "name": "M0",
        "department": "X",
        "lat": 5.0,
        "lon": -75,
        "elevation_m": 1500,
        "crops": ["coffee"],
    }
    assert client.get("/api/v1/metadata").json()["last_year"] == 2025


def test_answers_503_without_data(
    client: testclient.TestClient, source: conftest.FakeSource
) -> None:
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    source.available = False
    assert client.get("/api/v1/health").status_code == 503
