"""Автоматические тесты лабораторной работы №12 (вариант 7 - фитнес-клуб).

Тесты покрывают: CRUD клиентов и тренеров, запись на тренировку и её
уникальность, связи, поиск/фильтрацию/сортировку, статистику, транзакцию.

Запуск из папки lab12:  python -m pytest tests -v
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, Client, Trainer, Training
from repository import FitnessRepository
from service import FitnessService


@pytest.fixture
def service():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    repo = FitnessRepository(session)
    yield FitnessService(repo)
    session.close()


@pytest.fixture
def populated(service):
    c1 = service.register_client("Иванов", 25, "79030000001")
    c2 = service.register_client("Петров", 32, "79030000002")
    t1 = service.add_trainer("Кузнецов", "фитнес")
    t2 = service.add_trainer("Смирнова", "пилатес")
    return {"service": service, "c1": c1, "c2": c2, "t1": t1, "t2": t2}


# --- CRUD клиентов ---
def test_register_client(service):
    c = service.register_client("Новый", 30, "79039999999")
    assert c.id >= 1
    assert c.name == "Новый"


def test_get_client_with_parentheses(populated):
    c = populated["service"].repository.get_client(populated["c1"].id)
    assert c.name == "Иванов"


def test_update_client(populated):
    s = populated["service"]
    s.repository.update_client(populated["c1"].id, age=35)
    assert s.repository.get_client(populated["c1"].id).age == 35


def test_delete_client(populated):
    s = populated["service"]
    assert s.repository.delete_client(populated["c2"].id) is True
    assert s.repository.get_client(populated["c2"].id) is None


# --- Валидация ---
def test_register_client_invalid_age(service):
    with pytest.raises(ValueError):
        service.register_client("X", 10, "79031111111")
    with pytest.raises(ValueError):
        service.register_client("X", 95, "79031111111")


def test_register_client_empty_name(service):
    with pytest.raises(ValueError):
        service.register_client("   ", 20, "79031111112")


# --- Запись на тренировку ---
def test_book_training(populated):
    s = populated["service"]
    tr = s.book_training(populated["c1"].id, populated["t1"].id, "2026-02-01", "силовая", 60)
    assert tr.client_id == populated["c1"].id
    assert tr.trainer_id == populated["t1"].id


def test_duplicate_booking_same_day_raises(populated):
    s = populated["service"]
    s.book_training(populated["c1"].id, populated["t1"].id, "2026-02-01", "силовая", 60)
    with pytest.raises(ValueError):
        s.book_training(populated["c1"].id, populated["t2"].id, "2026-02-01", "йога", 30)


def test_book_missing_client_raises(populated):
    s = populated["service"]
    with pytest.raises(ValueError):
        s.book_training(999, populated["t1"].id, "2026-02-01", "силовая", 60)


def test_book_invalid_duration_raises(populated):
    s = populated["service"]
    with pytest.raises(ValueError):
        s.book_training(populated["c1"].id, populated["t1"].id, "2026-02-01", "силовая", 0)


# --- Отмена тренировки ---
def test_cancel_training(populated):
    s = populated["service"]
    tr = s.book_training(populated["c1"].id, populated["t1"].id, "2026-02-05", "кардио", 40)
    assert s.repository.cancel_training(tr.id) is True
    assert s.repository.get_training(tr.id) is None


# --- Связи / фильтрация / сортировка ---
def test_trainings_by_client(populated):
    s = populated["service"]
    s.book_training(populated["c1"].id, populated["t1"].id, "2026-03-01", "силовая", 60)
    s.book_training(populated["c1"].id, populated["t2"].id, "2026-03-03", "пилатес", 50)
    assert len(s.repository.trainings_by_client(populated["c1"].id)) == 2


def test_trainings_sorted_by_date(populated):
    s = populated["service"]
    s.book_training(populated["c1"].id, populated["t1"].id, "2026-03-10", "a", 30)
    s.book_training(populated["c2"].id, populated["t1"].id, "2026-03-05", "b", 30)
    dates = [t.date for t in s.repository.trainings_sorted_by_date()]
    assert dates == sorted(dates)


def test_clients_older_than(populated):
    s = populated["service"]
    older = s.repository.clients_older_than(28)
    names = [c.name for c in older]
    assert "Петров" in names


# --- Статистика ---
def test_training_count_and_per_trainer(populated):
    s = populated["service"]
    s.book_training(populated["c1"].id, populated["t1"].id, "2026-04-01", "силовая", 60)
    s.book_training(populated["c2"].id, populated["t1"].id, "2026-04-02", "кардио", 45)
    s.book_training(populated["c1"].id, populated["t2"].id, "2026-04-03", "пилатес", 50)
    assert s.training_count() == 3
    per = s.trainings_per_trainer()
    assert per[populated["t1"].name] == 2
    assert s.busiest_trainer() == populated["t1"].name


def test_average_duration(populated):
    s = populated["service"]
    s.book_training(populated["c1"].id, populated["t1"].id, "2026-05-01", "a", 60)
    s.book_training(populated["c1"].id, populated["t2"].id, "2026-05-02", "b", 40)
    assert s.average_duration() == pytest.approx(50.0)


# --- Транзакция ---
def test_transaction_commit_applies(populated):
    s = populated["service"]
    s.repository.bulk_update_trainer_specialty(populated["t1"].id, "функциональный")
    assert s.repository.get_trainer(populated["t1"].id).specialty == "функциональный"


def test_transaction_rollback_on_error(populated):
    s = populated["service"]
    with pytest.raises(ValueError):
        s.repository.bulk_update_trainer_specialty(
            populated["t1"].id, "НОВОЕ", raise_error=True
        )
    # после ROLLBACK специализация осталась прежней
    assert s.repository.get_trainer(populated["t1"].id).specialty == "фитнес"