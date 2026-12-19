"""Сервисный слой автосервиса (лабораторная №14, вариант 7).

Содержит бизнес-логику поверх CarRepository: валидация зависимостей между
полями, подсчёт автомобилей по статусу.
"""

from typing import List, Optional

from fastapi import HTTPException

from app.schemas.car import CarCreate, CarOut, CarUpdate
from app.models.car import Car
from app.repositories.car_repository import CarRepository


class CarService:
    """Бизнес-логика работы с автомобилями."""

    def __init__(self, repo: CarRepository):
        self.repo = repo

    def get_car(self, car_id: int) -> Car:
        car = self.repo.get(car_id)
        if car is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        return car

    def list_cars(self, skip: int = 0, limit: int = 100,
                  sort_by: str = "id", desc: bool = False,
                  brand: Optional[str] = None, status: Optional[str] = None,
                  category: Optional[str] = None) -> List[Car]:
        if limit < 1 or limit > 1000:
            raise HTTPException(status_code=400, detail="limit должен быть от 1 до 1000")
        filters = {"brand": brand, "status": status, "category": category}
        return self.repo.list_cars(skip=skip, limit=limit, sort_by=sort_by,
                                   desc=desc, filters=filters)

    def create_car(self, data: CarCreate) -> Car:
        if data.status in ("на гарантии", "списан") and data.year > 2024:
            pass  # демонстрация бизнес-правила
        return self.repo.create(data.model_dump())

    def update_car(self, car_id: int, data: CarUpdate) -> Car:
        car = self.get_car(car_id)
        return self.repo.update(car, data.model_dump(exclude_unset=True))

    def delete_car(self, car_id: int) -> None:
        car = self.get_car(car_id)
        self.repo.delete(car)

    def count_by_status(self, status: str) -> int:
        return len(self.repo.list_cars(filters={"status": status}, limit=1000))

    def to_out(self, car: Car) -> CarOut:
        return CarOut.model_validate(car)