"""Автоматические тесты лабораторной работы №11 (вариант 7 - автосервис).

Тесты покрывают: реляционную БД (CRUD, валидация, JOIN, GROUP BY, транзакция),
паттерн Cache-Aside и инвалидацию Redis-кэша, сервисный слой.

Запуск из папки lab11:  python -m pytest tests -v
"""

import sqlite3

import pytest

from db_repository import AutoServiceRepository
from cache import RedisCache, CacheService
from service import AutoService


@pytest.fixture
def repo():
    """Репозиторий на in-memory SQLite с тестовыми данными."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    r = AutoServiceRepository(connection=conn)
    yield r
    conn.close()


@pytest.fixture
def cache():
    return RedisCache(use_real=False)


@pytest.fixture
def service(repo, cache):
    return AutoService(repo, cache)


# --- Реляционная БД: CRUD ---
def test_repo_get_all_cars(repo):
    cars = repo.get_all_cars()
    assert len(cars) >= 10
    assert {"brand", "model", "year", "owner_id", "mileage", "status"} <= set(cars[0])


def test_repo_create_get_car(repo):
    c = repo.create_car({"brand": "Mazda", "model": "CX-5", "year": 2022,
                         "owner_id": 1, "mileage": 15000, "status": "готов"})
    assert c["id"] >= 1
    got = repo.get_car(c["id"])
    assert got["brand"] == "Mazda"


def test_repo_update_car(repo):
    c = repo.create_car({"brand": "Mazda", "model": "CX-5", "year": 2022,
                         "owner_id": 1, "mileage": 15000})
    updated = repo.update_car(c["id"], {"mileage": 16000, "status": "в ремонте"})
    assert updated["mileage"] == 16000
    assert updated["status"] == "в ремонте"


def test_repo_delete_car(repo):
    c = repo.create_car({"brand": "Mazda", "model": "CX-5", "year": 2022, "owner_id": 1})
    assert repo.delete_car(c["id"]) is True
    assert repo.get_car(c["id"]) is None


def test_repo_get_missing_returns_none(repo):
    assert repo.get_car(999999) is None


def test_repo_invalid_negative_mileage(repo):
    with pytest.raises(sqlite3.IntegrityError):
        repo.create_car({"brand": "Mazda", "model": "CX-5", "year": 2022,
                         "owner_id": 1, "mileage": -5})


# --- Специализированный SQL-запрос (JOIN) ---
def test_cars_in_repair_join(repo):
    cars = repo.cars_in_repair()
    assert len(cars) >= 1
    for c in cars:
        assert c["status"] in ("в ремонте", "на обслуживании")
        assert "owner_name" in c


# --- GROUP BY / статистика ---
def test_cars_by_brand(repo):
    by_brand = repo.cars_by_brand()
    lada = [row for row in by_brand if row["brand"] == "Lada"][0]
    assert lada["cnt"] >= 1


def test_avg_mileage(repo):
    avg = repo.avg_mileage()
    assert avg is not None and avg > 0


# --- Транзакция ---
def test_transaction_create_order_with_parts(repo):
    order = repo.create_order_with_parts(
        3, "Замена масла", [{"part_id": 2, "quantity": 1}]
    )
    assert order["status"] == "открыт"
    row = repo.conn.execute(
        "SELECT quantity FROM parts WHERE id = 2"
    ).fetchone()
    assert row["quantity"] == 49  # 50 - 1


def test_transaction_rollback_insufficient_parts(repo):
    before = repo.conn.execute(
        "SELECT quantity FROM parts WHERE id = 3"
    ).fetchone()["quantity"]
    with pytest.raises(ValueError):
        repo.create_order_with_parts(3, "Ремонт", [{"part_id": 3, "quantity": 999}])
    after = repo.conn.execute(
        "SELECT quantity FROM parts WHERE id = 3"
    ).fetchone()["quantity"]
    assert before == after  # ROLLBACK, количество не изменилось


# --- Сервис и Cache-Aside ---
def test_service_cache_miss_then_hit(repo, service):
    service.get_car(1)
    assert service.last_hit() is False
    service.get_car(1)
    assert service.last_hit() is True


def test_service_invalidate_cache_on_update(repo, service):
    service.get_car(2)          # заполняет кэш
    service.update_car(2, {"mileage": 100})
    # после инвалидации ключа повторное чтение - снова CACHE MISS
    service.get_car(2)
    assert service.last_hit() is False


def test_cache_set_get_incr_delete(cache):
    cache.set("k", "v", ex=60)
    assert cache.get("k") == "v"
    cache.incr("counter")
    cache.incr("counter")
    assert cache.get("counter") == 2
    cache.delete("k")
    assert cache.get("k") is None


def test_cache_service_store_and_read_state(cache):
    cs = CacheService(cache)
    cs.store_state(7, {"status": "в работе"})
    state, found = cs.get_cached_state(7)
    assert found is True
    assert state["status"] == "в работе"


def test_service_cars_list(repo, service):
    cars = service.list_cars()
    assert len(cars) >= 10