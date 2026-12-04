"""Modelos de la base de datos (P2-01), con los nombres de tabla acordados en T00.

- plano: nombre, archivo original y ruta temporal. Su id es el `project_id` de la API.
- cubicacion: plano, estado y motivo de error (un plano tiene una cubicación).
- deteccion: cubicación, tipo, x e y (las detecciones vigentes de la cubicación).

Corresponden a Plano, Cubicacion y Deteccion de la Figura 3a del LAB4.
"""

from app.models.cubicacion import ESTADO_API, Cubicacion, EstadoCubicacion
from app.models.deteccion import CATEGORIAS, Deteccion
from app.models.plano import Plano

__all__ = ["CATEGORIAS", "ESTADO_API", "Cubicacion", "Deteccion", "EstadoCubicacion", "Plano"]
