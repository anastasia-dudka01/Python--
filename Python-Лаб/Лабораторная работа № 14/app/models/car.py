"""ORM-модели автосервиса (лабораторная №14, вариант 7).

Сущность Car (автомобиль) для REST API /cars. Описана средствами
SQLAlchemy 2.x (DeclarativeBase, Mapped, mapped_column).
"""

from sqlalchemy import String, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Базовый класс для ORM-моделей."""


class Car(Base):
    """Автомобиль автосервиса."""

    __tablename__ = "cars"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand: Mapped[str] = mapped_column(String(120), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    owner: Mapped[str] = mapped_column(String(120), nullable=False)
    mileage: Mapped[int] = mapped_column(Integer, default=0)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="в ремонте")

    def __repr__(self) -> str:
        return (f"Car({self.id}, {self.brand} {self.model}, "
                f"{self.year}, {self.status})")