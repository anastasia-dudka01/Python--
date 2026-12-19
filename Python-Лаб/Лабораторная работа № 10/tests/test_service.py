"""Автоматические тесты REST API автосервиса (лабораторная №10).

Запуск из папки lab10:  python -m pytest tests -v
"""

import pytest

from repository import CarRepository
from service import CarService
from exceptions import CarNotFoundError, ValidationError


@pytest.fixture
def service():
    repo = CarRepository()
    return CarService(repo)


@pytest.fixture
def filled_service(service):
    service.create_car({"brand": "Lada", "model": "Vesta", "year": 2020,
                        "owner": "Иванов", "mileage": 45000, "status": "в ремонте"})
    service.create_car({"brand": "Kia", "model": "Rio", "year": 2019,
                        "owner": "Петров", "mileage": 60000, "status": "готов"})
    service.create_car({"brand": "Toyota", "model": "Camry", "year": 2021,
                        "owner": "Сидоров", "mileage": 30000, "status": "в ремонте"})
    return service


# --- Тесты Repository ---
def test_repository_create_and_get(filled_service):
    car = filled_service.get_car(1)
    assert car.brand == "Lada"
    assert len(filled_service.repository.get_all()) == 3


def test_repository_get_missing_raises(filled_service):
    with pytest.raises(CarNotFoundError):
        filled_service.get_car(999)


def test_repository_delete(filled_service):
    filled_service.delete_car(1)
    with pytest.raises(CarNotFoundError):
        filled_service.get_car(1)


# --- Тесты Service ---
def test_create_invalid_missing_fields(service):
    with pytest.raises(ValidationError):
        service.create_car({"brand": "Lada"})


def test_create_negative_mileage(service):
    with pytest.raises(ValidationError):
        service.create_car({"brand": "Lada", "model": "X", "year": 2020, "mileage": -5})


def test_create_invalid_year(service):
    with pytest.raises(ValidationError):
        service.create_car({"brand": "Lada", "model": "X", "year": 1000})


def test_patch_car(filled_service):
    car = filled_service.patch_car(1, {"mileage": 46000})
    assert car.mileage == 46000
    assert car.brand == "Lada"


def test_filter_by_brand(filled_service):
    result = filled_service.get_cars(brand="lada")
    assert result["total"] == 1


def test_sort_by_mileage(filled_service):
    result = filled_service.get_cars(sort="mileage", order="desc")
    assert result["items"][0]["mileage"] == 60000


def test_pagination(filled_service):
    result = filled_service.get_cars(limit=2, page=1)
    assert len(result["items"]) == 2
    assert result["total"] == 3


# --- Тесты бизнес-логики ---
def test_cars_in_repair(filled_service):
    cars = filled_service.cars_in_repair()
    statuses = [c.status for c in cars]
    assert "в ремонте" in statuses
    assert all(s in ("в ремонте", "на обслуживании") for s in statuses)