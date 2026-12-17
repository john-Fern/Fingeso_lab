"""Modelos de la base de datos (P2-01), con los nombres de tabla acordados en T00.

- plano: nombre, archivo original y ruta temporal. Su id es el `project_id` de la API.
- cubicacion: plano, estado, motivo de error, versión y fecha de revisión.
- deteccion: cubicación, tipo, x, y, origen, tipo original y exclusión (LAB6 · T05).
- item_cubicacion: totales confirmados por categoría (LAB6 · T09).
- categoria: catálogo de componentes, habilitados o no para el análisis (LAB6 · T15).

Corresponden a Plano, Cubicacion, Deteccion, ItemCubicacion y Categoria de la Figura 3a del LAB4.
"""

from app.models.categoria import NOMBRES_CATEGORIA, Categoria
from app.models.cubicacion import ESTADO_API, Cubicacion, EstadoCubicacion, ItemCubicacion
from app.models.deteccion import CATEGORIAS, ORIGEN_API, Deteccion, OrigenDeteccion
from app.models.plano import Plano

__all__ = [
    "CATEGORIAS", "ESTADO_API", "NOMBRES_CATEGORIA", "ORIGEN_API", "Categoria", "Cubicacion",
    "Deteccion", "EstadoCubicacion", "ItemCubicacion", "OrigenDeteccion", "Plano",
]
