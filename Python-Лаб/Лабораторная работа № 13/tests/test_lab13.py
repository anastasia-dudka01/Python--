"""Автоматические тесты лабораторной работы №13 (вариант 7 - автосервис).

Покрывают: CRUD документного хранилища, поиск по условию, вложенные поля,
массивы, агрегацию ($group, $unwind), индексы, Redis-структуры (String,
Hash, List, Set, ZSet), кэширование Cache-Aside (мисс/хит, TTL, инвалидацию)
и benchmark.

Запуск из папки lab13:  python -m pytest tests -v
"""

import pytest

from mongodb_emu import MongoEmulator
from redis_emu import RedisEmulator
from repository import CarRepository
from service import AutoService


@pytest.fixture
def service():
    db = MongoEmulator()
    cache = RedisEmulator()
    repo = CarRepository(db)
    return AutoService(repo, cache)


def _add_car(s, cid="car-1"):
    return s.add_car({
        "_id": cid, "brand": "Toyota", "model": "Camry", "year": 2020,
        "owner": "Иванов", "price": 500000, "status": "в ремонте",
        "specs": {"hp": 181, "engine": "2.5"}, "defects": ["двигатель", "тормоза"],
    })


def test_add_and_get_car(service):
    _add_car(service)
    car, hit = service.get_car("car-1")
    assert car["brand"] == "Toyota"
    assert hit is False  # первый запрос - cache miss


def test_add_requires_brand_model(service):
    with pytest.raises(ValueError):
        service.add_car({"model": "X"})


def test_repository_list_all(service):
    _add_car(service, "car-1")
    _add_car(service, "car-2")
    assert service.repo.count() == 2
    assert len(service.repo.list_all()) == 2


def test_cache_hit_on_second_read(service):
    _add_car(service)
    service.get_car("car-1")
    car, hit = service.get_car("car-1")
    assert hit is True  # второй запрос - из кэша


def test_cache_invalidation_on_update(service):
    _add_car(service)
    service.get_car("car-1")
    service.update_car("car-1", {"status": "готов"})
    car, hit = service.get_car("car-1")
    assert hit is False
    assert car["status"] == "готов"


def test_delete_car(service):
    _add_car(service)
    assert service.delete_car("car-1") is True
    car, hit = service.get_car("car-1")
    assert car is None


def test_find_by_condition(service):
    _add_car(service, "car-1")
    service.add_car({"_id": "car-2", "brand": "Kia", "model": "Rio", "year": 2019,
                     "price": 300000, "owner": "Петров", "status": "готов",
                     "specs": {}, "defects": []})
    newer = service.repo.cars_newer_than(2020)
    assert [c["_id"] for c in newer] == ["car-1"]


def test_array_search(service):
    _add_car(service)
    service.add_car({"_id": "car-2", "brand": "Kia", "model": "Rio", "year": 2019,
                     "price": 300000, "owner": "Петров", "status": "готов",
                     "specs": {}, "defects": ["подвеска"]})
    res = service.repo.cars_with_defect("двигатель")
    assert [c["_id"] for c in res] == ["car-1"]


def test_nested_field_query(service):
    _add_car(service)
    res = service.repo.cars_with_spec_value("hp", 181)
    assert [c["_id"] for c in res] == ["car-1"]


def test_aggregation_brand_statistics(service):
    _add_car(service, "car-1")  # Toyota 500000
    service.add_car({"_id": "car-2", "brand": "Toyota", "model": "Vesta",
                     "year": 2021, "price": 700000, "owner": "Иванов",
                     "status": "готов", "specs": {}, "defects": []})
    stats = service.brand_statistics()
    toyota = next(r for r in stats if r["_id"] == "Toyota")
    assert toyota["count"] == 2
    assert toyota["avg_price"] == pytest.approx(600000.0)


def test_aggregation_unwind_defects(service):
    _add_car(service)
    stats = service.defect_statistics()
    counts = {r["_id"]: r["count"] for r in stats}
    assert counts["двигатель"] == 1
    assert counts["тормоза"] == 1


def test_indexes_created(service):
    _add_car(service)
    idx = service.create_indexes()
    names = [i["name"] for i in idx]
    assert "brand_1" in names and "owner_1" in names


def test_redis_string_set_get(service):
    service.cache.set("k", "v", ex=10)
    assert service.cache.get("k") == "v"
    assert service.cache.ttl("k") >= 0


def test_redis_hash(service):
    service.cache.hset("h", mapping={"a": "1", "b": "2"})
    assert service.cache.hget("h", "a") == "1"
    assert service.cache.hgetall("h") == {"a": "1", "b": "2"}


def test_redis_list_recent_clients(service):
    service.record_client_recent("car-1", "Иванов")
    service.record_client_recent("car-2", "Иванов")
    assert service.recent_clients("Иванов") == ["car-1", "car-2"]


def test_redis_set_active_cars(service):
    service.track_active("car-1", True)
    service.track_active("car-3", True)
    service.track_active("car-3", False)
    assert service.active_count() == 1


def test_redis_zset_rating(service):
    service.brand_rating_add("Toyota", 200000)
    service.brand_rating_add("Kia", 150000)
    assert service.brand_rating() == ["Toyota", "Kia"]


def test_redis_incr_counter(service):
    assert service.counter_reservations() == 1
    assert service.counter_reservations() == 2


def test_cache_ttl_expiry(service):
    _add_car(service)
    service.cache.set("car:car-1", "{'x':1}", ex=0)
    assert service.cache.get("car:car-1") is None


def test_clear_cache(service):
    _add_car(service)
    service.get_car("car-1")
    assert service.cache_status()["cache_keys"] > 0
    service.clear_cache()
    assert service.cache_status()["cache_keys"] <= 1


def test_benchmark_returns_stats(service):
    _add_car(service)
    res = service.benchmark(n=10)
    assert res["requests"] == 10
    assert res["mongo_avg_ms"] >= 0
    assert res["redis_avg_ms"] >= 0


def test_ttl_expiry_demonstrated():
    # проверка вытеснения просроченного ключа из стека
    c = RedisEmulator()
    c.set("temp", "value", ex=1)
    c._store["temp"].expires_at = 0
    assert c.get("temp") is None