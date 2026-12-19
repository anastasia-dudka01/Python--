"""Демонстрация работы REST API автосервиса (лабораторная №14).

Выполняет HTTP-запросы через FastAPI TestClient и выводит результаты,
иллюстрируя CRUD, пагинацию, фильтрацию, сортировку и статистику.

Запуск:  python demo_api.py
"""

from fastapi.testclient import TestClient

from app.main import app


def main() -> None:
    client = TestClient(app)
    print("=== АВТОСЕРВИС: REST API на FastAPI (вариант 7) ===\n")

    print("-- Создание автомобилей (POST /cars) --")
    cars = [
        {"brand": "Toyota", "model": "Camry", "year": 2020,
         "owner": "Иванов Иван", "mileage": 45000, "category": "седан",
         "status": "в ремонте"},
        {"brand": "Kia", "model": "Rio", "year": 2019,
         "owner": "Петров Пётр", "mileage": 30000, "category": "хэтчбек",
         "status": "готов"},
        {"brand": "Lada", "model": "Vesta", "year": 2021,
         "owner": "Сидорова Анна", "mileage": 5000, "category": "седан",
         "status": "в ремонте"},
        {"brand": "Toyota", "model": "Corolla", "year": 2018,
         "owner": "Кузнецов Алексей", "mileage": 90000, "category": "седан",
         "status": "ожидает запчасти"},
    ]
    ids = []
    for c in cars:
        r = client.post("/cars", json=c)
        d = r.json()
        ids.append(d["id"])
        print(f"  {r.status_code} -> id={d['id']} {d['brand']} {d['model']}")

    print("\n-- Получение автомобиля (GET /cars/{id}) --")
    r = client.get(f"/cars/{ids[0]}")
    d = r.json()
    print(f"  {r.status_code} -> {d['brand']} {d['model']}, "
          f"год {d['year']}, статус: {d['status']}")

    print("\n-- Ошибка: отсутствующий id (GET /cars/9999) --")
    r = client.get("/cars/9999")
    print(f"  {r.status_code} -> {r.json()['detail']}")

    print("\n-- Список с пагинацией (GET /cars?skip=0&limit=2) --")
    r = client.get("/cars", params={"skip": 0, "limit": 2})
    print(f"  {r.status_code} -> возвращено {len(r.json())} авто")

    print("\n-- Фильтрация по марке (GET /cars?brand=Toyota) --")
    r = client.get("/cars", params={"brand": "Toyota"})
    print(f"  {r.status_code} -> {len(r.json())} авто Toyota")

    print("\n-- Сортировка по году убыванию (GET /cars?sort=year&desc=true) --")
    r = client.get("/cars", params={"sort": "year", "desc": True})
    print(f"  {r.status_code} -> годы: {[c['year'] for c in r.json()]}")

    print("\n-- Обновление статуса (PATCH /cars/{id}) --")
    r = client.patch(f"/cars/{ids[0]}", json={"status": "готов к выдаче"})
    print(f"  {r.status_code} -> статус: {r.json()['status']}")

    print("\n-- Статистика по статусу (GET /cars/status/в ремонте) --")
    r = client.get("/cars/status/в ремонте")
    print(f"  {r.status_code} -> в ремонте: {r.json()['count']}")

    print("\n-- Удаление автомобиля (DELETE /cars/{id}) --")
    r = client.delete(f"/cars/{ids[-1]}")
    print(f"  {r.status_code} -> удалён (No Content)")

    print("\n-- OpenAPI-документация (/openapi.json) --")
    r = client.get("/openapi.json")
    paths = ", ".join(sorted(r.json()["paths"].keys()))
    print(f"  {r.status_code} -> endpoints: {paths}")


if __name__ == "__main__":
    main()