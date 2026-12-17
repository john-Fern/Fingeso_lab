"""Tablas cubicacion e item_cubicacion (Cubicacion e ItemCubicacion del LAB4).

LAB6 · T05 y T09:
- Dos estados nuevos del modelo de estados del LAB3: REVISADA (el proyectista confirmó, RF-11)
  y CANCELADA (descartó la cubicación). Ninguno admite más ediciones.
- version: aumenta con cada cambio. El cliente envía la versión que está viendo y, si otra
  petición cambió la cubicación entretanto, la edición se rechaza (409) en vez de pisar datos.
- fecha_revision: cuándo se confirmó.
- ItemCubicacion: los totales confirmados por categoría. Se guardan una vez, al confirmar,
  y son la única fuente de las cantidades revisadas (RNF-04).
"""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.conexion import Base

if TYPE_CHECKING:
    from app.models.deteccion import Deteccion
    from app.models.plano import Plano


class EstadoCubicacion(str, enum.Enum):
    PENDIENTE_ANALISIS = "PENDIENTE_ANALISIS"
    PENDIENTE_REVISION = "PENDIENTE_REVISION"
    FALLIDA = "FALLIDA"
    REVISADA = "REVISADA"
    CANCELADA = "CANCELADA"


# Nombre de cada estado en la API (contrato acordado en T00, ampliado en LAB6).
ESTADO_API: dict[EstadoCubicacion, str] = {
    EstadoCubicacion.PENDIENTE_ANALISIS: "uploaded",
    EstadoCubicacion.PENDIENTE_REVISION: "analyzed",
    EstadoCubicacion.FALLIDA: "failed",
    EstadoCubicacion.REVISADA: "reviewed",
    EstadoCubicacion.CANCELADA: "cancelled",
}


class Cubicacion(Base):
    __tablename__ = "cubicacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    plano_id: Mapped[int] = mapped_column(ForeignKey("plano.id", ondelete="CASCADE"), unique=True)
    estado: Mapped[EstadoCubicacion] = mapped_column(
        Enum(EstadoCubicacion, name="estado_cubicacion"),
        default=EstadoCubicacion.PENDIENTE_ANALISIS,
    )
    # Motivo del último análisis fallido; vacío en los demás estados.
    motivo_error: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    fecha_revision: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    plano: Mapped["Plano"] = relationship(back_populates="cubicacion")
    detecciones: Mapped[list["Deteccion"]] = relationship(
        back_populates="cubicacion",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Deteccion.id",
    )
    items: Mapped[list["ItemCubicacion"]] = relationship(
        back_populates="cubicacion",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ItemCubicacion.id",
    )


class ItemCubicacion(Base):
    """Cantidad confirmada de una categoría (una fila por categoría, también las que valen 0)."""

    __tablename__ = "item_cubicacion"
    __table_args__ = (UniqueConstraint("cubicacion_id", "categoria"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cubicacion_id: Mapped[int] = mapped_column(
        ForeignKey("cubicacion.id", ondelete="CASCADE"), index=True
    )
    categoria: Mapped[str] = mapped_column(String(20))
    cantidad: Mapped[int] = mapped_column(Integer)

    cubicacion: Mapped["Cubicacion"] = relationship(back_populates="items")
