"""armar_respuesta: JSON del contrato de resultados (P2-03, ampliado en LAB6 · T05).

Lo usan POST /analyze, GET /results y las rutas de revisión. Siempre se arma desde las
detecciones guardadas en la base, no desde la salida directa del detector: así lo que se
muestra, lo que se guarda y lo que después se exporte no difieren (RNF-04).

LAB6 agrega al contrato, sin quitar nada de lo anterior:
- en cada símbolo: origin (auto/manual), excluded y original_type;
- arriba: version, reviewed_at y corrections (cuántas detecciones cambió el proyectista).

Las cantidades cuentan solo las detecciones vigentes (no excluidas). Si la cubicación ya
está REVISADA, las cantidades son los ítems confirmados y no se recalculan.
"""

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone

from app.detection.counter import count_components
from app.models import CATEGORIAS, ESTADO_API, EstadoCubicacion


def _simbolo(d: Mapping) -> dict:
    return {
        "id": d["id"], "type": d["type"], "x": d["x"], "y": d["y"],
        "origin": d.get("origin", "auto"),
        "excluded": bool(d.get("excluded", False)),
        "original_type": d.get("original_type", d["type"] if d.get("origin", "auto") == "auto" else None),
    }


def es_correccion(simbolo: Mapping) -> bool:
    """Una detección cuenta como corrección si se agregó a mano, se excluyó o se reclasificó."""
    s = _simbolo(simbolo)
    return s["origin"] == "manual" or s["excluded"] or s["type"] != s["original_type"]


def contar_correcciones(detecciones: Sequence[Mapping]) -> int:
    return sum(1 for d in detecciones if es_correccion(d))


def vigentes(detecciones: Sequence[Mapping]) -> list[Mapping]:
    """RF-06: las excluidas siguen guardadas y visibles, pero no se cuentan."""
    return [d for d in detecciones if not d.get("excluded", False)]


def fecha_iso(fecha: datetime | None) -> str | None:
    """Fecha de revisión siempre en UTC (D09).

    SQLite devuelve la fecha sin zona horaria y PostgreSQL la devuelve en la zona del servidor.
    Sin normalizar, POST /confirm y GET /results mostraban la misma fecha con textos distintos.
    """
    if fecha is None:
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc).isoformat()


def armar_respuesta(cubicacion: Mapping, detecciones: Sequence[Mapping],
                    items: Mapping[str, int] | None = None) -> dict:
    """Arma la respuesta de una cubicación.

    `cubicacion` es lo que entrega RepositorioCubicaciones.buscar_cubicacion, `detecciones`
    lo que entrega listar_detecciones e `items` los totales confirmados (solo si está REVISADA).

    Respuesta: {project_id, status, symbols, counts, total, version, reviewed_at, corrections}.
    """
    if items:
        counts = {categoria: int(items.get(categoria, 0)) for categoria in CATEGORIAS}
    else:
        counts = count_components(vigentes(detecciones))
    return {
        "project_id": cubicacion["project_id"],
        "status": ESTADO_API[EstadoCubicacion(cubicacion["estado"])],
        "symbols": [_simbolo(d) for d in detecciones],
        "counts": counts,
        "total": sum(counts.values()),
        "version": cubicacion.get("version", 1),
        "reviewed_at": fecha_iso(cubicacion.get("fecha_revision")),
        "corrections": contar_correcciones(detecciones),
    }


def armar_resumen_historial(registro: Mapping) -> dict:
    """LAB6 · T14 (Boris). Una fila de GET /api/history a partir de RepositorioCubicaciones.listar_revisadas.

    Las cantidades son los ítems confirmados, igual que en /results de una revisada y en la planilla.
    """
    counts = {categoria: int(registro["items"].get(categoria, 0)) for categoria in CATEGORIAS}
    return {
        "project_id": registro["project_id"],
        "name": registro["nombre"],
        "file_name": registro["archivo_original"],
        "reviewed_at": fecha_iso(registro.get("fecha_revision")),
        "counts": counts,
        "total": sum(counts.values()),
        "corrections": int(registro.get("correcciones", 0)),
    }
