from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TipoCliente(str, Enum):
    minorista = "minorista"
    mayorista = "mayorista"
    corporativo = "corporativo"


class OrdenListadoCliente(str, Enum):
    fecha_asc = "fecha_asc"
    fecha_desc = "fecha_desc"
    nombre_asc = "nombre_asc"
    nombre_desc = "nombre_desc"


class ClienteBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=80, example="Ana Gómez")
    email: str = Field(
        ...,
        pattern=r"^[\w.+-]+@[\w.-]+\.\w{2,}$",
        example="ana@empresa.com",
    )
    documento: str = Field(
        ...,
        min_length=6,
        max_length=14,
        example="30123456789",
    )
    tipo: TipoCliente = Field(..., example=TipoCliente.minorista)
    activo: bool = True


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=2, max_length=80)
    email: Optional[str] = Field(
        None, pattern=r"^[\w.+-]+@[\w.-]+\.\w{2,}$"
    )
    documento: Optional[str] = Field(None, min_length=6, max_length=14)
    tipo: Optional[TipoCliente] = None
    activo: Optional[bool] = None


class ClienteRead(ClienteBase):
    id: int
    fecha_registro: datetime


class ClienteElegibilidadResponse(BaseModel):
    """Respuesta de reglas de negocio sobre operación del cliente."""

    tipo: TipoCliente
    activo: bool
    antiguedad_dias: int
    puede_solicitar_credito: bool
    limite_credito_sugerido: float
    requiere_revision: bool
    detalle: str
