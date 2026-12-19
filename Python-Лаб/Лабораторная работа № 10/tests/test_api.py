"""API-тесты REST API автосервиса через Flask test client."""

import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_get_cars_list(client):
    r = client.get("/cars")
    assert r.status_code == 200
    assert "items" in r.get_json()


def test_get_car(client):
    r = client.get("/cars/1")
    assert r.status_code == 200
    assert r.get_json()["brand"] == "Lada"


def test_get_missing_car_404(client):
    r = client.get("/cars/999")
    assert r.status_code == 404


def test_create_car(client):
    r = client.post("/cars", json={"brand": "BMW", "model": "X5", "year": 2022,
                                   "owner": "Нов", "mileage": 5000, "status": "готов"})
    assert r.status_code == 201
    assert r.get_json()["brand"] == "BMW"


def test_create_invalid_400(client):
    r = client.post("/cars", json={"brand": ""})
    assert r.status_code == 400


def test_patch_car(client):
    r = client.patch("/cars/1", json={"mileage": 46000})
    assert r.status_code == 200
    assert r.get_json()["mileage"] == 46000


def test_delete_car(client):
    created = client.post("/cars", json={"brand": "Skoda", "model": "Octavia",
                                         "year": 2019, "owner": "Морозов",
                                         "mileage": 20000, "status": "готов"})
    new_id = created.get_json()["id"]
    r = client.delete(f"/cars/{new_id}")
    assert r.status_code == 204
    r2 = client.get(f"/cars/{new_id}")
    assert r2.status_code == 404


def test_filter_cars(client):
    r = client.get("/cars?brand=lada")
    assert r.status_code == 200
    assert len(r.get_json()["items"]) >= 1


def test_cars_in_repair(client):
    r = client.get("/cars/in-repair")
    assert r.status_code == 200


def test_update_car_put(client):
    r = client.put("/cars/1", json={"brand": "Lada", "model": "Vesta", "year": 2020,
                                    "owner": "Иванов", "mileage": 46000, "status": "готов"})
    assert r.status_code == 200
    assert r.get_json()["mileage"] == 46000