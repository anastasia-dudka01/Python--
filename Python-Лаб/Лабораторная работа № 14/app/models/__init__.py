"""Объединяет ORM-модели модуля."""

from app.models.car import Base, Car

__all__ = ["Base", "Car"]