"""UDP-часть лабораторной работы №9 (дополнительное задание).

Операция получения статистики склада через UDP. Отсутствие гарантированной
доставки допустимо, поскольку статистика - некритичная справочная операция:
при потере одного пакета клиент может повторить запрос или просто обновить
информацию позже.

Запуск сервера UDP вместе с TCP-сервером не требуется - скрипт запускается
отдельно:  python udp_server.py  и  python udp_client.py
"""

import socket
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("udp")

UDP_HOST = "127.0.0.1"
UDP_PORT = 5001


def run_udp_server() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_HOST, UDP_PORT))
    logger.info("UDP-сервер статистики запущен на %s:%d", UDP_HOST, UDP_PORT)
    # Демонстрационные данные (в реальном приложении брались бы из репозитория)
    stats = {"total_items": 87, "low_stock": 12, "items_in_stock": 75}
    try:
        while True:
            data, addr = sock.recvfrom(1024)
            logger.info("Запрос от %s", addr)
            response = json.dumps(stats, ensure_ascii=False).encode("utf-8")
            sock.sendto(response, addr)
    except KeyboardInterrupt:
        logger.info("UDP-сервер остановлен")
    finally:
        sock.close()


if __name__ == "__main__":
    run_udp_server()