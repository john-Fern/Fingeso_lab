"""Segmentación y NMS del prototipo, en píxeles de la imagen de entrada."""
from dataclasses import dataclass
from typing import Iterator

TILE_SIZE = 640
OVERLAP = 128
GLOBAL_IOU = 0.45

def starts(length: int) -> list[int]:
    if length <= TILE_SIZE:
        return [0]
    return sorted(set(range(0, length - TILE_SIZE + 1, TILE_SIZE - OVERLAP)) | {length - TILE_SIZE})

@dataclass(frozen=True)
class Tile:
    x: int
    y: int
    owner: tuple[float, float, float, float]

    def owns(self, x: float, y: float) -> bool:
        left, top, right, bottom = self.owner
        return left <= x < right and top <= y < bottom

def tiles(width: int, height: int) -> Iterator[Tile]:
    xs, ys = starts(width), starts(height)
    for yi, y in enumerate(ys):
        for xi, x in enumerate(xs):
            yield Tile(x, y, (
                0 if xi == 0 else (xs[xi-1] + TILE_SIZE + x) / 2,
                0 if yi == 0 else (ys[yi-1] + TILE_SIZE + y) / 2,
                width if xi == len(xs)-1 else (x + TILE_SIZE + xs[xi+1]) / 2,
                height if yi == len(ys)-1 else (y + TILE_SIZE + ys[yi+1]) / 2,
            ))

def iou(a: list[float], b: list[float]) -> float:
    intersection = max(0., min(a[2], b[2])-max(a[0], b[0])) * max(0., min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0.

def suppress_global(detections: list[dict]) -> list[dict]:
    """NMS entre categorías, después de filtrar por confianza y región propia."""
    kept = []
    for item in sorted(detections, key=lambda d: -d['confidence']):
        if not any(iou(item['bbox'], other['bbox']) > GLOBAL_IOU for other in kept):
            kept.append(item)
    return kept
