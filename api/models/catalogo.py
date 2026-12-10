"""
BarrioYa — Modelos Pydantic: Catálogo
Refleja la estructura del CATALOG definido en menu-page.js del frontend.
"""

from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator


class CatalogItem(BaseModel):
    """Un producto o servicio dentro de un negocio/categoría."""
    id: str | None = None
    name: str
    price: int
    emoji: str
    type: str = "product"            # "product" | "service"
    provider: str | None = None      # Solo para servicios
    zone: str | None = None          # Zona del proveedor
    duration: str | None = None      # Duración estimada del servicio


class CatalogItemCreate(BaseModel):
    """Payload para crear un producto o servicio desde el panel admin."""
    id_comercio: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=2, max_length=120)
    price: int = Field(ge=0, le=50_000_000)
    emoji: str = Field(default="🛍️", max_length=8)
    type: Literal["product", "service"] = "product"
    provider: str | None = Field(default=None, max_length=80)
    zone: str | None = Field(default=None, max_length=80)
    duration: str | None = Field(default=None, max_length=40)

    @field_validator("type", mode="before")
    @classmethod
    def _normalize_type(cls, v: object) -> str:
        val = str(v or "product").strip().lower()
        if val in ("servicio", "service"):
            return "service"
        if val in ("producto", "product", ""):
            return "product"
        return val


class Business(BaseModel):
    """Un negocio o categoría de servicio del catálogo hiperlocal."""
    id: str                          # Key interna (ej. "panaderia", "mascotas")
    name: str                        # Nombre visible (ej. "Panadería Don José")
    emoji: str
    category: str                    # "domicilios" | "mascotas" | "mandados" | "tecnicos"
    zone: str
    lat: float | None = None
    lng: float | None = None
    address: str | None = None
    hours: str | None = None
    phone: str | None = None
    items: list[CatalogItem]


class BusinessCreate(BaseModel):
    """Payload para afiliar/crear un nuevo comercio con su ubicación y cuenta opcional."""
    id: str = Field(pattern=r"^[a-z0-9_-]{2,40}$")
    name: str = Field(min_length=2, max_length=100)
    emoji: str = Field(default="🏪", max_length=8)
    category: Literal["domicilios", "mascotas", "mandados", "tecnicos"] = "domicilios"
    zone: str = Field(min_length=2, max_length=80)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    address: str = Field(default="", max_length=160)
    hours: str = Field(default="7:00 AM - 9:00 PM", max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    owner_email: EmailStr | None = None
    owner_password: str | None = Field(default=None, min_length=6, max_length=120)
    owner_name: str | None = Field(default=None, max_length=80)


class BusinessUpdate(BaseModel):
    """Payload para editar los datos o coordenadas de un comercio."""
    name: str | None = Field(default=None, min_length=2, max_length=100)
    emoji: str | None = Field(default=None, max_length=8)
    category: Literal["domicilios", "mascotas", "mandados", "tecnicos"] | None = None
    zone: str | None = Field(default=None, min_length=2, max_length=80)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    address: str | None = Field(default=None, max_length=160)
    hours: str | None = Field(default=None, max_length=80)
    phone: str | None = Field(default=None, max_length=30)


class CatalogResponse(BaseModel):
    """Respuesta completa del catálogo."""
    businesses: list[Business]
    total_businesses: int
    total_items: int
