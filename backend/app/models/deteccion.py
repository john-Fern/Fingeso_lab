"""Tabla deteccion: un símbolo detectado en el plano (Deteccion del LAB4)."""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.conexion import Base

if TYPE_CHECKING:
    from app.models.cubicacion import Cubicacion

# Catálogo de la versión LAB5, en el orden en que se muestran (Luminaria, Enchufe, Interruptor).
CATEGORIAS: tuple[str, ...] = ("luminaria", "enchufe", "interruptor")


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

    cubicacion: Mapped["Cubicacion"] = relationship(back_populates="detecciones")
