"""Сервисный слой и кэширование (лабораторная №13, вариант 7).

Бизнес-логика автосервиса поверх MongoRepository. Redis используется как кэш
(стратегия Cache-Aside с TTL и инвалидацией) и для дополнительных структур:
счётчик обращений за автомобилем, последние обращения клиента (список),
рейтинг марок по стоимости (sorted set).
"""

import json
import time
from typing import Any, Dict, List, Optional, Tuple

from redis_emu import RedisEmulator
from repository import CarRepository


class AutoService:
    """Бизнес-логика автосервиса с кэшированием."""

    CACHE_TTL = 60  # секунд

    def __init__(self, repo: CarRepository, cache: RedisEmulator):
        self.repo = repo
        self.cache = cache
        if not cache.exists("car:views"):
            cache.set("car:views", 0)

    # --- Добавление и инвалидация ---
    def add_car(self, data: Dict[str, Any]) -> dict:
        data = dict(data)
        if not data.get("brand") or not data.get("model"):
            raise ValueError("Марка и модель обязательны")
        if not data.get("_id"):
            data["_id"] = f"car-{int(time.time()*1000)}"
        self.repo.add_car(data)
        self._invalidate_listing()
        return data

    # --- Cache-Aside: получение по ID ---
    def get_car(self, car_id) -> Tuple[Optional[dict], bool]:
        """Cache-Aside: сначала проверяем кэш, при промахе читаем из MongoDB
        и записываем в Redis с TTL. Возвращает (данные, cache_hit)."""
        cache_key = f"car:{car_id}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            self.cache.incr("cache:hits")
            return json.loads(cached), True
        data = self.repo.get_car(car_id)
        if data is None:
            return None, False
        self.cache.set(cache_key, json.dumps(data, ensure_ascii=False), ex=self.CACHE_TTL)
        self.cache.incr("car:views")
        self.cache.incr("cache:misses")
        return data, False

    def list_cars(self, use_cache: bool = True) -> List[dict]:
        if use_cache:
            cached = self.cache.get("car:list")
            if cached is not None:
                return json.loads(cached)
        rows = self.repo.list_all()
        self.cache.set("car:list", json.dumps(rows, ensure_ascii=False), ex=self.CACHE_TTL)
        return rows

    def update_car(self, car_id, fields: Dict[str, Any]) -> bool:
        ok = self.repo.update_car(car_id, fields)
        if ok:
            self.cache.delete(f"car:{car_id}", "car:list")
        return ok

    def delete_car(self, car_id) -> bool:
        ok = self.repo.delete_car(car_id)
        if ok:
            self.cache.delete(f"car:{car_id}", "car:list")
        return ok

    def _invalidate_listing(self):
        self.cache.delete("car:list")

    # --- Redis: структуры данных ---
    def record_client_recent(self, car_id: str, client: str) -> None:
        """Список последних обращений клиента (Redis List)."""
        self.cache.rpush(f"client:{client}:recent", car_id)
        self._trim_list(f"client:{client}:recent", 5)

    def _trim_list(self, key: str, max_len: int) -> None:
        data = self.cache.lrange(key, 0, -1)
        if len(data) > max_len:
            keep = data[-max_len:]
            self.cache.delete(key)
            for item in keep:
                self.cache.rpush(key, item)

    def recent_clients(self, client: str) -> List[str]:
        return self.cache.lrange(f"client:{client}:recent", 0, -1)

    def counter_reservations(self) -> int:
        return self.cache.incr("car:views")

    def brand_rating_add(self, brand: str, price: float) -> None:
        """Sorted set: рейтинг марок по средней цене обслуживания."""
        self.cache.zadd("brand:rating", {brand: price})

    def brand_rating(self) -> List[str]:
        return self.cache.zrevrange("brand:rating", 0, -1)

    def active_cars_set(self) -> None:
        pass

    def track_active(self, car_id: str, active: bool = True) -> None:
        """Set: множество автомобилей, находящихся в ремонте."""
        if active:
            self.cache.sadd("active:cars", car_id)
        else:
            self.cache.srem("active:cars", car_id)

    def active_count(self) -> int:
        return self.cache.scard("active:cars")

    # --- Индексы и статистика ---
    def create_indexes(self) -> list:
        return self.repo.create_indexes()

    def brand_statistics(self) -> List[dict]:
        return self.repo.brand_statistics()

    def defect_statistics(self) -> List[dict]:
        return self.repo.defect_statistics()

    def total_cars(self) -> int:
        return self.repo.count()

    # --- Кэш-статус ---
    def cache_status(self) -> dict:
        return {
            "cache_keys": len(self.cache.keys("*")),
            "hits": int(self.cache.get("cache:hits") or 0),
            "misses": int(self.cache.get("cache:misses") or 0),
        }

    def clear_cache(self) -> None:
        self.cache.flushdb()
        self.cache.set("car:views", 0)

    # --- Benchmark ---
    def benchmark(self, n: int = 100) -> dict:
        """Сравнивает время доступа к данным с кэшем и без него."""
        self.cache.flushdb()
        times_db, times_cache = [], []
        car_ids = [c["_id"] for c in self.repo.list_all()]
        if not car_ids:
            return {"error": "нет данных для бенчмарка"}
        target = car_ids[0]
        # прогрев кэша
        self.get_car(target)
        for _ in range(n):
            self.cache.delete(f"car:{target}")
            t0 = time.perf_counter()
            self.get_car(target)
            times_db.append(time.perf_counter() - t0)
        for _ in range(n):
            t0 = time.perf_counter()
            self.get_car(target)
            times_cache.append(time.perf_counter() - t0)
        return {
            "requests": n,
            "mongo_avg_ms": sum(times_db) / n * 1000,
            "redis_avg_ms": sum(times_cache) / n * 1000,
            "speedup": round(sum(times_db) / n / (sum(times_cache) / n), 2),
        }