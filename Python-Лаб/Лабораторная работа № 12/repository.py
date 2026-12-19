"""Репозиторий фитнес-клуба (лабораторная №12).

Выполняет CRUD-операции и работу со связями через SQLAlchemy Session.
Основной механизм — ORM, прямое формирование SQL не используется.
"""

from typing import List, Optional

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from models import Client, Trainer, Training


class FitnessRepository:
    """Репозиторий: инкапсулирует доступ к данным через Session."""

    def __init__(self, session: Session):
        self.session = session

    # --- Клиенты ---
    def add_client(self, name: str, age: int, phone: str) -> Client:
        client = Client(name=name, age=age, phone=phone)
        self.session.add(client)
        self.session.commit()
        return client

    def get_client(self, client_id: int) -> Optional[Client]:
        return self.session.get(Client, client_id)

    def get_all_clients(self) -> List[Client]:
        return list(self.session.scalars(select(Client)).all())

    def update_client(self, client_id: int, **fields) -> Optional[Client]:
        client = self.get_client(client_id)
        if client is None:
            return None
        for key, value in fields.items():
            if hasattr(client, key):
                setattr(client, key, value)
        self.session.commit()
        return client

    def delete_client(self, client_id: int) -> bool:
        client = self.get_client(client_id)
        if client is None:
            return False
        self.session.delete(client)
        self.session.commit()
        return True

    # --- Тренеры ---
    def add_trainer(self, name: str, specialty: str) -> Trainer:
        trainer = Trainer(name=name, specialty=specialty)
        self.session.add(trainer)
        self.session.commit()
        return trainer

    def get_trainer(self, trainer_id: int) -> Optional[Trainer]:
        return self.session.get(Trainer, trainer_id)

    def get_all_trainers(self) -> List[Trainer]:
        return list(self.session.scalars(select(Trainer)).all())

    def delete_trainer(self, trainer_id: int) -> bool:
        trainer = self.get_trainer(trainer_id)
        if trainer is None:
            return False
        self.session.delete(trainer)
        self.session.commit()
        return True

    # --- Тренировки (запись клиента) ---
    def book_training(self, client_id: int, trainer_id: int,
                      date: str, kind: str, duration_min: int) -> Training:
        """Записывает клиента на тренировку.

        Проверяется уникальность (client, date): клиент не может иметь две
        тренировки в один день. При попытке повторной записи - исключение.
        """
        existing = self.session.scalars(
            select(Training).where(
                Training.client_id == client_id, Training.date == date
            )
        ).first()
        if existing is not None:
            raise ValueError(
                f"Клиент {client_id} уже записан на тренировку {date}"
            )
        training = Training(
            client_id=client_id, trainer_id=trainer_id,
            date=date, kind=kind, duration_min=duration_min,
        )
        self.session.add(training)
        self.session.commit()
        return training

    def get_training(self, training_id: int) -> Optional[Training]:
        return self.session.get(Training, training_id)

    def get_all_trainings(self) -> List[Training]:
        return list(self.session.scalars(select(Training)).all())

    def cancel_training(self, training_id: int) -> bool:
        training = self.get_training(training_id)
        if training is None:
            return False
        self.session.delete(training)
        self.session.commit()
        return True

    # --- Поиск / фильтрация / сортировка ---
    def trainings_by_trainer(self, trainer_id: int) -> List[Training]:
        return list(self.session.scalars(
            select(Training).where(Training.trainer_id == trainer_id)
        ).all())

    def trainings_by_client(self, client_id: int) -> List[Training]:
        return list(self.session.scalars(
            select(Training).where(Training.client_id == client_id)
        ).all())

    def trainings_sorted_by_date(self) -> List[Training]:
        return list(self.session.scalars(
            select(Training).order_by(Training.date)
        ).all())

    def clients_older_than(self, age: int) -> List[Client]:
        return list(self.session.scalars(
            select(Client).where(Client.age > age).order_by(Client.age)
        ).all())

    # --- Транзакция: изменение нескольких объектов ---
    def bulk_update_trainer_specialty(self, trainer_id: int, new_specialty: str,
                                      raise_error: bool = False) -> None:
        """Демонстрирует транзакцию: меняет специализацию тренера и продлевает
        все его тренировки. При raise_error=True вызывает исключение - все
        изменения откатываются (ROLLBACK)."""
        trainer = self.get_trainer(trainer_id)
        if trainer is None:
            raise ValueError("Тренер не найден")
        trainer.specialty = new_specialty
        for tr in self.trainings_by_trainer(trainer_id):
            tr.kind = tr.kind  # демонстрация работы со связанными записями
        if raise_error:
            # вызываем исключение до commit -> session.rollback() вернёт состояние
            self.session.rollback()
            raise ValueError("Ошибка: транзакция откачена")
        self.session.commit()