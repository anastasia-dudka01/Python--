"""Репозиторий документного хранилища (лабораторная №13, вариант 7).

Выполняет операции MongoDB с коллекцией cars: CRUD, поиск по условию,
вложенные документы, массивы, агрегацию через pipeline. Агрегация и запросы
минимально зависят от конкретной СУБД и работают через эмулятор MongoDB.
"""

from typing import Any, Dict, List, Optional

from mongodb_emu import MongoEmulator


class CarRepository:
    """Репозиторий автомобилей поверх документного хранилища."""

    def __init__(self, db: MongoEmulator):
        self.cars = db.get_collection("cars")

    # --- CRUD ---
    def add_car(self, data: Dict[str, Any]) -> dict:
        """Добавляет документ автомобиля (вложенные данные - характеристики,
        неисправности, история обслуживания)."""
        self.cars.insert_one(data)
        return data

    def get_car(self, car_id) -> Optional[dict]:
        return self.cars.find_one({"_id": car_id})

    def find_by_any(self, field: str, value):
        return self.cars.find_one({field: value})

    def list_all(self) -> List[dict]:
        return self.cars.find().to_list()

    def update_car(self, car_id, fields: Dict[str, Any]) -> bool:
        res = self.cars.update_one({"_id": car_id}, {"$set": fields})
        return res["modified_count"] > 0

    def delete_car(self, car_id) -> bool:
        return self.cars.delete_one({"_id": car_id})["deleted_count"] > 0

    # --- Поиск и фильтрация ---
    def find_matching(self, query: Dict[str, Any]) -> List[dict]:
        return self.cars.find(query).to_list()

    def cars_newer_than(self, year: int) -> List[dict]:
        return self.cars.find({"year": {"$gte": year}}, sort=[("year", 1)]).to_list()

    def cars_of_owner(self, owner: str) -> List[dict]:
        return self.cars.find({"owner": {"$regex": owner}}).to_list()

    def cars_with_defect(self, defect: str) -> List[dict]:
        return self.cars.find({"defects": defect}).to_list()

    def cars_by_brand(self, brand: str) -> List[dict]:
        return self.cars.find({"brand": brand}).sort("year", -1).to_list()

    def in_service_cars(self) -> List[dict]:
        """Возвращает автомобили, находящиеся сейчас в работе (заявка открыта)."""
        return self.cars.find({"status": "в ремонте"}).to_list()

    # --- Вложенные документы / массивы ---
    def cars_with_spec_value(self, spec_key: str, value) -> List[dict]:
        key = f"specs.{spec_key}"
        return self.cars.find({key: value}).to_list()

    # --- Статистика ---
    def count(self) -> int:
        return self.cars.count_documents()

    # --- Агрегация ---
    def brand_statistics(self) -> List[dict]:
        """Агрегация: средняя цена и количество автомобилей по маркам."""
        return self.cars.aggregate([
            {"$group": {"_id": "$brand", "count": {"$sum": 1},
                        "avg_price": {"$avg": "$price"}}},
            {"$sort": {"count": -1}},
        ])

    def year_histogram(self) -> List[dict]:
        return self.cars.aggregate([
            {"$group": {"_id": "$year", "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ])

    def defect_statistics(self) -> List[dict]:
        """Агрегация с $unwind: количество по каждой неисправности."""
        return self.cars.aggregate([
            {"$unwind": "$defects"},
            {"$group": {"_id": "$defects", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ])

    def create_indexes(self) -> list:
        self.cars.create_index([("brand", 1)])
        self.cars.create_index([("owner", 1)])
        self.cars.create_index([("year", -1)])
        return self.cars.explain_indexes()