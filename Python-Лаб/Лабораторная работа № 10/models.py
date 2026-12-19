"""Модель Car (автомобиль автосервиса, вариант 7, лаб. №10).

Поля (минимум 5): id, марка, модель, год, владелец, пробег, состояние.
"""

from dataclasses import dataclass
from enum import Enum


class CarStatus(Enum):
    IN_REPAIR = "в ремонте"
    READY = "готов"
    SERVICE = "на обслуживании"


@dataclass
class Car:
    id: int
    brand: str
    model: str
    year: int
    owner: str
    mileage: int
    status: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "brand": self.brand,
            "model": self.model,
            "year": self.year,
            "owner": self.owner,
            "mileage": self.mileage,
            "status": self.status,
        }