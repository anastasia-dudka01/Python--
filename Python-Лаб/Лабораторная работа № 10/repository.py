"""Репозиторий автомобилей (хранение в памяти)."""

from typing import Dict, List, Optional
from models import Car
from exceptions import CarNotFoundError


class CarRepository:
    def __init__(self) -> None:
        self._store: Dict[int, Car] = {}
        self._next_id = 1

    def get_all(self) -> List[Car]:
        return list(self._store.values())

    def get_by_id(self, car_id: int) -> Optional[Car]:
        return self._store.get(car_id)

    def get_required(self, car_id: int) -> Car:
        car = self._store.get(car_id)
        if car is None:
            raise CarNotFoundError(f"Автомобиль с id {car_id} не найден")
        return car

    def create(self, car: Car) -> Car:
        car.id = self._next_id
        self._store[car.id] = car
        self._next_id += 1
        return car

    def update(self, car: Car) -> Car:
        self.get_required(car.id)
        self._store[car.id] = car
        return car

    def delete(self, car_id: int) -> None:
        self.get_required(car_id)
        del self._store[car_id]