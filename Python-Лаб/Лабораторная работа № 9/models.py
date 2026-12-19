"""Модели предметной области: склад (вариант 7, лаб. №9).

Основная сущность Item (складская позиция):
- id - идентификатор;
- name - название;
- category - категория;
- quantity - количество на складе;
- min_quantity - минимальный допустимый остаток.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Item:
    """Товар (складская позиция)."""
    id: int
    name: str
    category: str
    quantity: int
    min_quantity: int = 0

    @property
    def low_stock(self) -> bool:
        """Признак недостаточного остатка."""
        return self.quantity < self.min_quantity

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "quantity": self.quantity,
            "min_quantity": self.min_quantity,
        }

    def to_short(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "quantity": self.quantity,
            "min_quantity": self.min_quantity,
        }