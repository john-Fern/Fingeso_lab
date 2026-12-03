"""Punto de entrada de la API REST (componente ApiRest del LAB4).

La API solo recibe las peticiones y delega en los servicios. Hay un router por
funcionalidad del LAB5: carga (Persona 1), análisis (Persona 3) y resultados (Persona 2).
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import obtener_config
from app.routers import analisis, carga, resultados


def crear_app() -> FastAPI:
    config = obtener_config()

    app = FastAPI(
        title="API Cubicación de planos eléctricos",
        description="FISO · LAB5 · Implementación parcial",
        version="0.1.0",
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
