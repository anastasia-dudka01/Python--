"""REST маршруты автосервиса (лабораторная №14, вариант 7).

Endpoints: GET /cars, GET /cars/{id}, POST /cars, PATCH /cars/{id},
DELETE /cars/{id}, GET /cars/status/{status} (статистика).
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.car import CarCreate, CarOut, CarUpdate
from app.repositories.car_repository import CarRepository
from app.services.car_service import CarService

router = APIRouter(prefix="/cars", tags=["cars"])


def get_service(db: Session = Depends(get_db)) -> CarService:
    """Dependency Injection FastAPI: создаёт сервис с репозиторием."""
    return CarService(CarRepository(db))


@router.get("", response_model=List[CarOut])
def list_cars(
    skip: int = 0,
    limit: int = 100,
    sort: Optional[str] = "id",
    desc: bool = False,
    brand: Optional[str] = None,
    status_: Optional[str] = None,
    category: Optional[str] = None,
    service: CarService = Depends(get_service),
):
    """Возвращает список автомобилей с пагинацией, фильтрацией, сортировкой."""
    cars = service.list_cars(skip=skip, limit=limit, sort_by=sort, desc=desc,
                             brand=brand,
                             status=status_,
                             category=category)
    return [service.to_out(c) for c in cars]


@router.get("/{car_id}", response_model=CarOut)
def get_car(car_id: int, service: CarService = Depends(get_service)):
    """Возвращает автомобиль по идентификатору."""
    return service.to_out(service.get_car(car_id))


@router.post("", response_model=CarOut, status_code=status.HTTP_201_CREATED)
def create_car(data: CarCreate, service: CarService = Depends(get_service)):
    """Создаёт новый автомобиль."""
    return service.to_out(service.create_car(data))


@router.patch("/{car_id}", response_model=CarOut)
def update_car(car_id: int, data: CarUpdate,
               service: CarService = Depends(get_service)):
    """Частично обновляет автомобиль."""
    return service.to_out(service.update_car(car_id, data))


@router.put("/{car_id}", response_model=CarOut)
def replace_car(car_id: int, data: CarCreate,
                service: CarService = Depends(get_service)):
    """Полностью заменяет автомобиль (PUT)."""
    car = service.get_car(car_id)
    return service.to_out(service.repo.update(car, data.model_dump()))


@router.delete("/{car_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_car(car_id: int, service: CarService = Depends(get_service)):
    """Удаляет автомобиль."""
    service.delete_car(car_id)


@router.get("/status/{status}")
def cars_by_status(status: str, service: CarService = Depends(get_service)):
    """Возвращает статистику автомобилей по состоянию."""
    return {"status": status, "count": service.count_by_status(status)}