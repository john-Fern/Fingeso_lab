"""Funcionalidad Catálogo (Boris, LAB6 · T15). RF-13 «Configurar tipos de componentes».

LAB4: ApiRest → ServicioCatalogo → acceso al catálogo (PostgreSQL).

- GET /api/catalog → {"categories": [{key, name, enabled}], "enabled": [...]}
- PUT /api/catalog {"enabled": ["luminaria", "enchufe"]} → la misma forma, ya guardada.
  422 si la lista está vacía o trae una categoría desconocida.

El cambio vale para los análisis siguientes. Las cubicaciones confirmadas no cambian.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, StrictStr

from app.dependencies import obtener_servicio_catalogo
from app.services.servicio_catalogo import CatalogoInvalido, ServicioCatalogo

router = APIRouter(prefix="/api/catalog", tags=["catalogo"])


class SeleccionCatalogo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: list[StrictStr]


@router.get("")
def consultar_catalogo(servicio: ServicioCatalogo = Depends(obtener_servicio_catalogo)) -> dict:
    return servicio.consultar()


@router.put("")
def actualizar_catalogo(
    seleccion: SeleccionCatalogo,
    servicio: ServicioCatalogo = Depends(obtener_servicio_catalogo),
) -> dict:
    try:
        return servicio.actualizar(seleccion.enabled)
    except CatalogoInvalido as error:
        raise HTTPException(422, str(error)) from error
