"""Tabla cubicacion: estado del análisis de un plano (Cubicacion del LAB4)."""

import enum
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.conexion import Base

if TYPE_CHECKING:
    from app.models.deteccion import Deteccion
    from app.models.plano import Plano


class EstadoCubicacion(str, enum.Enum):
    PENDIENTE_ANALISIS = "PENDIENTE_ANALISIS"
    PENDIENTE_REVISION = "PENDIENTE_REVISION"
    FALLIDA = "FALLIDA"


# Nombre de cada estado en la API (contrato acordado en T00).
ESTADO_API: dict[EstadoCubicacion, str] = {
    EstadoCubicacion.PENDIENTE_ANALISIS: "uploaded",
    EstadoCubicacion.PENDIENTE_REVISION: "analyzed",
    EstadoCubicacion.FALLIDA: "failed",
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

    plano: Mapped["Plano"] = relationship(back_populates="cubicacion")
    detecciones: Mapped[list["Deteccion"]] = relationship(
        back_populates="cubicacion",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Deteccion.id",
    )
