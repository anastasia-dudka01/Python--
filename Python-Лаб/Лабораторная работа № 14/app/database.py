"""Конфигурация базы данных и сессии (лабораторная №14).

Используется SQLAlchemy ORM. Для локального запуска применяется встроенная
реляционная СУБД SQLite, интерфейс Engine/Session полностью повторяет работу
с PostgreSQL.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = "sqlite:///auto_service.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    """Зависимость FastAPI: создаёт сессию на время запроса и закрывает её."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()