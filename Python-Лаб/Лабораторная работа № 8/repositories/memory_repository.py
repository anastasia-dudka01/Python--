"""Реализация Repository (хранение заказов в памяти)."""

from typing import Dict, List, Optional
from models.entities import RepairOrder
from interfaces.interfaces import Repository


class InMemoryRepository:
    """Хранилище заказов в памяти (dict по id)."""

    def __init__(self) -> None:
        self._store: Dict[int, RepairOrder] = {}
        self._next_id = 1

    def add(self, entity: RepairOrder) -> None:
        self._store[entity.order_id] = entity
        self._next_id = max(self._next_id, entity.order_id + 1)

    def get(self, entity_id: int) -> Optional[RepairOrder]:
        return self._store.get(entity_id)

    def get_all(self) -> List[RepairOrder]:
        return list(self._store.values())

    def delete(self, entity_id: int) -> None:
        if entity_id in self._store:
            del self._store[entity_id]

    def next_id(self) -> int:
        return self._next_id