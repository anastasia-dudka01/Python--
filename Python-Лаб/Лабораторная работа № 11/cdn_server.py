"""Локальная имитация CDN: раздача статических ресурсов (лабораторная №11).

Часть III лабораторной работы. CDN (Content Delivery Network) - распределённая
сеть серверов для доставки контента с меньшей задержкой. Если внешний CDN
недоступен, допускается локальная имитация через отдельный сервер статического
контента.

Статические ресурсы: фотографии автомобилей, стили, скрипты.
Запуск:  python cdn_server.py
"""

import http.server
import socketserver
import pathlib
import os

STATIC_DIR = pathlib.Path(__file__).parent / "static"
PORT = 8001


class CdnHandler(http.server.SimpleHTTPRequestHandler):
    """Обработчик, отдающий файлы с заголовками кэширования (Cache-Control)."""

    def end_headers(self):
        # Для статического контента задаём время кэширования (cache busting)
        if self.path.endswith((".jpg", ".png", ".jpeg", ".webp")):
            self.send_header("Cache-Control", "public, max-age=3600")
        elif self.path.endswith(".css"):
            self.send_header("Cache-Control", "public, max-age=86400")
        elif self.path.endswith(".js"):
            self.send_header("Cache-Control", "public, max-age=86400")
        self.send_header("X-CDN-Cache", "MISS")
        super().end_headers()

    def log_message(self, format, *args):
        print(f"[CDN] {self.address_string()} {format % args}")


def main():
    os.chdir(STATIC_DIR)
    handler = CdnHandler
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"=== CDN (имитация) запущен на http://localhost:{PORT} ===")
        print("Доступные ресурсы:")
        for f in sorted(STATIC_DIR.rglob("*")):
            if f.is_file():
                rel = f.relative_to(STATIC_DIR).as_posix()
                print(f"  http://localhost:{PORT}/{rel}")
        httpd.serve_forever()


if __name__ == "__main__":
    main()