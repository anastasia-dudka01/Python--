"""Сервисный слой автосервиса.

Сервис не зависит от конкретного хранилища (получает Repository через
конструктор - Dependency Injection) и от конкретной стратегии расчёта,
что соответствует принципам SOLID (DIP, OCP).
"""

from typing import List
from interfaces.interfaces import Repository
from models.entities import RepairOrder, OrderStatus
from strategies.strategies import StandardPricing


class AutoService:
    """Сервис обработки ремонтных заказов автосервиса."""

    def __init__(self, repository: Repository, strategy=None) -> None:
        self.repository = repository
        # Если стратегия не задана - стандартный расчёт
        self.strategy = strategy if strategy is not None else StandardPricing()

    def add_order(self, order: RepairOrder) -> None:
        self.repository.add(order)

    def get_order(self, order_id: int) -> RepairOrder:
        order = self.repository.get(order_id)
        if order is None:
            raise KeyError(f"Заказ {order_id} не найден")
        return order

    def all_orders(self) -> List[RepairOrder]:
        return self.repository.get_all()

    def delete_order(self, order_id: int) -> None:
        self.repository.delete(order_id)

    def set_strategy(self, strategy) -> None:
        """Переключение стратегии расчёта без изменения сервиса."""
        self.strategy = strategy

    def calculate_price(self, order_id: int) -> float:
        """Расчёт стоимости заказа по текущей стратегии."""
        order = self.get_order(order_id)
        return self.strategy.calculate(order)

    def complete_order(self, order_id: int) -> None:
        order = self.get_order(order_id)
        order.status = OrderStatus.DONE