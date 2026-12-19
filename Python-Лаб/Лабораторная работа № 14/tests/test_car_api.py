"""Автоматические тесты REST API автосервиса (лабораторная №14).

Использует FastAPI TestClient (httpx) против приложения из app.main.
Для изоляции данные создаются через API и очищаются в конце.

Запуск из папки lab14:  python -m pytest tests -v
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_car():
    return {
        "brand": "Toyota",
        "model": "Camry",
        "year": 2020,
        "owner": "Иванов Иван",
        "mileage": 45000,
        "category": "седан",
        "status": "в ремонте",
    }


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["app"] == "Автосервис REST API"


def test_create_car(client, sample_car):
    r = client.post("/cars", json=sample_car)
    assert r.status_code == 201
    data = r.json()
    assert data["brand"] == "Toyota"
    assert data["id"] >= 1


def test_get_car_by_id(client, sample_car):
    created = client.post("/cars", json=sample_car).json()
    r = client.get(f"/cars/{created['id']}")
    assert r.status_code == 200
    assert r.json()["model"] == "Camry"


def test_get_car_not_found(client):
    r = client.get("/cars/99999")
    assert r.status_code == 404
    assert "не найден" in r.json()["detail"]


def test_list_cars_empty_filters(client, sample_car):
    client.post("/cars", json=sample_car)
    r = client.get("/cars")
    assert r.status_code == 200
    assert any(c["brand"] == "Toyota" for c in r.json())


def test_filter_by_brand(client, sample_car):
    client.post("/cars", json=sample_car)
    client.post("/cars", json={**sample_car, "brand": "Kia", "model": "Rio"})
    r = client.get("/cars", params={"brand": "Kia"})
    assert r.status_code == 200
    cars = r.json()
    assert len(cars) == 1
    assert cars[0]["brand"] == "Kia"


def test_filter_by_status(client, sample_car):
    client.post("/cars", json=sample_car)
    r = client.get("/cars", params={"status_": "в ремонте"})
    assert r.status_code == 200
    assert all(c["status"] == "в ремонте" for c in r.json())


def test_pagination(client):
    for i in range(15):
        client.post("/cars", json={
            "brand": "Lada", "model": f"Vesta{i}", "year": 2020+ (i % 4),
            "owner": "Петров", "mileage": 1000, "category": "седан",
            "status": "готов",
        })
    r = client.get("/cars", params={"skip": 0, "limit": 5})
    assert r.status_code == 200
    assert len(r.json()) == 5


def test_sort_by_year_desc(client, sample_car):
    client.post("/cars", json={**sample_car, "year": 2018, "model": "A"})
    client.post("/cars", json={**sample_car, "year": 2022, "model": "B"})
    r = client.get("/cars", params={"sort": "year", "desc": True})
    cars = r.json()
    years = [c["year"] for c in cars]
    assert years == sorted(years, reverse=True)


def test_update_car(client, sample_car):
    created = client.post("/cars", json=sample_car).json()
    r = client.patch(f"/cars/{created['id']}", json={"status": "готов к выдаче"})
    assert r.status_code == 200
    assert r.json()["status"] == "готов к выдаче"


def test_update_car_full(client, sample_car):
    created = client.post("/cars", json=sample_car).json()
    r = client.put(f"/cars/{created['id']}", json={**sample_car, "mileage": 100})
    assert r.status_code == 200
    assert r.json()["mileage"] == 100


def test_delete_car(client, sample_car):
    created = client.post("/cars", json=sample_car).json()
    r = client.delete(f"/cars/{created['id']}")
    assert r.status_code == 204
    assert client.get(f"/cars/{created['id']}").status_code == 404


def test_validation_error(client):
    r = client.post("/cars", json={
        "brand": "", "model": "X", "year": 1800,
        "owner": "A", "category": "седан",
    })
    assert r.status_code == 422


def test_cars_by_status_statistics(client, sample_car):
    client.post("/cars", json=sample_car)
    r = client.get("/cars/status/в ремонте")
    assert r.status_code == 200
    assert r.json()["status"] == "в ремонте"
    assert r.json()["count"] >= 1


def test_openapi_docs(client):
    r = client.get("/openapi.json")
    assert r.status_code == 200
    spec = r.json()
    assert "/cars" in spec["paths"]
    assert spec["info"]["title"] == "Автосервис REST API"