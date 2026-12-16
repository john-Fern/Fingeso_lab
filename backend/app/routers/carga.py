"""Funcionalidad Cargar (Persona 1). POST /api/projects: P1-04.

LAB4: ApiRest → ServicioPlanos. RF-01 a RF-03.
La API solo recibe la petición, delega la validación en ServicioPlanos y el registro
en el repositorio, y traduce los errores a códigos HTTP.
"""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, Response, UploadFile

from app.config import Config, obtener_config
from app.dependencies import RepositorioPlanos, obtener_repositorio, obtener_servicio_planos
from app.services.servicio_planos import ArchivoDemasiadoGrande, ErrorPlano, ServicioPlanos

router = APIRouter(prefix="/api/projects", tags=["carga"])


@router.post("", status_code=201)
async def crear_proyecto(
    name: str = Form(""),
    file: UploadFile = File(...),
    config: Config = Depends(obtener_config),
    servicio: ServicioPlanos = Depends(obtener_servicio_planos),
    repositorio: RepositorioPlanos = Depends(obtener_repositorio),
) -> dict:
    nombre = name.strip()
    if not nombre:
        raise HTTPException(422, "Ingresa un nombre para el proyecto.")

    max_bytes = config.max_upload_bytes
    # Se leen como máximo L + 1 bytes: basta para saber si el archivo supera el límite
    # sin cargar en memoria un archivo arbitrariamente grande.
    datos = await file.read(max_bytes + 1)

    try:
        plano = servicio.recibir_plano(file.filename or "", datos, max_bytes)
    except ArchivoDemasiadoGrande as error:
        raise HTTPException(413, error.mensaje) from error
    except ErrorPlano as error:
        raise HTTPException(422, error.mensaje) from error

    try:
        project_id = repositorio.crear_plano(
            nombre=nombre,
            archivo_original=plano.nombre_original,
            ruta_temporal=str(plano.ruta_temporal),
        )
    except Exception:
        # Si no se pudo registrar, no se deja la copia temporal huérfana.
        servicio.eliminar_temporal(plano.ruta_temporal)
        raise

    return {"project_id": project_id, "status": "uploaded"}


@router.get("/{project_id}/image", responses={200: {"content": {"image/png": {}, "image/jpeg": {}}}},
            response_class=Response)
def obtener_imagen(
    project_id: int = Path(gt=0, le=2_147_483_647),
    servicio: ServicioPlanos = Depends(obtener_servicio_planos),
    repositorio: RepositorioPlanos = Depends(obtener_repositorio),
) -> Response:
    """Vista previa por ID. No altera la copia ni devuelve su ubicación."""
    proyecto = repositorio.buscar_cubicacion(project_id)
    if proyecto is None:
        raise HTTPException(404, "El proyecto no existe.")
    imagen = servicio.leer_imagen(proyecto["ruta_temporal"])
    if imagen is None:
        raise HTTPException(404, "La imagen del plano no está disponible.")
    datos, tipo = imagen
    return Response(datos, media_type=tipo, headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })
