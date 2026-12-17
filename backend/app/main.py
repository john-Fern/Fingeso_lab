"""Punto de entrada de la API REST (componente ApiRest del LAB4).

La API solo recibe las peticiones y delega en los servicios. Hay un router por
funcionalidad del LAB5: carga (Persona 1), análisis (Persona 3) y resultados (Persona 2).
En LAB6 se suman revisión (Persona 1) y exportación, historial y catálogo (Persona 2).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.config import obtener_config
from app.database import abrir_sesion, crear_tablas
from app.database.repositorio import RepositorioCubicaciones
from app.dependencies import repositorio_en_memoria
from app.routers import analisis, carga, catalogo, exportacion, historial, resultados, revision
from app.services.servicio_cubicacion import ServicioCubicacion
from app.services.servicio_planos import ServicioPlanos

logger = logging.getLogger(__name__)


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    """P2-01: crea las tablas de PostgreSQL al iniciar (create_all).

    Si la base aún no está arriba, la API parte igual: las tablas se crean en la primera
    petición que use el repositorio, y mientras tanto esas peticiones responden 503.
    """
    if not repositorio_en_memoria():
        config = obtener_config()
        try:
            crear_tablas(config.database_url)
            _reintentar_limpieza(config)
        except SQLAlchemyError as error:
            logger.warning("PostgreSQL no disponible al iniciar; se reintentará en la primera petición: %s", error)
    yield


def _reintentar_limpieza(config) -> None:
    """LAB6 · T11. Retira las copias temporales que una confirmación no alcanzó a borrar."""
    with abrir_sesion(config.database_url) as sesion:
        retiradas = ServicioCubicacion(
            RepositorioCubicaciones(sesion), ServicioPlanos(config.upload_dir)
        ).limpiar_pendientes()
    if retiradas:
        logger.info("Se retiraron %s copias temporales pendientes.", retiradas)


def crear_app() -> FastAPI:
    config = obtener_config()

    app = FastAPI(
        title="API Cubicación de planos eléctricos",
        description="FISO · LAB6 · Revisión, confirmación, exportación, historial, catálogo y pruebas",
        version="0.1.0",
        lifespan=ciclo_de_vida,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        # LAB6 · T13: el navegador solo deja leer el nombre de la planilla si se expone.
        expose_headers=["Content-Disposition"],
    )

    app.include_router(carga.router)
    app.include_router(analisis.router)
    app.include_router(resultados.router)
    app.include_router(revision.router)
    app.include_router(exportacion.router)
    app.include_router(historial.router)
    app.include_router(catalogo.router)

    @app.get("/api/health", tags=["salud"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = crear_app()
