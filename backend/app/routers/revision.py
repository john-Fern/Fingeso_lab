"""Funcionalidad Revisar (Jon, LAB6 · T06 a T11). Continúa P1-07 «PATCH de corrección».

LAB4: ApiRest → ServicioCubicacion → RepositorioCubicaciones. RF-08 a RF-11.
La API valida la forma del JSON y delega las reglas en ServicioCubicacion. Todas las rutas
responden la cubicación completa con el mismo armar_respuesta de /results (RNF-04), así la
pantalla nunca recalcula cantidades por su cuenta.

- PATCH  /api/projects/{id}/symbols/{symbol_id}  {type} reclasifica · {excluded} excluye o restaura
- POST   /api/projects/{id}/symbols              {type, x, y} agrega un faltante (201)
- POST   /api/projects/{id}/confirm              confirma la revisión
- POST   /api/projects/{id}/cancel               cancela la cubicación

Todas piden `version`: la que el cliente está viendo (409 si otra petición la cambió).
"""

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr

from app.dependencies import obtener_servicio_cubicacion
from app.services.servicio_cubicacion import ErrorRevision, ServicioCubicacion

router = APIRouter(prefix="/api/projects", tags=["revision"])

ID_PROYECTO = Path(gt=0, le=2_147_483_647)
ID_SIMBOLO = Path(gt=0, le=2_147_483_647)


class ConVersion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: StrictInt = Field(ge=1)


class CambioSimbolo(ConVersion):
    """Exactamente uno de los dos: type (reclasificar) o excluded (excluir/restaurar)."""
    type: StrictStr | None = None
    excluded: StrictBool | None = None


class NuevoSimbolo(ConVersion):
    type: StrictStr
    x: float
    y: float


def _ejecutar(accion):
    try:
        return accion()
    except ErrorRevision as error:
        raise HTTPException(error.status, error.mensaje) from error


@router.patch("/{project_id}/symbols/{symbol_id}")
def corregir_simbolo(
    cambio: CambioSimbolo,
    project_id: int = ID_PROYECTO,
    symbol_id: int = ID_SIMBOLO,
    servicio: ServicioCubicacion = Depends(obtener_servicio_cubicacion),
) -> dict:
    if (cambio.type is None) == (cambio.excluded is None):
        raise HTTPException(422, "Envía type para reclasificar o excluded para excluir/restaurar, no ambos.")
    if cambio.type is not None:
        return _ejecutar(lambda: servicio.reclasificar(project_id, symbol_id, cambio.type, cambio.version))
    return _ejecutar(lambda: servicio.cambiar_exclusion(project_id, symbol_id, cambio.excluded, cambio.version))


@router.post("/{project_id}/symbols", status_code=201)
def agregar_simbolo(
    nuevo: NuevoSimbolo,
    project_id: int = ID_PROYECTO,
    servicio: ServicioCubicacion = Depends(obtener_servicio_cubicacion),
) -> dict:
    return _ejecutar(lambda: servicio.agregar_faltante(project_id, nuevo.type, nuevo.x, nuevo.y, nuevo.version))


@router.post("/{project_id}/confirm")
def confirmar_revision(
    datos: ConVersion,
    project_id: int = ID_PROYECTO,
    servicio: ServicioCubicacion = Depends(obtener_servicio_cubicacion),
) -> dict:
    return _ejecutar(lambda: servicio.confirmar(project_id, datos.version))


@router.post("/{project_id}/cancel")
def cancelar_cubicacion(
    datos: ConVersion,
    project_id: int = ID_PROYECTO,
    servicio: ServicioCubicacion = Depends(obtener_servicio_cubicacion),
) -> dict:
    return _ejecutar(lambda: servicio.cancelar(project_id, datos.version))
