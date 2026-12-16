"""Perfiles experimentales en píxeles del raster de entrada."""
from p3_detector_ml.geometry import iou, GLOBAL_IOU
from tools.ml6.inference import GEOMETRIES, proposals, select, model_for

BASE_CUTS = (.60,.50,.35)
OPTIMIZED = {
    "contexto-A": ("segmento_512", (0.45, 0.6, 0.6)),
    "contexto-B": ("segmento_512", (0.3, 0.6, 0.6)),
}
GEOM = "segmento_768"
MIXED = ("especialistas","complemento")


def collect(path, profile, geom, models):
    sources = ("last","contexto-A") if profile in MIXED else (profile,)
    boxes = {}
    seconds = 0.
    for name in sources:
        if name not in models:
            models[name] = model_for(name)
        geometry = GEOM if profile in MIXED and name=="last" else geom
        boxes[name], elapsed = proposals(models[name], path, GEOMETRIES[geometry])
        seconds += elapsed
    return boxes if profile in MIXED else boxes[profile], seconds


def filter_profile(boxes, profile, cuts, mode="ambas"):
    if profile not in MIXED:
        return select(boxes,cuts,mode)
    original = boxes["last"]
    lights = [p for p in boxes["contexto-A"] if p["type"]=="luminaria"]
    if profile=="especialistas":
        routed = [p for p in original if p["type"]!="luminaria"] + lights
        return select(routed,cuts,mode)
    # La base completa tiene prioridad ante coincidencias con la segunda red.
    base = select(original,(BASE_CUTS[0],*cuts[1:]),mode)
    extra = select(lights,cuts,mode)
    if mode in ("ambas","solo_nms"):
        extra = [p for p in extra if all(iou(p["bbox"],b["bbox"])<=GLOBAL_IOU for b in base)]
    return base+extra
