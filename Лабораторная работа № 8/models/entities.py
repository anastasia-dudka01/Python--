"""Модели предметной области автосервиса (вариант 7, лаб. №8).

Объекты:
- RepairOrder — ремонтный заказ;
- DiagnosticOrder, ServiceOrder, RepairOrderImpl — заказы разных типов работ
  (порождаемые фабрикой);
- OrderStatus — Enum состояний заказа.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class OrderStatus(Enum):
    """Текущее состояние ремонтного заказа."""
    OPEN = "открыт"
    IN_WORK = "в работе"
    DONE = "выполнен"


@dataclass
class RepairOrder:
    """Базовый класс ремонтного заказа."""
    order_id: int
    work_type: str
    hours: float = 0.0
    part_cost: float = 0.0
    status: OrderStatus = OrderStatus.OPEN

    # Коэффициент наценки для конкретного типа работ (по умолчанию — базовый)
    rate: float = 1200.0
    base_price: float = 0.0

    def get_price(self) -> float:
        """Расчёт стоимости заказа."""
        return self.base_price + self.hours * self.rate + self.part_cost

    def describe(self) -> str:
        return (
            f"Заказ №{self.order_id}, работ: {self.work_type}, "
            f"статус: {self.status.value}, стоимость: {self.get_price():.2f} руб."
        )


@dataclass
class DiagnosticOrder(RepairOrder):
    """Диагностика — фиксированная стоимость."""
    base_price: float = field(init=False, default=1000.0)
    rate: float = field(init=False, default=0.0)


@dataclass
class ServiceOrder(RepairOrder):
    """Техническое обслуживание."""
    base_price: float = field(init=False, default=1500.0)
    rate: float = field(init=False, default=800.0)


@dataclass
class RepairOrderImpl(RepairOrder):
    """Полноценный ремонт."""
    base_price: float = field(init=False, default=0.0)
    rate: float = field(init=False, default=1200.0)