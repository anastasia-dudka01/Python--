"""Главный модуль лабораторной работы №12 (вариант 7 - фитнес-клуб).

Консольное приложение работы с реляционной БД через SQLAlchemy ORM:
Client, Trainer, Training. Демонстрирует CRUD, связи, поиск, фильтрацию,
сортировку, транзакцию.

Запуск:  python main.py
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, Client, Trainer, Training
from repository import FitnessRepository
from service import FitnessService


DATABASE = "sqlite:///fitness.db"


def demo(service: FitnessService) -> None:
    print("=== ФИТНЕС-КЛУБ: работа с БД через SQLAlchemy ORM (вариант 7) ===\n")

    print("-- Регистрация клиентов --")
    c1 = service.register_client("Иванов Иван", 25, "79030000001")
    c2 = service.register_client("Петров Пётр", 32, "79030000002")
    c3 = service.register_client("Сидорова Анна", 29, "79030000003")
    print(f"  Добавлены: {c1.name}, {c2.name}, {c3.name}")

    print("\n-- Добавление тренеров --")
    t1 = service.add_trainer("Кузнецов Алексей", "фитнес")
    t2 = service.add_trainer("Смирнова Мария", "пилатес")
    print(f"  Тренеры: {t1.name} ({t1.specialty}), {t2.name} ({t2.specialty})")

    print("\n-- Запись клиентов на тренировки --")
    tr1 = service.book_training(c1.id, t1.id, "2026-01-10", "силовая", 60)
    tr2 = service.book_training(c2.id, t1.id, "2026-01-11", "кардио", 45)
    tr3 = service.book_training(c3.id, t2.id, "2026-01-12", "пилатес", 50)
    print(f"  {tr1}")

    print("\n-- Попытка повторной записи клиента на тот же день --")
    try:
        service.book_training(c1.id, t1.id, "2026-01-10", "йога", 30)
    except ValueError as exc:
        print(f"  Ошибка: {exc}")

    print("\n-- Связи: тренировки клиента --")
    for tr in service.repository.trainings_by_client(c1.id):
        print(f"  {tr.date} {tr.kind} у тренера {tr.trainer.name}")

    print("\n-- Фильтрация/сортировка --")
    for tr in service.repository.trainings_sorted_by_date():
        print(f"  [{tr.date}] {tr.client.name} -> {tr.trainer.name}: {tr.kind}")

    print("\n-- Статистика --")
    print(f"  Всего тренировок: {service.training_count()}")
    print(f"  Тренировки по тренерам: {service.trainings_per_trainer()}")
    print(f"  Самый загруженный тренер: {service.busiest_trainer()}")
    print(f"  Средняя длительность: {service.average_duration():.0f} мин")

    print("\n-- Транзакция: изменение специализации тренера --")
    service.repository.bulk_update_trainer_specialty(t1.id, "функциональный тренинг")
    print(f"  Новая специализация {t1.name}: {service.get_trainer(t1.id).specialty}")

    print("\n-- Отмена тренировки и удаление клиента --")
    service.repository.cancel_training(tr3.id)
    service.repository.delete_client(c3.id)
    print(f"  Тренировок осталось: {service.training_count()}")


def main() -> None:
    engine = create_engine(DATABASE, echo=False)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        repo = FitnessRepository(session)
        service = FitnessService(repo)
        session.query(Training).delete()
        session.query(Client).delete()
        session.query(Trainer).delete()
        session.commit()
        demo(service)
    finally:
        session.close()


if __name__ == "__main__":
    main()