"""Funcionalidad Historial (Boris, LAB6 · T14). Agregada en el informe de cambios del 27-10.

LAB3: ApiRest.listarHistorial() → RepositorioCubicaciones.listar(). Caso de uso «Consultar
historial»: muestra las cubicaciones confirmadas con su nombre, fecha y cantidades guardadas.
Para volver a exportar una, la pantalla usa GET /api/projects/{id}/export.

- GET /api/history?q=texto&limit=100 → {"items": [...]} de la más reciente a la más antigua.

No muestra las pendientes, fallidas ni canceladas: el historial es de cubicaciones terminadas.
"""

from typing import Protocol

from fastapi import APIRouter, Depends, Query

from app.dependencies import obtener_repositorio
from app.services.respuesta import armar_resumen_historial

router = APIRouter(prefix="/api/history", tags=["historial"])


class RepositorioHistorial(Protocol):
    def listar_revisadas(self, filtro: str | None = None, limite: int = 100) -> list[dict]: ...


@router.get("")
def listar_historial(
    q: str = Query("", max_length=100, description="Texto que debe aparecer en el nombre del proyecto."),
    limit: int = Query(100, ge=1, le=500),
    repositorio: RepositorioHistorial = Depends(obtener_repositorio),
) -> dict:
    filtro = q.strip() or None
    return {"items": [armar_resumen_historial(r) for r in repositorio.listar_revisadas(filtro, limit)]}
