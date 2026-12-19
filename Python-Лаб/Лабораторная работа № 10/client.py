"""HTTP-клиент REST API автосервиса (лабораторная №10).

Запуск:  python client.py   (сервер должен быть запущен: python app.py)
"""

import requests

BASE = "http://127.0.0.1:5000"


def menu():
    print("=========================")
    print("       REST CLIENT")
    print("=========================")
    print("1. Получить список")
    print("2. Получить объект")
    print("3. Создать")
    print("4. Изменить (PUT)")
    print("5. Частично изменить (PATCH)")
    print("6. Удалить")
    print("7. Фильтрация")
    print("8. Автомобили в ремонте")
    print("0. Выход")


def create_input():
    return {
        "brand": input("Марка: "),
        "model": input("Модель: "),
        "year": int(input("Год: ")),
        "owner": input("Владелец: "),
        "mileage": int(input("Пробег: ")),
        "status": input("Статус: "),
    }


def main():
    while True:
        menu()
        choice = input("Выберите действие: ").strip()
        try:
            if choice == "1":
                r = requests.get(f"{BASE}/cars", timeout=10)
                print(r.status_code, r.json())
            elif choice == "2":
                cid = int(input("id: "))
                r = requests.get(f"{BASE}/cars/{cid}", timeout=10)
                print(r.status_code, r.json())
            elif choice == "3":
                r = requests.post(f"{BASE}/cars", json=create_input(), timeout=10)
                print(r.status_code, r.json())
            elif choice == "4":
                cid = int(input("id: "))
                r = requests.put(f"{BASE}/cars/{cid}", json=create_input(), timeout=10)
                print(r.status_code, r.json())
            elif choice == "5":
                cid = int(input("id: "))
                body = {}
                q = input("Пробег (Enter - не менять): ")
                if q:
                    body["mileage"] = int(q)
                q = input("Статус (Enter - не менять): ")
                if q:
                    body["status"] = q
                r = requests.patch(f"{BASE}/cars/{cid}", json=body, timeout=10)
                print(r.status_code, r.json())
            elif choice == "6":
                cid = int(input("id: "))
                r = requests.delete(f"{BASE}/cars/{cid}", timeout=10)
                print(r.status_code)
            elif choice == "7":
                brand = input("Марка (Enter - все): ")
                r = requests.get(f"{BASE}/cars", params={"brand": brand}, timeout=10)
                print(r.status_code, r.json())
            elif choice == "8":
                r = requests.get(f"{BASE}/cars/in-repair", timeout=10)
                print(r.status_code, r.json())
            elif choice == "0":
                break
        except requests.exceptions.ConnectionError:
            print("Ошибка: сервер недоступен. Запустите app.py")


if __name__ == "__main__":
    main()