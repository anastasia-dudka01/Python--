"""Автоматические тесты лабораторной работы №8 (вариант 7 - автосервис).

Проверяют бизнес-логику и работу паттернов: Factory, Strategy, Repository,
Command.
Запуск (из папки lab8):  python -m pytest tests -v
"""

import pytest

from models.entities import DiagnosticOrder, ServiceOrder, RepairOrderImpl, OrderStatus
from repositories.memory_repository import InMemoryRepository
from factories.entity_factory import OrderFactory
from strategies.strategies import (
    StandardPricing,
    UrgentPricing,
    CorporatePricing,
    StrategyFactory,
)
from commands.commands import (
    CommandHistory,
    AddOrderCommand,
    UpdateOrderStatusCommand,
    DeleteOrderCommand,
)
from services.service import AutoService


@pytest.fixture
def repository():
    return InMemoryRepository()


@pytest.fixture
def service(repository):
    return AutoService(repository)


def test_factory_creates_different_types():
    diag = OrderFactory.create(1, "diagnostics")
    serv = OrderFactory.create(2, "service", hours=2)
    rep = OrderFactory.create(3, "repair", hours=3, part_cost=5000)
    assert isinstance(diag, DiagnosticOrder)
    assert isinstance(serv, ServiceOrder)
    assert isinstance(rep, RepairOrderImpl)


def test_factory_unknown_type():
    with pytest.raises(ValueError):
        OrderFactory.create(1, "unknown")


def test_strategy_changes_price(service):
    order = OrderFactory.create(1, "repair", hours=3, part_cost=5000)
    service.add_order(order)

    service.set_strategy(StandardPricing())
    standard = service.calculate_price(1)

    service.set_strategy(UrgentPricing())
    urgent = service.calculate_price(1)

    service.set_strategy(CorporatePricing())
    corporate = service.calculate_price(1)

    assert standard != urgent
    assert corporate < standard
    assert urgent == pytest.approx(standard * 1.5)
    assert corporate == pytest.approx(standard * 0.8)


def test_strategy_factory():
    assert isinstance(StrategyFactory.create("standard"), StandardPricing)
    assert isinstance(StrategyFactory.create("urgent"), UrgentPricing)
    assert isinstance(StrategyFactory.create("corporate"), CorporatePricing)


def test_repository_add_get_all_delete(repository):
    o = OrderFactory.create(5, "service", hours=1)
    repository.add(o)
    assert repository.get(5) is o
    assert len(repository.get_all()) == 1
    repository.delete(5)
    assert repository.get(5) is None
    assert len(repository.get_all()) == 0


def test_service_add_and_get(repository, service):
    service.add_order(OrderFactory.create(10, "repair", hours=1, part_cost=100))
    assert service.get_order(10) is not None


def test_service_get_missing_raises(repository, service):
    with pytest.raises(KeyError):
        service.get_order(999)


def test_command_history_undo_status(repository, service):
    service.add_order(OrderFactory.create(20, "service", hours=1))
    history = CommandHistory()
    cmd = UpdateOrderStatusCommand(repository, 20, OrderStatus.IN_WORK)
    history.execute(cmd)
    assert service.get_order(20).status == OrderStatus.IN_WORK
    assert history.undo() is True
    assert service.get_order(20).status == OrderStatus.OPEN


def test_command_add_undo(repository, service):
    history = CommandHistory()
    order = OrderFactory.create(30, "diagnostics")
    history.execute(AddOrderCommand(repository, order))
    assert service.get_order(30) is not None
    history.undo()
    assert repository.get(30) is None


def test_command_delete_undo(repository, service):
    service.add_order(OrderFactory.create(40, "repair", hours=2, part_cost=1000))
    history = CommandHistory()
    history.execute(DeleteOrderCommand(repository, 40))
    assert repository.get(40) is None
    history.undo()
    assert repository.get(40) is not None


def test_command_history_empty_undo(service):
    history = CommandHistory()
    assert history.undo() is False


def test_auto_service_complete_order(repository, service):
    service.add_order(OrderFactory.create(50, "service", hours=1))
    service.complete_order(50)
    assert service.get_order(50).status == OrderStatus.DONE