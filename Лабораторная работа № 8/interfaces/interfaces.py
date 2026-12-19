"""Интерфейсы (Protocol) и абстракции автосервиса.

Содержит:
- интерфейс Repository;
- интерфейс PricingStrategy;
- интерфейс Command.
"""

from typing import Protocol, List, Optional
from models.entities import RepairOrder


class Repository(Protocol):
    """Интерфейс хранилища заказов."""
    def add(self, entity: RepairOrder) -> None: ...
    def get(self, entity_id: int) -> Optional[RepairOrder]: ...
    def get_all(self) -> List[RepairOrder]: ...
    def delete(self, entity_id: int) -> None: ...


class PricingStrategy(Protocol):
    """Интерфейс стратегии расчёта стоимости работ."""
    def calculate(self, order: RepairOrder) -> float: ...


class Command(Protocol):
    """Интерфейс команды (Command pattern)."""
    def execute(self) -> None: ...
    def undo(self) -> None: ...