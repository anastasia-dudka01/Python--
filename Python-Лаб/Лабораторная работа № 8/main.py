"""Главная точка входа лабораторной работы №8.

Демонстрирует применение паттернов проектирования Factory, Strategy,
Repository, Command на примере системы обработки ремонтных заказов
автосервиса (вариант 7).

Запуск:  python main.py
"""

from models.entities import OrderStatus
from repositories.memory_repository import InMemoryRepository
from factories.entity_factory import OrderFactory
from strategies.strategies import (
    StandardPricing,
    UrgentPricing,
    CorporatePricing,
    StrategyFactory,
)
from commands.commands import (
    AddOrderCommand,
    UpdateOrderStatusCommand,
    CommandHistory,
)
from services.service import AutoService


def demo_repository(service: AutoService) -> None:
    print("\n--- Repository: хранение заказов в памяти ---")
    print("Все заказы:", len(service.all_orders()))
    print("Заказ №1:", service.get_order(1).describe())


def demo_strategy(service: AutoService) -> None:
    print("\n--- Strategy: переключение алгоритма расчёта ---")
    order_id = 3  # ремонт
    service.set_strategy(StandardPricing())
    print("Стандартный расчёт:", round(service.calculate_price(order_id), 2))
    service.set_strategy(UrgentPricing())
    print("Срочный ремонт (x1.5):", round(service.calculate_price(order_id), 2))
    service.set_strategy(CorporatePricing())
    print("Корпоративный (-20%):", round(service.calculate_price(order_id), 2))


def demo_factory(service: AutoService) -> None:
    print("\n--- Factory: создание объектов разных типов ---")
    for oid, wtype, hours, parts in [
        (4, "diagnostics", 0, 0),
        (5, "service", 2, 0),
        (6, "repair", 4, 8000),
    ]:
        order = OrderFactory.create(oid, wtype, hours, parts)
        service.add_order(order)
        print(order.describe())


def demo_commands(service: AutoService, history: CommandHistory) -> None:
    print("\n--- Command: операции и undo ---")
    # Создадим заказ через команду
    new_order = OrderFactory.create(70, "repair", 5, 3000)
    cmd_add = AddOrderCommand(service.repository, new_order)
    history.execute(cmd_add)
    print("Добавлен заказ №70:", service.get_order(70).describe())

    cmd_status = UpdateOrderStatusCommand(
        service.repository, 70, OrderStatus.IN_WORK
    )
    history.execute(cmd_status)
    print("Статус после команды:", service.get_order(70).status.value)

    print("История команд:", history.history_list())

    print("\nОтмена последней операции (undo)...")
    history.undo()
    print("Статус после undo:", service.get_order(70).status.value)
    history.undo()
    removed = service.repository.get(70) is None
    print("Заказ №70 после undo удалён:", removed)


def main() -> None:
    print("=== СИСТЕМА ОБРАБОТКИ РЕМОНТНЫХ ЗАКАЗОВ АВТОСЕРВИСА ===")

    repository = InMemoryRepository()
    service = AutoService(repository)
    history = CommandHistory()

    # Начальные заказы
    for oid, wtype, hours, parts in [
        (1, "diagnostics", 0, 0),
        (2, "service", 2, 0),
        (3, "repair", 3, 5000),
    ]:
        order = OrderFactory.create(oid, wtype, hours, parts)
        service.add_order(order)
        print(order.describe())

    demo_factory(service)
    demo_strategy(service)
    demo_repository(service)
    demo_commands(service, history)

    print("\n--- Итоговая демонстрация (Factory + Strategy) ---")
    for name in ["standard", "urgent", "corporate"]:
        strat = StrategyFactory.create(name)
        service.set_strategy(strat)
        total = sum(service.calculate_price(o.order_id)
                    for o in service.all_orders())
        print(f"Стратегия '{name}': суммарная стоимость = {round(total, 2)} руб.")

    print("\nГотово.")


if __name__ == "__main__":
    main()