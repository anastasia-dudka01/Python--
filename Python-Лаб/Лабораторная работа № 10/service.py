"""Сервисный слой: бизнес-логика работы с автомобилями автосервиса."""

from typing import Dict, List, Optional
from models import Car, CarStatus
from repository import CarRepository
from exceptions import CarNotFoundError, ValidationError


class CarService:
    def __init__(self, repository: CarRepository) -> None:
        self.repository = repository

    def get_cars(self, brand: Optional[str] = None,
                 min_mileage: Optional[int] = None,
                 max_mileage: Optional[int] = None,
                 sort: Optional[str] = None, order: str = "asc",
                 page: int = 1, limit: Optional[int] = None) -> dict:
        cars = self.repository.get_all()
        if brand:
            cars = [c for c in cars if c.brand.lower() == brand.lower()]
        if min_mileage is not None:
            cars = [c for c in cars if c.mileage >= min_mileage]
        if max_mileage is not None:
            cars = [c for c in cars if c.mileage <= max_mileage]
        if sort in ("mileage", "year"):
            reverse = order.lower() == "desc"
            cars = sorted(cars, key=lambda c: getattr(c, sort), reverse=reverse)
        total = len(cars)
        if limit is not None:
            start = (page - 1) * limit
            cars = cars[start:start + limit]
        return {"items": [c.to_dict() for c in cars], "total": total,
                "page": page, "limit": limit}

    def get_car(self, car_id: int) -> Car:
        return self.repository.get_required(car_id)

    def create_car(self, data: Dict) -> Car:
        brand = data.get("brand")
        model = data.get("model")
        if not brand or not model:
            raise ValidationError("Поля brand и model обязательны")
        try:
            year = int(data["year"])
            mileage = int(data.get("mileage", 0))
        except (KeyError, ValueError, TypeError):
            raise ValidationError("Некорректные числа")
        if year < 1886 or year > 2100:
            raise ValidationError("Некорректный год")
        if mileage < 0:
            raise ValidationError("Пробег не может быть отрицательным")
        status = data.get("status", "готов")
        return self.repository.create(
            Car(0, brand, model, year, data.get("owner", ""), mileage, status)
        )

    def update_car(self, car_id: int, data: Dict) -> Car:
        can = self.repository.get_required(car_id)
        new_car = Car(
            car_id,
            data.get("brand", can.brand),
            data.get("model", can.model),
            data.get("year", can.year),
            data.get("owner", can.owner),
            data.get("mileage", can.mileage),
            data.get("status", can.status),
        )
        if new_car.mileage < 0:
            raise ValidationError("Пробег не может быть отрицательным")
        return self.repository.update(new_car)

    def patch_car(self, car_id: int, data: Dict) -> Car:
        can = self.repository.get_required(car_id)
        for key, value in data.items():
            if hasattr(can, key):
                setattr(can, key, value)
        if can.mileage < 0:
            raise ValidationError("Пробег не может быть отрицательным")
        return can

    def delete_car(self, car_id: int) -> None:
        self.repository.delete(car_id)

    def cars_in_repair(self) -> List[Car]:
        """Специализированный endpoint: автомобили в ремонте."""
        return [c for c in self.repository.get_all()
                if c.status in (CarStatus.IN_REPAIR.value, CarStatus.SERVICE.value)]