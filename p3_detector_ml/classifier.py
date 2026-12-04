"""Mapeo de las clases aprendidas, sin reglas sobre bloques o nombres DXF."""
from types import MappingProxyType

CATEGORIES = ("luminaria", "enchufe", "interruptor")
THRESHOLDS = MappingProxyType({"luminaria": 0.35, "enchufe": 0.35, "interruptor": 0.25})

def clasificar(class_id: int) -> str | None:
    return CATEGORIES[class_id] if 0 <= class_id < len(CATEGORIES) else None
