"""Tabla plano: el plano que sube el proyectista (Plano del LAB4)."""

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.conexion import Base

if TYPE_CHECKING:
    from app.models.cubicacion import Cubicacion


class Plano(Base):
    __tablename__ = "plano"

    # Este id es el project_id que expone la API.
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String)
    archivo_original: Mapped[str] = mapped_column(String)
    # Copia temporal con nombre UUID (RNF-02); el archivo original del usuario no se guarda.
    ruta_temporal: Mapped[str | None] = mapped_column(String)

    cubicacion: Mapped["Cubicacion"] = relationship(
        back_populates="plano", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )
