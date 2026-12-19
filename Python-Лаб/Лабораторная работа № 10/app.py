"""Flask REST API автосервиса (вариант 7, лаб. №10).

Запуск:  python app.py    (сервер на 127.0.0.1:5000)
"""

from flask import Flask, request, jsonify
from models import Car
from repository import CarRepository
from service import CarService
from exceptions import CarNotFoundError, ValidationError

app = Flask(__name__)

repository = CarRepository()
service = CarService(repository)


def _seed():
    for data in [
        {"brand": "Lada", "model": "Vesta", "year": 2020, "owner": "Иванов", "mileage": 45000, "status": "в ремонте"},
        {"brand": "Kia", "model": "Rio", "year": 2019, "owner": "Петров", "mileage": 60000, "status": "готов"},
        {"brand": "Toyota", "model": "Camry", "year": 2021, "owner": "Сидоров", "mileage": 30000, "status": "в ремонте"},
        {"brand": "Lada", "model": "Granta", "year": 2018, "owner": "Козлов", "mileage": 75000, "status": "на обслуживании"},
    ]:
        service.create_car(data)


_seed()


@app.errorhandler(CarNotFoundError)
def handle_not_found(error):
    return jsonify({"error": str(error), "code": "CAR_NOT_FOUND"}), 404


@app.errorhandler(ValidationError)
def handle_validation(error):
    return jsonify({"error": str(error), "code": "VALIDATION_ERROR"}), 400


@app.get("/cars")
def get_cars():
    brand = request.args.get("brand")
    min_m = request.args.get("min_mileage", type=int)
    max_m = request.args.get("max_mileage", type=int)
    sort = request.args.get("sort")
    order = request.args.get("order", "asc")
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", type=int)
    return jsonify(service.get_cars(brand, min_m, max_m, sort, order, page, limit))


@app.get("/cars/<int:car_id>")
def get_car(car_id):
    return jsonify(service.get_car(car_id).to_dict())


@app.post("/cars")
def create_car():
    return jsonify(service.create_car(request.get_json() or {}).to_dict()), 201


@app.put("/cars/<int:car_id>")
def update_car(car_id):
    return jsonify(service.update_car(car_id, request.get_json() or {}).to_dict())


@app.patch("/cars/<int:car_id>")
def patch_car(car_id):
    return jsonify(service.patch_car(car_id, request.get_json() or {}).to_dict())


@app.delete("/cars/<int:car_id>")
def delete_car(car_id):
    service.delete_car(car_id)
    return "", 204


@app.get("/cars/in-repair")
def cars_in_repair():
    cars = service.cars_in_repair()
    return jsonify([c.to_dict() for c in cars])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)