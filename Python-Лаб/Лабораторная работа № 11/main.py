"""Главный модуль лабораторной работы №11 (вариант 7 - Автосервис, Car).

Демонстрирует три части работы:
  1. Реляционная база данных (SQLite): CRUD, JOIN, транзакции, SQL-запросы;
  2. Нереляционный кэш Redis (локальный fallback) и паттерн Cache-Aside;
  3. CDN - локальная имитация раздачи фотографий автомобилей.

Запуск:  python main.py
"""

from db_repository import AutoServiceRepository
from cache import RedisCache, demo_redis
from service import AutoService
from config import CDN_BASE_URL


def demo_relational(repo: AutoServiceRepository, service: AutoService) -> None:
    print("\n=== 1. Реляционная БД (SQLite) ===")
    cars = repo.get_all_cars()
    print(f"Всего автомобилей в БД: {len(cars)}")
    for c in cars[:5]:
        print(f"  [{c['id']}] {c['brand']} {c['model']} | {c['year']} | {c['mileage']} км | {c['status']}")

    print("\n-- Автомобили в ремонте (JOIN clients) --")
    for c in repo.cars_in_repair():
        print(f"  {c['brand']} {c['model']} (владелец: {c['owner_name']}) - {c['status']}")

    print("\n-- Статистика (GROUP BY / AVG) --")
    for row in repo.cars_by_brand():
        print(f"  {row['brand']}: {row['cnt']} авто")
    print(f"  Средний пробег: {repo.avg_mileage():.0f} км")

    print("\n-- Транзакция: создание заказа со списанием запчастей --")
    order = repo.create_order_with_parts(
        3, "Замена масла и тормозных колодок",
        [{"part_id": 2, "quantity": 1}, {"part_id": 1, "quantity": 2}],
    )
    print(f"  Создан заказ #{order['id']} для автомобиля {order['car_id']}, статус: {order['status']}")


def demo_cache(service: AutoService, cache: RedisCache) -> None:
    print("\n=== 2. Redis кэш и паттерн Cache-Aside ===")
    print("Первое обращение (CACHE MISS):")
    car = service.get_car(1)
    print(f"  car:{car['id']} {car['brand']} {car['model']}")
    print("Второе обращение (CACHE HIT):")
    car2 = service.get_car(1)
    print(f"  car:{car2['id']} (hit: {service.last_hit()})")

    print("\n-- Инвалидация кэша при изменении --")
    service.update_car(1, {"mileage": 46000})
    print("  Автомобиль 1 обновлён, кэш инвалидирован")

    print("\n-- Базовые операции Redis --")
    demo_redis(cache)


def demo_cdn() -> None:
    print("\n=== 3. CDN (локальная имитация раздачи статики) ===")
    images = ["image1.svg", "image2.json", "image3.json"]
    for img in images:
        print(f"  {CDN_BASE_URL}images/{img}")
    print("  Запуск CDN-сервера:  python cdn_server.py  ->  http://localhost:8001")


def main() -> None:
    print("=== АВТОСЕРВИС: реляционная БД + Redis-кэш + CDN (вариант 7) ===")

    repository = AutoServiceRepository()
    cache = RedisCache(use_real=False)
    service = AutoService(repository, cache)

    demo_relational(repository, service)
    demo_cache(service, cache)
    demo_cdn()

    print("\nГотово.")
    repository.close()


if __name__ == "__main__":
    main()