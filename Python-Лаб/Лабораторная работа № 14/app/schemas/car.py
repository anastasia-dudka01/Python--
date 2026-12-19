"""Pydantic-схемы REST API автосервиса (лабораторная №14).

Описывают входные и выходные данные endpoints /cars, обеспечивают валидацию
полей при помощи Pydantic.
"""

from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class CarBase(BaseModel):
    brand: str = Field(..., min_length=1, max_length=120, description="Марка")
    model: str = Field(..., min_length=1, max_length=120, description="Модель")
    year: int = Field(..., ge=1950, le=2100, description="Год выпуска")
    owner: str = Field(..., min_length=1, max_length=120, description="Владелец")
    mileage: int = Field(0, ge=0, description="Пробег")
    category: str = Field(..., min_length=1, max_length=60, description="Категория")
    status: str = Field("в ремонте", max_length=60, description="Состояние")


class CarCreate(CarBase):
    """Данные для создания автомобиля."""


class CarUpdate(BaseModel):
    """Данные для частичного обновления автомобиля (PATCH)."""

    brand: Optional[str] = Field(None, min_length=1, max_length=120)
    model: Optional[str] = Field(None, min_length=1, max_length=120)
    year: Optional[int] = Field(None, ge=1950, le=2100)
    owner: Optional[str] = Field(None, min_length=1, max_length=120)
    mileage: Optional[int] = Field(None, ge=0)
    category: Optional[str] = Field(None, min_length=1, max_length=60)
    status: Optional[str] = Field(None, max_length=60)


class CarOut(CarBase):
    """Автомобиль, возвращаемый API."""

    model_config = ConfigDict(from_attributes=True)
    id: int