"""Сервисный слой: бизнес-логика склада (вариант 7)."""

from typing import List, Dict
from models import Item
from repository import ItemRepository
from exceptions import ItemNotFoundError, ValidationError


class ItemService:
    """Бизнес-логика работы со складом."""

    def __init__(self, repository: ItemRepository) -> None:
        self.repository = repository

    def list_items(self) -> List[Item]:
        return self.repository.get_all()

    def get_item(self, item_id: int) -> Item:
        return self.repository.get_required(item_id)

    def create_item(self, data: Dict) -> Item:
        name = data.get("name")
        category = data.get("category")
        quantity = data.get("quantity", 0)
        min_quantity = data.get("min_quantity", 0)
        if not name:
            raise ValidationError("Поле name обязательно")
        if quantity < 0 or min_quantity < 0:
            raise ValidationError("Количество не может быть отрицательным")
        return self.repository.add(Item(0, name, category, quantity, min_quantity))

    def update_item(self, item_id: int, data: Dict) -> Item:
        return self.repository.update(item_id, **data)

    def delete_item(self, item_id: int) -> None:
        self.repository.delete(item_id)

    def check_stock(self, item_id: int) -> Dict:
        """Специализированная команда: проверка остатков товара."""
        item = self.repository.get_required(item_id)
        return {
            "id": item.id,
            "name": item.name,
            "quantity": item.quantity,
            "min_quantity": item.min_quantity,
            "status": "низкий_остаток" if item.low_stock else "в_норме",
        }