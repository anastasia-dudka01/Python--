"""Точка входа FastAPI-приложения автосервиса (лабораторная №14).

Запуск:  uvicorn app.main:app --reload
Документация OpenAPI:  /docs   или   /redoc
"""

from fastapi import FastAPI

from app.database import engine
from app.models.car import Base
from app.routers import cars

# создание таблиц при старте
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Автосервис REST API",
    description="Лабораторная работа №14 (вариант 7): автосервис - автомобили. "
                "REST API на FastAPI с SQLAlchemy, Pydantic, DI и OpenAPI.",
    version="1.0.0",
)

app.include_router(cars.router)


@app.get("/", tags=["root"])
def root():
    return {
        "app": "Автосервис REST API",
        "docs": "/docs",
        "endpoints": ["/cars", "/cars/{id}", "/cars/status/{status}"],
    }