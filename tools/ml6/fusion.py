"""Perfiles experimentales en píxeles del raster de entrada."""
from p3_detector_ml.geometry import iou, GLOBAL_IOU
from tools.ml6.inference import CATEGORIES, GEOMETRIES, Geometry, proposals, select, model_for

BASE_CUTS = (.60,.50,.35)
OPTIMIZED = {
    "contexto-A": ("segmento_512", (0.45, 0.6, 0.6)),
    "contexto-B": ("segmento_512", (0.3, 0.6, 0.6)),
}
GEOM = "segmento_768"
MIXED = ("especialistas","complemento")

# El selector de geometría controla la primera pasada para luminarias.
# Los demás segmentos quedan fijos para aislar el efecto de cada especialista.
ROUTES = {
    "especialistas-I": (("contexto-A", None), ("last", GEOM), ("combinado", "original")),
    "especialistas-LI": (("combinado-multi", None), ("last", GEOM), ("combinado", "original")),
    "combinado-768": (("combinado-multi", None), ("combinado", GEOM), ("combinado", "original")),
    "combinado-clase": (("combinado-multi", None), ("combinado", "original"),
                        ("combinado", "original")),
}


def alternatives(cuts):
    """Aislar el cambio de interruptores, luego el de luces y el coste de una red."""
    lights, sockets, _ = (OPTIMIZED["contexto-A"][1][0], *BASE_CUTS[1:])
    return {
        "especialistas-I": ("especialistas-I", "segmento_512", (lights, sockets, cuts[2])),
        "especialistas-LI": ("especialistas-LI", "segmento_512", (cuts[0], sockets, cuts[2])),
        "por-clase-768": ("combinado-768", "segmento_512", (cuts[0], sockets, cuts[2])),
        "por-clase": ("combinado-clase", "segmento_512", cuts),
    }


def collect(path, profile, geom, models):
    if profile in ROUTES:
        routed, seen = [], {}
        seconds = 0.
        for category, (source, fixed) in zip(CATEGORIES, ROUTES[profile]):
            key = (source, fixed or geom)
            if key not in seen:
                seen[key], elapsed = collect(path, *key, models)
                seconds += elapsed
            routed.extend(b for b in seen[key] if b["type"] == category)
        return routed, seconds
    if profile == "combinado-multi":
        primary, t1 = collect(path, "combinado", geom, models)
        # El segundo segmento comprime los símbolos grandes al 50 % para YOLO.
        secondary, t2 = proposals(models["combinado"], path, Geometry(tile=1280))
        return primary + secondary, t1 + t2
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
