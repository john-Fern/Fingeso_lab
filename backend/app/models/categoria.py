"""Tabla categoria: una fila por tipo de componente del catálogo (Categoria del LAB3). LAB6 · T15.

RF-13. El administrador decide qué categorías considera el análisis. Una categoría
deshabilitada no se borra (agregación en el LAB3: la categoría existe aunque no esté en uso),
solo deja de incluirse en los análisis siguientes. Las cubicaciones ya confirmadas no cambian,
porque sus cantidades quedaron guardadas en item_cubicacion.

Si la tabla está vacía (base recién creada o anterior a T15), las tres categorías se
consideran habilitadas: es el comportamiento del LAB5.
"""

from sqlalchemy import Boolean, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.database.conexion import Base

# Nombre visible de cada clave del catálogo (el mismo de la tabla de resultados y la planilla).
NOMBRES_CATEGORIA: dict[str, str] = {"luminaria": "Luminaria", "enchufe": "Enchufe", "interruptor": "Interruptor"}


class Categoria(Base):
    __tablename__ = "categoria"

    # luminaria, enchufe o interruptor: la misma clave que usan el detector y la API.
    clave: Mapped[str] = mapped_column(String(20), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(40))
    habilitada: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
