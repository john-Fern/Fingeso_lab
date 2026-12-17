"""Tabla deteccion: un símbolo del plano (Deteccion del LAB4).

LAB6 · T05 (estado de edición). Además del tipo y del centro, cada detección guarda:
- origen: AUTOMATICO si la entregó el modelo y MANUAL si la agregó el proyectista (RF-10).
  Es la enumeración OrigenDeteccion del LAB3.
- tipo_original: la categoría que entregó el modelo. Si difiere de `tipo`, la detección fue
  reclasificada (RF-08). Las manuales no tienen tipo original.
- excluida: el proyectista la marcó como falsa detección (RF-09). No se borra, para poder
  restaurarla y para que el cambio quede identificable; solo deja de contarse (RF-06).
"""

import enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Float, ForeignKey, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.conexion import Base

if TYPE_CHECKING:
    from app.models.cubicacion import Cubicacion

# Catálogo de la versión LAB5, en el orden en que se muestran (Luminaria, Enchufe, Interruptor).
CATEGORIAS: tuple[str, ...] = ("luminaria", "enchufe", "interruptor")


class OrigenDeteccion(str, enum.Enum):
    AUTOMATICO = "AUTOMATICO"
    MANUAL = "MANUAL"


# Nombre de cada origen en la API.
ORIGEN_API: dict[OrigenDeteccion, str] = {
    OrigenDeteccion.AUTOMATICO: "auto",
    OrigenDeteccion.MANUAL: "manual",
}


class Deteccion(Base):
    __tablename__ = "deteccion"

    # Este id es el ID del símbolo que ve el proyectista.
    id: Mapped[int] = mapped_column(primary_key=True)
    cubicacion_id: Mapped[int] = mapped_column(
        ForeignKey("cubicacion.id", ondelete="CASCADE"), index=True
    )
    tipo: Mapped[str] = mapped_column(String(20))
    # Centro del símbolo en píxeles del plano original; puede faltar.
    x: Mapped[float | None] = mapped_column(Float)
    y: Mapped[float | None] = mapped_column(Float)
    # T05. Se guarda como texto para que la migración sea igual en SQLite y PostgreSQL.
    origen: Mapped[str] = mapped_column(
        String(10), default=OrigenDeteccion.AUTOMATICO.value,
        server_default=OrigenDeteccion.AUTOMATICO.value,
    )
    tipo_original: Mapped[str | None] = mapped_column(String(20))
    excluida: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())

    cubicacion: Mapped["Cubicacion"] = relationship(back_populates="detecciones")
