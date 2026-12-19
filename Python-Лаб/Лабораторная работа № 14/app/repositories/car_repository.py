"""Репозиторий автомобилей (лабораторная №14, вариант 7).

Работает с базой данных через SQLAlchemy Session: CRUD, фильтрацию,
сортировку и пагинацию. Используется ORM-подход (без ручного SQL).
"""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.car import Car


class CarRepository:
    """Инкапсулирует доступ к данным автомобилей через Session."""

    ALLOWED_SORTS = {"brand", "model", "year", "mileage", "id"}
    ALLOWED_FILTERS = {"brand", "status", "category", "year"}

    def __init__(self, db: Session):
        self.db = db

    def get(self, car_id: int) -> Optional[Car]:
        return self.db.get(Car, car_id)

    def list_cars(self, skip: int = 0, limit: int = 100,
                  sort_by: str = "id", desc: bool = False,
                  filters: Optional[dict] = None) -> List[Car]:
        stmt = select(Car)
        filters = filters or {}
        for key, value in filters.items():
            if key in self.ALLOWED_FILTERS and value is not None:
                stmt = stmt.where(getattr(Car, key) == value)
        sort_col = getattr(Car, sort_by if sort_by in self.ALLOWED_SORTS else "id")
        stmt = stmt.order_by(sort_col.desc() if desc else sort_col)
        stmt = stmt.offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def create(self, data: dict) -> Car:
        car = Car(**data)
        self.db.add(car)
        self.db.commit()
        self.db.refresh(car)
        return car

    def update(self, car: Car, data: dict) -> Car:
        for key, value in data.items():
            if value is not None and hasattr(car, key):
                setattr(car, key, value)
        self.db.commit()
        self.db.refresh(car)
        return car

    def delete(self, car: Car) -> None:
        self.db.delete(car)
        self.db.commit()