"""Репозиторий автосервиса с доступом к реляционной БД через SQL (лабораторная №11).

Локальная реализация использует SQLite (встраиваемая СУБД) - это позволяет
запускать программу без внешнего сервера БД. Код репозитория не привязан к
способу хранения: через переменную окружения DB_FILE можно указать файл БД.

Репозиторий выполняет SQL-запросы (без ORM), защищаясь от SQL injection через
параметризованные запросы. Реализованы CRUD, фильтрация, JOIN и транзакционная
операция создания заказа со списанием запчастей (BEGIN IMMEDIATE / ROLLBACK).
"""

import sqlite3
import threading
from typing import List, Optional, Dict

from config import DB_PATH

lock = threading.Lock()


class AutoServiceRepository:
    """Репозиторий автосервиса в реляционной БД (SQLite по умолчанию)."""

    def __init__(self, connection=None, db_path: str = None):
        if connection is not None:
            self.conn = connection
        else:
            self.conn = sqlite3.connect(db_path or DB_PATH, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
        self._owns = connection is None
        self.init_db()

    # --- Инициализация схемы и тестовых данных ---
    def init_db(self) -> None:
        """Создаёт таблицы и наполняет их тестовыми данными при первом запуске."""
        with lock:
            cur = self.conn.cursor()
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    email TEXT
                );

                CREATE TABLE IF NOT EXISTS cars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    brand TEXT NOT NULL,
                    model TEXT NOT NULL,
                    year INTEGER CHECK (year >= 1886),
                    owner_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                    mileage INTEGER NOT NULL CHECK (mileage >= 0) DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'готов',
                    UNIQUE (brand, model, owner_id)
                );

                CREATE TABLE IF NOT EXISTS parts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    price REAL NOT NULL CHECK (price >= 0),
                    quantity INTEGER NOT NULL CHECK (quantity >= 0) DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS repair_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    car_id INTEGER NOT NULL REFERENCES cars(id) ON DELETE CASCADE,
                    description TEXT,
                    status TEXT NOT NULL DEFAULT 'открыт',
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS order_parts (
                    order_id INTEGER NOT NULL REFERENCES repair_orders(id) ON DELETE CASCADE,
                    part_id INTEGER NOT NULL REFERENCES parts(id) ON DELETE CASCADE,
                    quantity INTEGER NOT NULL CHECK (quantity > 0),
                    PRIMARY KEY (order_id, part_id)
                );

                CREATE INDEX IF NOT EXISTS idx_cars_brand ON cars(brand);
                CREATE INDEX IF NOT EXISTS idx_orders_status ON repair_orders(status);
                CREATE INDEX IF NOT EXISTS idx_cars_owner ON cars(owner_id);
                """
            )
            self.conn.commit()
            # Наполнение тестовыми данными, если таблица cars пуста
            if cur.execute("SELECT COUNT(*) AS n FROM cars").fetchone()["n"] == 0:
                self._seed(cur)
                self.conn.commit()

    def _seed(self, cur) -> None:
        cur.executemany(
            "INSERT INTO clients (name, phone, email) VALUES (?, ?, ?)",
            [
                ("Иванов Иван", "79031112233", "ivanov@example.com"),
                ("Петров Пётр", "79032223344", "petrov@example.com"),
                ("Сидоров Алексей", "79033334455", "sidorov@example.com"),
                ("Козлов Дмитрий", "79034445566", "kozlov@example.com"),
                ("Новикова Анна", "79035556677", "novikova@example.com"),
            ],
        )
        cur.executemany(
            "INSERT INTO cars (brand, model, year, owner_id, mileage, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("Lada", "Vesta", 2020, 1, 45000, "в ремонте"),
                ("Kia", "Rio", 2019, 2, 60000, "готов"),
                ("Toyota", "Camry", 2021, 3, 30000, "в ремонте"),
                ("Lada", "Granta", 2018, 4, 75000, "на обслуживании"),
                ("Hyundai", "Creta", 2022, 5, 12000, "готов"),
                ("Volkswagen", "Polo", 2017, 1, 80000, "в ремонте"),
                ("Skoda", "Rapid", 2020, 2, 40000, "готов"),
                ("Nissan", "Qashqai", 2019, 3, 55000, "на обслуживании"),
                ("Renault", "Duster", 2016, 4, 95000, "готов"),
                ("BMW", "X5", 2021, 5, 20000, "в ремонте"),
            ],
        )
        cur.executemany(
            "INSERT INTO parts (name, price, quantity) VALUES (?, ?, ?)",
            [
                ("Тормозные колодки", 2500.00, 30),
                ("Масло моторное", 1800.00, 50),
                ("Аккумулятор", 6000.00, 10),
                ("Свеча зажигания", 400.00, 80),
                ("Фильтр воздушный", 700.00, 40),
            ],
        )
        cur.executemany(
            "INSERT INTO repair_orders (car_id, description, status) VALUES (?, ?, ?)",
            [
                (1, "Замена тормозных колодок", "в работе"),
                (3, "Замена масла и фильтра", "открыт"),
                (6, "Диагностика двигателя", "выполнен"),
                (10, "Замена аккумулятора", "в работе"),
                (2, "Плановое ТО", "открыт"),
            ],
        )
        cur.executemany(
            "INSERT INTO order_parts (order_id, part_id, quantity) VALUES (?, ?, ?)",
            [
                (1, 1, 2),
                (1, 4, 4),
                (2, 2, 1),
                (2, 5, 1),
                (4, 3, 1),
            ],
        )

    # --- Автомобили ---
    def get_all_cars(self) -> List[Dict]:
        rows = self.conn.execute("SELECT * FROM cars").fetchall()
        return [dict(r) for r in rows]

    def get_car(self, car_id: int) -> Optional[Dict]:
        r = self.conn.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        return dict(r) if r else None

    def create_car(self, data: Dict) -> Dict:
        with self.conn:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO cars (brand, model, year, owner_id, mileage, status) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (data["brand"], data["model"], data["year"], data["owner_id"],
                 data.get("mileage", 0), data.get("status", "готов")),
            )
            car_id = cur.lastrowid
            cur.execute("SELECT * FROM cars WHERE id = ?", (car_id,))
            return dict(cur.fetchone())

    def update_car(self, car_id: int, data: Dict) -> Optional[Dict]:
        with self.conn:
            cur = self.conn.cursor()
            cur.execute(
                "UPDATE cars SET mileage = COALESCE(?, mileage), "
                "status = COALESCE(?, status) WHERE id = ?",
                (data.get("mileage"), data.get("status"), car_id),
            )
            cur.execute("SELECT * FROM cars WHERE id = ?", (car_id,))
            r = cur.fetchone()
            return dict(r) if r else None

    def delete_car(self, car_id: int) -> bool:
        with self.conn:
            cur = self.conn.cursor()
            cur.execute("DELETE FROM cars WHERE id = ?", (car_id,))
            return cur.rowcount > 0

    def cars_in_repair(self) -> List[Dict]:
        rows = self.conn.execute(
            "SELECT c.*, cl.name AS owner_name FROM cars c "
            "JOIN clients cl ON cl.id = c.owner_id "
            "WHERE c.status IN ('в ремонте', 'на обслуживании')"
        ).fetchall()
        return [dict(r) for r in rows]

    # --- Транзакционная операция ---
    def create_order_with_parts(self, car_id: int, description: str,
                                parts: List[Dict]) -> Dict:
        """Создание заказа и списание запчастей в одной транзакции.

        Если одна из операций завершается ошибкой (например, недостаточно
        запчастей), производится ROLLBACK.
        """
        with self.conn:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO repair_orders (car_id, description, status) "
                "VALUES (?, ?, 'открыт')",
                (car_id, description),
            )
            order_id = cur.lastrowid

            for part in parts:
                cur.execute(
                    "SELECT quantity FROM parts WHERE id = ?",
                    (part["part_id"],),
                )
                row = cur.fetchone()
                if row is None:
                    raise ValueError(f"Деталь {part['part_id']} не найдена")
                if row["quantity"] < part["quantity"]:
                    raise ValueError(f"Недостаточно детали {part['part_id']}")
                cur.execute(
                    "UPDATE parts SET quantity = quantity - ? WHERE id = ?",
                    (part["quantity"], part["part_id"]),
                )
                cur.execute(
                    "INSERT INTO order_parts (order_id, part_id, quantity) "
                    "VALUES (?, ?, ?)",
                    (order_id, part["part_id"], part["quantity"]),
                )
            cur.execute("SELECT * FROM repair_orders WHERE id = ?", (order_id,))
            return dict(cur.fetchone())

    # --- Статистические запросы (демонстрация SQL) ---
    def cars_by_brand(self) -> List[Dict]:
        rows = self.conn.execute(
            "SELECT brand, COUNT(*) AS cnt FROM cars GROUP BY brand ORDER BY cnt DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def avg_mileage(self) -> Optional[float]:
        return self.conn.execute("SELECT AVG(mileage) AS a FROM cars").fetchone()["a"]

    def close(self):
        if self._owns and self.conn:
            self.conn.close()