"""Реализация Repository (хранение объектов Item в памяти)."""

from typing import Dict, List, Optional
from models import Item
from exceptions import ItemNotFoundError


class ItemRepository:
    """Репозиторий складских позиций, данные хранятся в памяти."""

    def __init__(self) -> None:
        self._store: Dict[int, Item] = {}
        self._next_id = 1

    def add(self, item: Item) -> Item:
        item.id = self._next_id
        self._store[item.id] = item
        self._next_id += 1
        return item

    def get(self, item_id: int) -> Optional[Item]:
        return self._store.get(item_id)

    def get_required(self, item_id: int) -> Item:
        item = self._store.get(item_id)
        if item is None:
            raise ItemNotFoundError(f"Товар с id {item_id} не найден")
        return item

    def get_all(self) -> List[Item]:
        return list(self._store.values())

    def update(self, item_id: int, **fields) -> Item:
        item = self.get_required(item_id)
        for key, value in fields.items():
            setattr(item, key, value)
        return item

    def delete(self, item_id: int) -> None:
        if item_id not in self._store:
            raise ItemNotFoundError(f"Товар с id {item_id} не найден")
        del self._store[item_id]