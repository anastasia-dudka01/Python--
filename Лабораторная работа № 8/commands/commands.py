"""Команды автосервиса (Command pattern).

Каждая операция над заказом инкапсулируется в объект-команду, что позволяет
хранить историю команд и реализовать undo().
"""

from typing import List
from interfaces.interfaces import Repository
from models.entities import RepairOrder, OrderStatus
from factories.entity_factory import OrderFactory


class AddOrderCommand:
    """Команда создания и добавления заказа."""

    def __init__(self, repository: Repository, order: RepairOrder):
        self.repository = repository
        self.order = order

    def execute(self) -> None:
        self.repository.add(self.order)

    def undo(self) -> None:
        self.repository.delete(self.order.order_id)


class UpdateOrderStatusCommand:
    """Команда изменения статуса заказа."""

    def __init__(self, repository: Repository, order_id: int,
                 new_status: OrderStatus):
        self.repository = repository
        self.order_id = order_id
        self.new_status = new_status
        self._old_status = None

    def execute(self) -> None:
        order = self.repository.get(self.order_id)
        if order is None:
            raise KeyError(f"Заказ {self.order_id} не найден")
        self._old_status = order.status
        order.status = self.new_status

    def undo(self) -> None:
        order = self.repository.get(self.order_id)
        if order is not None and self._old_status is not None:
            order.status = self._old_status


class DeleteOrderCommand:
    """Команда удаления заказа (с сохранением для undo)."""

    def __init__(self, repository: Repository, order_id: int):
        self.repository = repository
        self.order_id = order_id
        self._order = None

    def execute(self) -> None:
        self._order = self.repository.get(self.order_id)
        self.repository.delete(self.order_id)

    def undo(self) -> None:
        if self._order is not None:
            self.repository.add(self._order)


class CommandHistory:
    """Журнал выполненных команд с поддержкой undo()."""

    def __init__(self) -> None:
        self._history: List[object] = []

    def execute(self, command) -> None:
        command.execute()
        self._history.append(command)

    def undo(self) -> bool:
        if not self._history:
            return False
        command = self._history.pop()
        command.undo()
        return True

    def history_list(self) -> List[str]:
        return [type(c).__name__ for c in self._history]