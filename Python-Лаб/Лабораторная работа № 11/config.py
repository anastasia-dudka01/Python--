"""Конфигурация подключения к базе данных (лабораторная №11).

Для локального запуска без внешних серверов используется SQLite
(встраиваемая реляционная БД). Реальная СУБД (PostgreSQL) подключается через
переменные окружения в production-конфигурации.
"""

import os
import pathlib

BASE_DIR = pathlib.Path(__file__).resolve().parent

# SQLite: путь к файлу базы данных
DB_FILE = os.getenv("DB_FILE", str(BASE_DIR / "auto_service.db"))
DB_PATH = DB_FILE

# Параметры PostgreSQL (для production-окружения)
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "auto_service")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

DATABASE_URL = (
    f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}"

# CDN / статические ресурсы (имитация)
CDN_BASE_URL = os.getenv("CDN_BASE_URL", "http://localhost:8001/static/")