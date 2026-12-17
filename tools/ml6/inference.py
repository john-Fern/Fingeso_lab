"""Inferencia experimental en CPU. No modifica la instancia que usa la aplicación."""
from dataclasses import dataclass
from time import perf_counter

from PIL import Image

from p3_detector_ml.detector import (CATEGORIES, DEFAULT_WEIGHTS, EXPECTED_SHA256,
                                    _create_model, read_image)
from p3_detector_ml.geometry import Tile, suppress_global
from tools.ml6.evaluate import ROOT, verify

FOLDER = ROOT / ".runtime/inferencia"
WEIGHTS = ROOT / ".runtime/ml6/candidato/weights"
MODELS = {
    "publicado": (DEFAULT_WEIGHTS, EXPECTED_SHA256),
    "last": (WEIGHTS/"last.pt", "bc09ad0f924ca3793fdee55f261634001d75dbabc4f4e02bb08b64e5d834c6f8"),
    "best": (WEIGHTS/"best.pt", "bd018744c6bf381b6e1e4380ab925aba6ae9721ecae92a5dedd00ed2a7f9247b"),
}
CONTEXT_WEIGHTS = {
    "contexto-B": (ROOT/".runtime/contexto/B/weights/best.pt",
                   "ab7c6fff52dacbb834442613c3a813f4ddd4e71258fb7a6900e5c9ebbc5d4b2a"),
    "contexto-A": (ROOT/".runtime/contexto/A/weights/best.pt",
                   "e5cd3dfe0fe55302384f94a5fa73b0c037443f92c9ce75d10a95419111e9b341"),
}
COMBINED_DIR = ROOT/".runtime/fusion/combinado/runs/combinado/weights"
COMBINED_WEIGHTS = {
    "combinado": (COMBINED_DIR/"best.pt",
                  "03f749c294605e5a681c66c2ed1e1540a515b600bf7ecef905007938392515b0"),
    "combinado-last": (COMBINED_DIR/"last.pt",
                       "c9e5f56dcced9f6f3e0b424a1c7a669fe71b6997b13a28ed56042e3048acbc3c"),
}
THRESHOLDS = (.25, .30, .35, .40, .45, .50, .60, .70)
DEFAULT = (.35, .35, .25)


@dataclass(frozen=True)
class Geometry:
    scale: float = 1.
    tile: int = 640
    overlap: int = 128

    def __post_init__(self):
        if not (.5 <= self.scale <= 1.5 and 320 <= self.tile <= 1280 and
                0 <= self.overlap <= self.tile//2):
            raise ValueError("Escala o segmentación fuera de rango")


GEOMETRIES = {
    "original": Geometry(), "escala_067": Geometry(2/3), "escala_125": Geometry(1.25),
    "segmento_512": Geometry(tile=512), "segmento_768": Geometry(tile=768),
    "solape_0": Geometry(overlap=0), "solape_256": Geometry(overlap=256),
}
MODES = ("ambas", "solo_nms", "solo_region", "ninguna")


def model_for(name):
    path, digest = (MODELS | CONTEXT_WEIGHTS | COMBINED_WEIGHTS)[name]
    verify(path, digest)
    return _create_model(path)


def _axis(length, size, overlap):
    end = max(0, length-size)
    points = sorted(set(range(0, end+1, size-overlap)) | {end})
    for i, x in enumerate(points):
        left = (points[i-1]+size+x)/2 if i else 0
        right = (x+size+points[i+1])/2 if i+1 < len(points) else length
        yield x, left, right


def segments(width, height, g):
    for y, top, bottom in _axis(height, g.tile, g.overlap):
        for x, left, right in _axis(width, g.tile, g.overlap):
            yield Tile(x, y, (left, top, right, bottom))


def _boxes(model, image, geometry, sx, sy):
    width, height = image.size
    side = geometry.tile
    for tile in segments(width, height, geometry):
        crop = image.crop((tile.x, tile.y, tile.x+side, tile.y+side))
        boxes = model.predict(crop, imgsz=640, conf=.01, iou=.45, max_det=300,
                              device="cpu", verbose=False, save=False)[0].boxes
        for coords, conf, k in zip(boxes.xyxy.tolist(), boxes.conf.tolist(), boxes.cls.tolist()):
            if conf < min(THRESHOLDS):
                continue
            l, t, r, b = coords
            l, r = l+tile.x, r+tile.x
            t, b = t+tile.y, b+tile.y
            x, y = (l+r)/2, (t+b)/2
            if not (0 <= x < width and 0 <= y < height and r > l and b > t):
                continue
            l, t = max(l, 0.)/sx, max(t, 0.)/sy
            r, b = min(r, width)/sx, min(b, height)/sy
            yield dict(type=CATEGORIES[int(k)], x=(l+r)/2, y=(t+b)/2,
                       confidence=conf, bbox=[l,t,r,b], owned=tile.owns(x,y))


def proposals(model, path, geometry):
    """Carga y procesa una vez. Las cajas vuelven al raster original antes del filtrado."""
    start = perf_counter()
    with read_image(path) as image:
        w, h = image.size
        nw, nh = max(1, round(w*geometry.scale)), max(1, round(h*geometry.scale))
        if nw*nh > 40_000_000:
            raise ValueError("Reduzca la escala de entrada")
        if image.size != (nw, nh):
            image = image.resize((nw, nh), Image.Resampling.LANCZOS)
        boxes = list(_boxes(model, image, geometry, nw/w, nh/h))
    return boxes, perf_counter()-start


def select(boxes, thresholds=DEFAULT, mode="ambas"):
    if mode not in MODES or len(thresholds) != 3 or not all(.25 <= t <= 1 for t in thresholds):
        raise ValueError("Filtros inválidos")
    cut = dict(zip(CATEGORIES, thresholds))
    exclusive = mode in ("ambas", "solo_region")
    passed = [p for p in boxes if (not exclusive or p["owned"]) and p["confidence"] >= cut[p["type"]]]
    return suppress_global(passed) if mode in ("ambas", "solo_nms") else passed
