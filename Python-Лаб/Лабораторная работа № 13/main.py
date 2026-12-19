"""Главный модуль лабораторной работы №13 (вариант 7 - автосервис).

Демонстрирует работу с документным хранилищем MongoDB и кэшем Redis:
CRUD автомобилей, вложенные данные, поиск, агрегацию, индексы, кэширование
Cache-Aside с TTL и инвалидацию, Redis-структуры и benchmark (сравнение
скорости чтения из «БД» и из кэша).

Запуск:  python main.py
"""

from mongodb_emu import MongoEmulator
from redis_emu import RedisEmulator
from repository import CarRepository
from service import AutoService


def sample_cars():
    return [
        {
            "_id": "car-1",
            "brand": "Toyota", "model": "Camry", "year": 2020,
            "owner": "Иванов Иван", "price": 580000,
            "status": "в ремонте",
            "specs": {"engine": "2.5", "hp": 181, "transmission": "АКПП"},
            "defects": ["двигатель", "тормоза"],
            "history": [{"date": "2025-11-01", "work": "замена масла"}],
        },
        {
            "_id": "car-2",
            "brand": "Lada", "model": "Vesta", "year": 2021,
            "owner": "Петров Пётр", "price": 220000,
            "status": "готов к выдаче",
            "specs": {"engine": "1.6", "hp": 106, "transmission": "МКПП"},
            "defects": ["тормоза"],
            "history": [],
        },
        {
            "_id": "car-3",
            "brand": "Kia", "model": "Rio", "year": 2019,
            "owner": "Сидорова Анна", "price": 310000,
            "status": "в ремонте",
            "specs": {"engine": "1.4", "hp": 100, "transmission": "Автомат"},
            "defects": ["подвеска", "двигатель"],
            "history": [{"date": "2025-12-05", "work": "замена стоек"}],
        },
        {
            "_id": "car-4",
            "brand": "Toyota", "model": "Corolla", "year": 2018,
            "owner": "Кузнецов Алексей", "price": 470000,
            "status": "ожидает запчасти",
            "specs": {"engine": "1.6", "hp": 122, "transmission": "АКПП"},
            "defects": ["кузов"],
            "history": [],
        },
    ]


def demo(service: AutoService) -> None:
    print("=== АВТОСЕРВИС: MongoDB + Redis (вариант 7) ===\n")

    print("-- Добавление автомобилей (документы MongoDB) --")
    for car in sample_cars():
        service.add_car(car)
    print(f"  Всего автомобилей в БД: {service.total_cars()}")

    print("\n-- Индексы --")
    print(f"  Созданы индексы: {[i['name'] for i in service.create_indexes()]}")

    print("\n-- Cache-Aside: первый запрос (cache miss -> MongoDB -> Redis) --")
    car, hit = service.get_car("car-1")
    print(f"  cache hit: {hit}; марка: {car['brand']} {car['model']}")
    print("  При повторном запросе данные вернутся из кэша.")

    print("\n-- Повторный запрос (cache hit, из Redis) --")
    car, hit = service.get_car("car-1")
    print(f"  cache hit: {hit}; марка: {car['brand']} {car['model']}")

    print("\n-- Инвалидация кэша при изменении --")
    service.update_car("car-1", {"status": "готов к выдаче"})
    car, hit = service.get_car("car-1")
    print(f"  После UPDATE кэш удалён -> cache hit: {hit}; статус: {car['status']}")

    print("\n-- Вложенные документы и поиск --")
    toyotas = service.repo.cars_by_brand("Toyota")
    print(f"  Автомобили марки Toyota: {[c['model'] for c in toyotas]}")
    hp = service.repo.cars_with_spec_value("hp", 181)
    print(f"  Автомобили с мощностью 181 л.с.: {[c['model'] for c in hp]}")

    print("\n-- Поиск по массиву неисправностей --")
    for d in service.repo.cars_with_defect("двигатель"):
        print(f"  {d['brand']} {d['model']}: {d['defects']}")

    print("\n-- Агрегация: статистика по маркам --")
    for row in service.brand_statistics():
        print(f"  {row['_id']}: {row['count']} шт, средняя цена {row['avg_price']:.0f}")

    print("\n-- Агрегация с $unwind: по неисправностям --")
    for row in service.defect_statistics():
        print(f"  {row['_id']}: {row['count']}")

    print("\n-- Redis: структуры данных --")
    service.record_client_recent("car-1", "Иванов")
    service.record_client_recent("car-4", "Иванов")
    print(f"  Последние обращения клиента Иванов: {service.recent_clients('Иванов')}")
    service.track_active("car-1", True)
    service.track_active("car-3", True)
    print(f"  Автомобилей в ремонте (Set): {service.active_count()}")
    service.brand_rating_add("Toyota", 200000)
    service.brand_rating_add("Kia", 150000)
    print(f"  Рейтинг марок по цене (ZSet): {service.brand_rating()}")
    print(f"  Счётчик обращений (INCR): {service.counter_reservations()}")

    print("\n-- Статус кэша --")
    print(f"  {service.cache_status()}")

    print("\n-- Benchmark: сравнение скорости MongoDB vs Redis --")
    result = service.benchmark(n=50)
    print(f"  Запросов: {result['requests']}")
    print(f"  MongoDB (без кэша): {result['mongo_avg_ms']:.3f} мс")
    print(f"  Redis (из кэша):    {result['redis_avg_ms']:.3f} мс")
    print(f"  Ускорение: в {result['speedup']} раз")

    print("\n-- Очистка кэша --")
    service.clear_cache()
    print(f"  Кэш очищен: {service.cache_status()}")


def main() -> None:
    db = MongoEmulator()
    cache = RedisEmulator()
    repo = CarRepository(db)
    service = AutoService(repo, cache)
    demo(service)


if __name__ == "__main__":
    main()