"""Dependencias compartidas por los routers.

Los routers no escriben SQL: reciben el repositorio por inyección de dependencias
(patrón Repository del LAB4). Así las pruebas pueden reemplazarlo por uno en memoria.
"""

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from fastapi import Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.config import Config, obtener_config
from app.database import abrir_sesion
from app.database.repositorio import RepositorioCubicaciones
from app.services.servicio_catalogo import ServicioCatalogo
from app.services.servicio_cubicacion import ServicioCubicacion
from app.services.servicio_planos import ServicioPlanos


class RepositorioPlanos(Protocol):
    """Lo que la funcionalidad Cargar necesita de RepositorioCubicaciones (P2-01)."""

    def buscar_cubicacion(self, project_id: int) -> dict | None: ...

    def crear_plano(self, nombre: str, archivo_original: str, ruta_temporal: str) -> int:
        """Crea el plano y su cubicación en PENDIENTE_ANALISIS. Devuelve el id del plano."""
        ...


def repositorio_en_memoria() -> bool:
    """REPOSITORIO=memoria usa el repositorio temporal de la demo, sin PostgreSQL (un solo worker)."""
    return os.getenv("REPOSITORIO", "postgres").strip().lower() == "memoria"


def obtener_repositorio(config: Config = Depends(obtener_config)) -> Iterator[RepositorioPlanos]:
    """Entrega RepositorioCubicaciones con una sesión de PostgreSQL por petición (P2-01).

    Si la base de datos no responde, la API contesta 503 antes de hacer cualquier cambio.
    """
    if repositorio_en_memoria():
        from app.local_demo import repositorio_demo
        yield repositorio_demo()
        return
    try:
        sesion = abrir_sesion(config.database_url)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=503,
            detail="No se pudo conectar con la base de datos. "
            "Revisa que PostgreSQL esté en ejecución (python tools/lab6.py db).",
        ) from error
    try:
        yield RepositorioCubicaciones(sesion)
    finally:
        sesion.close()


def obtener_servicio_planos(config: Config = Depends(obtener_config)) -> ServicioPlanos:
    return ServicioPlanos(Path(config.upload_dir), raster=os.getenv("LAB5_LOCAL_ML", "1") == "1")


def obtener_servicio_cubicacion(
    repositorio=Depends(obtener_repositorio),
    planos: ServicioPlanos = Depends(obtener_servicio_planos),
) -> ServicioCubicacion:
    """LAB6 · T06 a T11. Reglas de revisión sobre el mismo repositorio de la petición."""
    return ServicioCubicacion(repositorio, planos)


def obtener_servicio_catalogo(repositorio=Depends(obtener_repositorio)) -> ServicioCatalogo:
    """LAB6 · T15. El catálogo usa la misma sesión que el resto de la petición (FastAPI
    reutiliza obtener_repositorio dentro de una misma petición)."""
    return ServicioCatalogo(repositorio.catalogo())
