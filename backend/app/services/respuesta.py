"""armar_respuesta: JSON del contrato de resultados (P2-03).

Lo usan POST /api/projects/{id}/analyze y GET /api/projects/{id}/results. Siempre se arma
desde las detecciones guardadas en la base, no desde la salida directa del detector:
así lo que se muestra, lo que se guarda y lo que después se exporte no difieren (RNF-04).
"""

from collections.abc import Sequence

from app.detection.counter import count_components
from app.models import ESTADO_API, EstadoCubicacion


def armar_respuesta(cubicacion: dict, detecciones: Sequence[dict]) -> dict:
    """Arma la respuesta de una cubicación.

    `cubicacion` es lo que entrega RepositorioCubicaciones.buscar_cubicacion y
    `detecciones` lo que entrega listar_detecciones (símbolos guardados, con su ID).

    Respuesta: {project_id, status, symbols: [{id, type, x, y}], counts, total}.
    """
    counts = count_components(detecciones)
    return {
        "project_id": cubicacion["project_id"],
        "status": ESTADO_API[EstadoCubicacion(cubicacion["estado"])],
        "symbols": [
            {"id": d["id"], "type": d["type"], "x": d["x"], "y": d["y"]} for d in detecciones
        ],
        "counts": counts,
        "total": sum(counts.values()),
    }
