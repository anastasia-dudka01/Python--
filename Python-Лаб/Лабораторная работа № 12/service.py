"""Сервисный слой фитнес-клуба (лабораторная №12).

Бизнес-логика поверх Repository: валидация, статистика, запись на тренировку.
"""

from typing import List, Dict

from models import Client, Trainer, Training
from repository import FitnessRepository


class FitnessService:
    """Бизнес-логика фитнес-клуба."""

    def __init__(self, repository: FitnessRepository):
        self.repository = repository

    # --- Клиенты ---
    def register_client(self, name: str, age: int, phone: str) -> Client:
        if not name.strip():
            raise ValueError("Имя клиента не может быть пустым")
        if age < 14 or age > 90:
            raise ValueError("Возраст клиента должен быть в диапазоне 14-90")
        return self.repository.add_client(name, age, phone)

    # --- Тренеры ---
    def add_trainer(self, name: str, specialty: str) -> Trainer:
        if not name.strip() or not specialty.strip():
            raise ValueError("Имя и специализация тренера обязательны")
        return self.repository.add_trainer(name, specialty)

    def get_trainer(self, trainer_id: int) -> Trainer:
        trainer = self.repository.get_trainer(trainer_id)
        if trainer is None:
            raise ValueError(f"Тренер {trainer_id} не найден")
        return trainer

    # --- Тренировки ---
    def book_training(self, client_id: int, trainer_id: int,
                      date: str, kind: str, duration_min: int) -> Training:
        if self.repository.get_client(client_id) is None:
            raise ValueError(f"Клиент {client_id} не найден")
        if self.repository.get_trainer(trainer_id) is None:
            raise ValueError(f"Тренер {trainer_id} не найден")
        if not date or len(date) != 10:
            raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
        if duration_min <= 0 or duration_min > 300:
            raise ValueError("Длительность тренировки некорректна")
        return self.repository.book_training(
            client_id, trainer_id, date, kind, duration_min
        )

    # --- Статистика ---
    def training_count(self) -> int:
        return len(self.repository.get_all_trainings())

    def trainings_per_trainer(self) -> Dict[str, int]:
        trainers = {t.id: t.name for t in self.repository.get_all_trainers()}
        result = {name: 0 for name in trainers.values()}
        for tr in self.repository.get_all_trainings():
            name = trainers.get(tr.trainer_id, "?")
            result[name] += 1
        return result

    def busiest_trainer(self) -> str:
        per = self.trainings_per_trainer()
        if not per:
            return ""
        return max(per, key=per.get)

    def average_duration(self) -> float:
        trainings = self.repository.get_all_trainings()
        if not trainings:
            return 0.0
        return sum(t.duration_min for t in trainings) / len(trainings)

    def total_bookings(self) -> int:
        return len(self.repository.get_all_trainings())