"""TCP-сервер склада (вариант 7, лаб. №9).

Ожидает подключения клиентов, разбирает JSON-запросы, выполняет команды
сервиса и отправляет JSON-ответы. Обрабатывается несколько клиентов
одновременно с помощью threading.
"""

import socket
import json
import logging
import threading

from models import Item
from repository import ItemRepository
from service import ItemService
from protocol import success_response, error_response
from exceptions import ItemNotFoundError, ValidationError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("server")

HOST = "127.0.0.1"
PORT = 5000


class WarehouseServer:
    """Сетевой сервер, отделяющий сетевой уровень от бизнес-логики."""

    def __init__(self, host: str = HOST, port: int = PORT) -> None:
        self.host = host
        self.port = port
        self.service = ItemService(ItemRepository())
        self._seed()

    def _seed(self) -> None:
        self.service.create_item({"name": "Болт", "category": "крепеж",
                                  "quantity": 500, "min_quantity": 100})
        self.service.create_item({"name": "Гайка", "category": "крепеж",
                                  "quantity": 200, "min_quantity": 100})
        self.service.create_item({"name": "Двигатель", "category": "запчасти",
                                  "quantity": 8, "min_quantity": 10})
        self.service.create_item({"name": "Масло моторное", "category": "расходники",
                                  "quantity": 40, "min_quantity": 20})

    def _handle_command(self, command: str, data: dict) -> dict:
        """Выполняет команду протокола и возвращает ответный словарь."""
        if command == "list":
            items = self.service.list_items()
            return success_response([i.to_dict() for i in items])

        if command == "get":
            item_id = data.get("id")
            if not isinstance(item_id, int):
                raise ValidationError("Поле id должно быть целым числом")
            return success_response(self.service.get_item(item_id).to_dict())

        if command == "create":
            return success_response(self.service.create_item(data).to_dict())

        if command == "update":
            item_id = data.get("id")
            if not isinstance(item_id, int):
                raise ValidationError("Поле id должно быть целым числом")
            payload = {k: v for k, v in data.items() if k != "id"}
            return success_response(self.service.update_item(item_id, payload).to_dict())

        if command == "delete":
            item_id = data.get("id")
            if not isinstance(item_id, int):
                raise ValidationError("Поле id должно быть целым числом")
            self.service.delete_item(item_id)
            return success_response({"deleted": item_id})

        if command == "check_stock":
            item_id = data.get("id")
            if not isinstance(item_id, int):
                raise ValidationError("Поле id должно быть целым числом")
            return success_response(self.service.check_stock(item_id))

        if command == "ping":
            return success_response({"message": "pong"})

        return error_response(f"Неизвестная команда: {command}")

    def _process_request(self, request_str: str) -> dict:
        try:
            request = json.loads(request_str)
        except json.JSONDecodeError:
            return error_response("Некорректный JSON")
        if "command" not in request:
            return error_response("Отсутствует обязательное поле command")
        command = request["command"]
        data = request.get("data") or {}
        logger.info("Command: %s", command)
        try:
            return self._handle_command(command, data)
        except ItemNotFoundError as exc:
            return error_response(str(exc))
        except ValidationError as exc:
            return error_response(str(exc))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Ошибка обработки команды")
            return error_response(f"Внутренняя ошибка: {exc}")

    def _handle_client(self, conn: socket.socket, addr) -> None:
        client_addr = f"{addr[0]}:{addr[1]}"
        logger.info("Client connected: %s", client_addr)
        buffer = b""
        conn.settimeout(30)
        try:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line.strip():
                        continue
                    response = self._process_request(line.decode("utf-8"))
                    conn.sendall((json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8"))
        except socket.timeout:
            logger.warning("Client %s: тайм-аут, соединение закрыто", client_addr)
        except ConnectionResetError:
            logger.info("Client %s: соединение сброшено", client_addr)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Ошибка обработки клиента %s", client_addr)
        finally:
            conn.close()
            logger.info("Client disconnected: %s", client_addr)

    def start(self) -> None:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((self.host, self.port))
        server_socket.listen()
        logger.info("Сервер запущен на %s:%d", self.host, self.port)
        try:
            while True:
                conn, addr = server_socket.accept()
                thread = threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True)
                thread.start()
        except KeyboardInterrupt:
            logger.info("Сервер остановлен")
        finally:
            server_socket.close()


if __name__ == "__main__":
    server = WarehouseServer()
    server.start()