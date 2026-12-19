"""TCP-клиент склада (вариант 7, лаб. №9).

Подключается к серверу, предоставляет пользователю меню команд,
формирует JSON-запрос, отправляет его, получает ответ и выводит результат.
"""

import socket
import json
import logging

from protocol import encode_message, decode_message

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("client")

HOST = "127.0.0.1"
PORT = 5000


class WarehouseClient:
    """Клиентское приложение для работы со складом."""

    def __init__(self, host: str = HOST, port: int = PORT) -> None:
        self.host = host
        self.port = port
        self.sock = None

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(5)
        self.sock.connect((self.host, self.port))

    def close(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None

    def request(self, command: str, data: dict) -> dict:
        """Отправляет запрос и получает ответ сервера."""
        if self.sock is None:
            self.connect()
        request = {"command": command, "data": data}
        self.sock.sendall(encode_message(request))
        buffer = b""
        while b"\n" not in buffer:
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            buffer += chunk
        line, _ = buffer.split(b"\n", 1)
        return decode_message(line)

    def _show_items(self, items) -> None:
        for item in items:
            print(f"  [{item['id']}] {item['name']} | {item['category']} | "
                  f"{item['quantity']} шт. (мин. {item['min_quantity']})")

    def menu(self) -> None:
        print("=== СКЛАД: TCP-клиент ===")
        while True:
            print("\n1. Получить список")
            print("2. Получить объект")
            print("3. Создать")
            print("4. Изменить")
            print("5. Удалить")
            print("6. Проверка остатков")
            print("0. Выход")
            choice = input("Введите команду: ").strip()
            if choice == "0":
                break
            try:
                self._run_choice(choice)
            except socket.timeout:
                print("Ошибка: тайм-аут ожидания ответа от сервера")
            except ConnectionRefusedError:
                print("Ошибка: сервер недоступен. Запустите server.py")
            except Exception as exc:
                print(f"Ошибка: {exc}")

    def _run_choice(self, choice: str) -> None:
        if choice == "1":
            resp = self.request("list", {})
            self._show_items(resp.get("data", []))
        elif choice == "2":
            item_id = int(input("id товара: "))
            resp = self.request("get", {"id": item_id})
            if resp["status"] == "ok":
                print(resp["data"])
            else:
                print(resp["error"])
        elif choice == "3":
            name = input("Название: ")
            cat = input("Категория: ")
            qty = int(input("Количество: "))
            min_q = int(input("Мин. остаток: "))
            resp = self.request("create", {"name": name, "category": cat,
                                           "quantity": qty, "min_quantity": min_q})
            print("Создано:", resp.get("data", resp.get("error")))
        elif choice == "4":
            item_id = int(input("id товара: "))
            fields = {}
            q = input("Новое название (Enter - не менять): ")
            if q:
                fields["name"] = q
            q = input("Новое количество (Enter - не менять): ")
            if q:
                fields["quantity"] = int(q)
            resp = self.request("update", {"id": item_id, **fields})
            print("Обновлено:", resp.get("data", resp.get("error")))
        elif choice == "5":
            item_id = int(input("id товара: "))
            resp = self.request("delete", {"id": item_id})
            print("Удалено:", resp.get("data", resp.get("error")))
        elif choice == "6":
            item_id = int(input("id товара: "))
            resp = self.request("check_stock", {"id": item_id})
            print("Остатки:", resp.get("data", resp.get("error")))


def main() -> None:
    client = WarehouseClient()
    try:
        client.menu()
    finally:
        client.close()


if __name__ == "__main__":
    main()