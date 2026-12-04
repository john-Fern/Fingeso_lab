"""Funcionalidad Resultados (Persona 2). GET /api/projects/{id}/results: P2-04.

LAB4: ApiRest → RepositorioCubicaciones. RF-04 a RF-07 y RNF-04.
Responde con la misma armar_respuesta() que el análisis, así lo que se muestra al
consultar y lo que quedó guardado no difieren.
"""

from typing import Protocol

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import obtener_repositorio

router = APIRouter(prefix="/api/projects", tags=["resultados"])


class RepositorioResultados(Protocol):
    """Lo que esta funcionalidad necesita de RepositorioCubicaciones (P2-01, P2-03)."""

    def buscar_cubicacion(self, project_id: int) -> dict | None: ...
    def armar_respuesta(self, project_id: int) -> dict: ...


@router.get("/{project_id}/results")
def consultar_resultados(
    project_id: int,
    repositorio: RepositorioResultados = Depends(obtener_repositorio),
) -> dict:
    cubicacion = repositorio.buscar_cubicacion(project_id)
    if cubicacion is None:
        raise HTTPException(404, "El proyecto no existe.")
    if cubicacion["estado"] == "PENDIENTE_ANALISIS":
        raise HTTPException(409, "El plano aún no se ha analizado. Presiona Analizar para obtener resultados.")
    if cubicacion["estado"] == "FALLIDA":
        motivo = cubicacion.get("motivo") or "motivo no informado"
        raise HTTPException(409, f"El último análisis falló: {motivo}")
    # Un plano válido sin coincidencias responde 200 con symbols vacío y cantidades en 0.
    return repositorio.armar_respuesta(project_id)
