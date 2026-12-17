"""Funcionalidad Exportar (Boris, LAB6 · T12 y T13). RF-12, RNF-04 y RNF-06.

LAB4: ApiRest → ServicioCubicacion → ExportadorXLSX, con conector «HTTPS, respuesta binaria».
Caso de uso «Exportar cubicación a planilla» y, desde el historial, «Reexportar cubicación»:
las dos usan esta misma ruta, porque la planilla siempre sale de los ítems confirmados.

- GET /api/projects/{id}/export  → 200 con el XLSX como archivo adjunto.
  404 si el proyecto no existe y 409 si la cubicación no está revisada (con el motivo).

Es un GET: no cambia nada en la base, así que si la descarga falla se puede repetir.
"""

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from app.dependencies import obtener_servicio_cubicacion
from app.services.servicio_cubicacion import ErrorRevision, ServicioCubicacion

router = APIRouter(prefix="/api/projects", tags=["exportacion"])


@router.get(
    "/{project_id}/export",
    response_class=Response,
    responses={200: {"content": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {}},
                     "description": "Planilla XLSX de la cubicación revisada."}},
)
def exportar_planilla(
    project_id: int = Path(gt=0, le=2_147_483_647),
    servicio: ServicioCubicacion = Depends(obtener_servicio_cubicacion),
) -> Response:
    try:
        planilla = servicio.exportar(project_id)
    except ErrorRevision as error:
        raise HTTPException(error.status, error.mensaje) from error
    return Response(planilla.contenido, media_type=planilla.tipo, headers={
        "Content-Disposition": f'attachment; filename="{planilla.nombre_archivo}"',
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    })
