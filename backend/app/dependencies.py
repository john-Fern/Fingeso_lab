"""Dependencias compartidas por los routers.

Los routers no escriben SQL: reciben el repositorio por inyección de dependencias
(patrón Repository del LAB4). Así las pruebas pueden reemplazarlo por uno en memoria.
"""

import os
from pathlib import Path
from typing import Protocol

from fastapi import Depends, HTTPException

from app.config import Config, obtener_config
from app.services.servicio_planos import ServicioPlanos


class RepositorioPlanos(Protocol):
    """Lo que la funcionalidad Cargar necesita de RepositorioCubicaciones (P2-01)."""

    def crear_plano(self, nombre: str, archivo_original: str, ruta_temporal: str) -> int:
        """Crea el plano y su cubicación en PENDIENTE_ANALISIS. Devuelve el id del plano."""
        ...


def obtener_repositorio() -> RepositorioPlanos:
    """Entrega el repositorio de PostgreSQL.

    Pendiente de integrar con P2-01: reemplazar el cuerpo por la creación de
    RepositorioCubicaciones (con su sesión de SQLAlchemy) cuando esté en `lab5`.
    """
    if os.getenv("LAB5_LOCAL_ML") == "1":
        from app.local_demo import repositorio_demo
        return repositorio_demo()
    raise HTTPException(
        status_code=503,
        detail="La persistencia aún no está disponible: falta integrar el repositorio (P2-01).",
    )


def obtener_servicio_planos(config: Config = Depends(obtener_config)) -> ServicioPlanos:
    return ServicioPlanos(Path(config.upload_dir), raster=os.getenv("LAB5_LOCAL_ML") == "1")
