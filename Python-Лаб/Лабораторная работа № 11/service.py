"""Сервисный слой автосервиса с интеграцией Redis-кэша (лабораторная №11).

Реализует паттерн Cache-Aside: сначала проверяется Redis, при отсутствии
данные загружаются из PostgreSQL и помещаются в кэш с TTL. При изменении
данных кэш инвалидируется.
"""

from typing import List, Dict, Optional
from db_repository import AutoServiceRepository
from cache import RedisCache, CacheService


class AutoService:
    """Бизнес-логика автосервиса с кэшированием."""

    def __init__(self, repository: AutoServiceRepository, cache: RedisCache):
        self.repository = repository
        self.cache_service = CacheService(cache)
        self.cache = cache

    # --- Чтение с кэшем (Cache-Aside) ---
    def get_car(self, car_id: int) -> Dict:
        key = f"car:{car_id}"

        cached = self.cache.get(key)
        if cached is not None:
            self._hit = True
            return cached

        car = self.repository.get_car(car_id)
        if car is None:
            raise KeyError(f"Автомобиль {car_id} не найден")
        self._hit = False
        self.cache.set(key, car, ex=60)
        return car

    def list_cars(self) -> List[Dict]:
        return self.repository.get_all_cars()

    def cars_in_repair(self) -> List[Dict]:
        key = "cars:in_repair"
        cached = self.cache.get(key)
        if cached is not None:
            self._hit = True
            return cached
        result = self.repository.cars_in_repair()
        self._hit = False
        self.cache.set(key, result, ex=30)
        return result

    # --- Изменение с инвалидацией кэша ---
    def update_car(self, car_id: int, data: Dict) -> Optional[Dict]:
        result = self.repository.update_car(car_id, data)
        self.cache_service.invalidate(f"car:{car_id}")
        self.cache_service.invalidate("cars:in_repair")
        return result

    def create_order(self, car_id: int, description: str, parts: List[Dict]) -> Dict:
        return self.repository.create_order_with_parts(car_id, description, parts)

    def last_hit(self) -> bool:
        return getattr(self, "_hit", False)