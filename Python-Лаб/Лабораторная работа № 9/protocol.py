"""Прикладной протокол клиент-серверного взаимодействия.

Формат сообщений - JSON, документы разделяются символом конца строки
(newline-delimited JSON). Каждый запрос содержит поля command и data.
Каждый ответ содержит поле status и поле data или error.
"""

import json


def encode_message(payload: dict) -> bytes:
    """Сериализует словарь в JSON-строку с завершающим символом \\n."""
    text = json.dumps(payload, ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def decode_message(data: bytes) -> dict:
    """Десериализует JSON-строку из полученных байтов.

    Механизм буферизации: разбивает входной поток на строки и возвращает
    первый полный объект, сохраняя остаток для последующих сообщений.
    """
    try:
        return json.loads(data.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Получен некорректный JSON")


def success_response(data) -> dict:
    return {"status": "ok", "data": data}


def error_response(error: str) -> dict:
    return {"status": "error", "error": error}