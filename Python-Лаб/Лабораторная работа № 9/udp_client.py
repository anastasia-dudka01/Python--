"""UDP-клиент лабораторной работы №9 (дополнительное задание).

Запрашивает статистику склада у UDP-сервера. Запуск: python udp_client.py
"""

import socket

UDP_HOST = "127.0.0.1"
UDP_PORT = 5001


def main() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)
    try:
        sock.sendto(b"get_stats", (UDP_HOST, UDP_PORT))
        data, addr = sock.recvfrom(2048)
        print("Статистика склада (UDP):", data.decode("utf-8"))
    except socket.timeout:
        print("Ошибка: тайм-аут, ответ UDP-сервера не получен")
    finally:
        sock.close()


if __name__ == "__main__":
    main()