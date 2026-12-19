"""Фабрика заказов (Factory pattern).

Создаёт объекты разных типов работ (диагностика, ТО, ремонт), отделяя
создание объектов от их использования.
"""

from models.entities import (
    RepairOrder,
    DiagnosticOrder,
    ServiceOrder,
    RepairOrderImpl,
)
from interfaces.interfaces import Repository


class OrderFactory:
    """Фабрика ремонтных заказов автосервиса."""

    @staticmethod
    def create(order_id: int, work_type: str, hours: float = 0.0,
               part_cost: float = 0.0) -> RepairOrder:
        if work_type == "diagnostics":
            return DiagnosticOrder(order_id, work_type)
        if work_type == "service":
            return ServiceOrder(order_id, work_type, hours, part_cost)
        if work_type == "repair":
            return RepairOrderImpl(order_id, work_type, hours, part_cost)
        raise ValueError(f"Неизвестный тип работ: {work_type}")