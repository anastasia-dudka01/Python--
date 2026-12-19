"""Автоматические тесты лабораторной работы №9 (вариант 7 - склад).

Тесты: Repository (2), Service (2), протокол (1).
Запуск из папки lab9:  python -m pytest tests -v
"""

import json

import pytest

from models import Item
from repository import ItemRepository
from service import ItemService
from protocol import encode_message, decode_message
from exceptions import ItemNotFoundError, ValidationError


# --- Тесты Repository ---
def test_repository_add_and_get():
    repo = ItemRepository()
    item = repo.add(Item(0, "Болт", "крепеж", 100, 10))
    assert item.id == 1
    got = repo.get(1)
    assert got is not None
    assert got.name == "Болт"


def test_repository_get_missing_raises():
    repo = ItemRepository()
    with pytest.raises(ItemNotFoundError):
        repo.get_required(999)


def test_repository_update_and_delete():
    repo = ItemRepository()
    item = repo.add(Item(0, "Гайка", "крепеж", 50, 5))
    repo.update(item.id, quantity=30)
    assert repo.get(item.id).quantity == 30
    repo.delete(item.id)
    assert repo.get(item.id) is None


# --- Тесты Service ---
def test_service_create_valid_item():
    service = ItemService(ItemRepository())
    item = service.create_item({"name": "Масло", "category": "расходники",
                                "quantity": 40, "min_quantity": 20})
    assert item.name == "Масло"
    assert item.id == 1


def test_service_invalid_quantity():
    service = ItemService(ItemRepository())
    with pytest.raises(ValidationError):
        service.create_item({"name": "X", "quantity": -1, "min_quantity": 0})


def test_service_missing_name():
    service = ItemService(ItemRepository())
    with pytest.raises(ValidationError):
        service.create_item({"quantity": 10, "min_quantity": 0})


def test_check_stock_low_and_ok():
    service = ItemService(ItemRepository())
    low = service.create_item({"name": "Двигатель", "quantity": 3, "min_quantity": 5})
    ok = service.create_item({"name": "Подшипник", "quantity": 50, "min_quantity": 5})
    r1 = service.check_stock(low.id)
    r2 = service.check_stock(ok.id)
    assert r1["status"] == "низкий_остаток"
    assert r2["status"] == "в_норме"


# --- Тесты протокола ---
def test_protocol_encode_decode():
    original = {"command": "get", "data": {"id": 5}}
    encoded = encode_message(original)
    assert encoded.endswith(b"\n")
    decoded = decode_message(encoded)
    assert decoded == original


def test_protocol_invalid_json():
    with pytest.raises(ValueError):
        decode_message(b"not a json")

def test_protocol_roundtrip_unicode():
    payload = {"command": "create", "data": {"name": "Болт М8"}}
    assert decode_message(encode_message(payload)) == payload