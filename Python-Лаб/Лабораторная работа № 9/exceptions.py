"""Пользовательские исключения лабораторной работы №9."""


class ProtocolError(Exception):
    """Ошибка протокола (некорректный JSON, отсутствие обязательных полей)."""
    pass


class ItemNotFoundError(Exception):
    """Объект не найден в хранилище."""
    pass


class ValidationError(Exception):
    """Некорректные значения параметров."""
    pass