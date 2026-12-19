"""ORM-модели фитнес-клуба (лабораторная №12, вариант 7).

Сущности: Client (клиент), Trainer (тренер), Training (тренировка).
Задача: запись клиента на тренировку.

Модели описаны средствами SQLAlchemy 2.x (DeclarativeBase, mapped_column).
"""

from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей."""


class Client(Base):
    """Клиент фитнес-клуба."""

    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    phone: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)

    trainings: Mapped[list["Training"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Client({self.id}, {self.name})"


class Trainer(Base):
    """Тренер фитнес-клуба."""

    __tablename__ = "trainers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    specialty: Mapped[str] = mapped_column(String(120), nullable=False)

    trainings: Mapped[list["Training"]] = relationship(back_populates="trainer")

    def __repr__(self) -> str:
        return f"Trainer({self.id}, {self.name})"


class Training(Base):
    """Тренировка (связь клиента и тренера)."""

    __tablename__ = "trainings"
    __table_args__ = (UniqueConstraint("client_id", "date", name="uq_client_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    trainer_id: Mapped[int] = mapped_column(ForeignKey("trainers.id", ondelete="CASCADE"))
    date: Mapped[str] = mapped_column(String(10), nullable=False)  # YYYY-MM-DD
    kind: Mapped[str] = mapped_column(String(120), nullable=False)  # вид тренировки
    duration_min: Mapped[int] = mapped_column(Integer, nullable=False)

    client: Mapped["Client"] = relationship(back_populates="trainings")
    trainer: Mapped["Trainer"] = relationship(back_populates="trainings")

    def __repr__(self) -> str:
        return (f"Training({self.id}, client={self.client_id}, "
                f"trainer={self.trainer_id}, date={self.date})")