"""Punto de entrada de la API REST (componente ApiRest del LAB4).

La API solo recibe las peticiones y delega en los servicios. Hay un router por
funcionalidad del LAB5: carga (Persona 1), análisis (Persona 3) y resultados (Persona 2).
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.config import obtener_config
from app.database import crear_tablas
from app.dependencies import repositorio_en_memoria
from app.routers import analisis, carga, resultados

logger = logging.getLogger(__name__)


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    """P2-01: crea las tablas de PostgreSQL al iniciar (create_all).

    Si la base aún no está arriba, la API parte igual: las tablas se crean en la primera
    petición que use el repositorio, y mientras tanto esas peticiones responden 503.
    """
    if not repositorio_en_memoria():
        try:
            crear_tablas(obtener_config().database_url)
        except SQLAlchemyError as error:
            logger.warning("PostgreSQL no disponible al iniciar; se reintentará en la primera petición: %s", error)
    yield


def crear_app() -> FastAPI:
    config = obtener_config()

    app = FastAPI(
        title="API Cubicación de planos eléctricos",
        description="FISO · LAB5 · Implementación parcial",
        version="0.1.0",
        lifespan=ciclo_de_vida,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(carga.router)
    app.include_router(analisis.router)
    app.include_router(resultados.router)
    if os.getenv("LAB5_LOCAL_ML") == "1":
        from app.local_demo import router as demo_router
        app.include_router(demo_router)

    @app.get("/api/health", tags=["salud"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = crear_app()
