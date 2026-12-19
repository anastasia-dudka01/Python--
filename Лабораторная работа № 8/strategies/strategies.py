"""Стратегии расчёта стоимости ремонтных работ автосервиса (вариант 7).

Варианты стратегий (Strategy pattern):
- StandardPricing — стандартный расчёт;
- UrgentPricing   — срочный ремонт (срочная наценка);
- CorporatePricing — корпоративный тариф (скидка).
"""

from typing import List
from models.entities import RepairOrder


class StandardPricing:
    """Стандартный расчёт стоимости заказа."""

    def calculate(self, order: RepairOrder) -> float:
        return order.get_price()


class UrgentPricing:
    """Срочный ремонт: увеличивает стоимость на 50%."""

    SURCHARGE = 1.5

    def calculate(self, order: RepairOrder) -> float:
        return order.get_price() * self.SURCHARGE


class CorporatePricing:
    """Корпоративный тариф: скидка 20% для организаций."""

    DISCOUNT = 0.8

    def calculate(self, order: RepairOrder) -> float:
        return order.get_price() * self.DISCOUNT


class StrategyFactory:
    """Фабрика стратегий (Factory + Strategy).

    Позволяет выбрать стратегию по имени без изменения основного сервиса.
    """

    @staticmethod
    def create(name: str):
        if name == "standard":
            return StandardPricing()
        if name == "urgent":
            return UrgentPricing()
        if name == "corporate":
            return CorporatePricing()
        raise ValueError(f"Неизвестная стратегия: {name}")