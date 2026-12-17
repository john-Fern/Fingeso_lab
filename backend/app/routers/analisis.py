"""P3-04: análisis CPU real; contrato REST acordado, sin simulaciones."""
from contextlib import AbstractContextManager
from typing import Protocol

from fastapi import APIRouter, Depends, HTTPException, Query
from app.dependencies import obtener_repositorio, obtener_servicio_catalogo
from app.services.servicio_catalogo import ServicioCatalogo, filtrar_habilitadas
from p3_detector_ml import (
    detect, PlanoIlegibleError, ModeloNoDisponibleError,
    DependenciaNoDisponibleError, InferenciaError,
)

router = APIRouter(prefix="/api/projects", tags=["analisis"])


class RepositorioAnalisis(Protocol):
    """Puerto provisional; acordar su adaptación al repositorio real de Boris."""
    def transaccion(self) -> AbstractContextManager: ...
    def buscar_cubicacion(self, project_id: int) -> dict | None: ...
    def reemplazar_detecciones(self, project_id: int, detecciones: list[dict]) -> None: ...
    def marcar_fallida(self, project_id: int, motivo: str) -> None: ...
    def armar_respuesta(self, project_id: int) -> dict: ...


# LAB6 · T06 (Jon): un reanálisis no puede pisar una revisión en silencio.
FINALES = {"REVISADA": "ya fue confirmada", "CANCELADA": "fue cancelada"}


@router.post("/{project_id}/analyze")
def analizar_proyecto(
    project_id: int,
    discard_changes: bool = Query(False, description="Confirma que se descartan las correcciones manuales."),
    repositorio: RepositorioAnalisis = Depends(obtener_repositorio),
    catalogo: ServicioCatalogo = Depends(obtener_servicio_catalogo),
) -> dict:
    # Ruta síncrona: FastAPI la ejecuta en su pool; no bloquea el bucle async.
    failure = None
    with repositorio.transaccion():
        proyecto = repositorio.buscar_cubicacion(project_id)
        if proyecto is None:
            raise HTTPException(404, "El proyecto no existe.")
        if proyecto["estado"] in FINALES:
            raise HTTPException(409, f"La cubicación {FINALES[proyecto['estado']]} y no se puede volver a analizar.")
        correcciones = proyecto.get("correcciones", 0)
        if correcciones and not discard_changes:
            raise HTTPException(
                409, f"La cubicación tiene {correcciones} correcciones manuales. "
                "Volver a analizar las descarta; confírmalo para continuar.")
        try:
            detecciones = detect(proyecto["ruta_temporal"])
        except PlanoIlegibleError as error:
            repositorio.marcar_fallida(project_id, str(error))
            failure = HTTPException(422, str(error))
        except (ModeloNoDisponibleError, DependenciaNoDisponibleError) as error:
            repositorio.marcar_fallida(project_id, str(error))
            failure = HTTPException(503, "El modelo de análisis no está disponible.")
        except InferenciaError as error:
            repositorio.marcar_fallida(project_id, str(error))
            failure = HTTPException(500, "No se pudo completar el análisis.")
        else:
            # LAB6 · T15 (Boris): solo se registran las categorías habilitadas en el catálogo (RF-13).
            detecciones = filtrar_habilitadas(detecciones, catalogo.habilitadas())
            repositorio.reemplazar_detecciones(project_id, detecciones)
            resultado = repositorio.armar_respuesta(project_id)
    # El estado FALLIDA debe persistir antes de propagar el error HTTP.
    if failure is not None:
        raise failure
    return resultado
