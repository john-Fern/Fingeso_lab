"""T18. Geometría y contraste de train y desarrollo, sin usar predicciones."""
from collections import defaultdict
import json

import cv2
import numpy as np

from tools.ml6.fusion_eval import cases
from tools.ml6.inference import CATEGORIES, ROOT
from tools.ml6.evaluate import write_csv

DATA = ROOT/".runtime/fusion/combinado"


def measure(crop):
    """Contraste y grosor aparente por carreras de tinta en dos direcciones."""
    dark, light = np.percentile(crop, (5, 95))
    ink = crop < (light+dark)/2
    runs = []
    for rows in (ink, ink.T):
        edges = np.diff(np.pad(rows.astype(np.int8), ((0, 0), (1, 1))), axis=1)
        runs.extend(np.where(edges == -1)[1] - np.where(edges == 1)[1])
    return float(light-dark), float(np.median(runs)) if runs else 0.


def estimate(name, index, category):
    # Envolventes típicas a mano sobre la cuadrícula de recortes, sin texto
    # ni cableado. Sirven solo para estadística descriptiva, nunca para inferencia.
    if name == "sector":
        if category == "interruptor":
            return "muro", 40, 54
        return ("fluorescente", 25, 135) if index < 20 else ("fluorescente", 138, 28)
    if name == "bodega":
        return "led", 25, 25
    if name == "sede":
        return "panel", 10, 53
    if name == "tomas":
        return "muro", 16, 16
    if category == "luminaria":
        return "cruz", 36, 36
    if category == "interruptor":
        return "muro", 25, 36
    return ("muro", 29, 38) if index in (0, 5, 6, 8) else ("muro", 38, 29)


def distributions():
    groups = defaultdict(list)

    def add(key, im, x, y, w, h):
        crop = im[max(0, round(y-h/2)):round(y+h/2), max(0, round(x-w/2)):round(x+w/2)]
        groups[key].append((*sorted((w, h)), *measure(crop)))

    meta = json.loads((ROOT/".runtime/contexto/data/records.json").read_bytes())
    variants = {"contexto-"+r["key"]: r["objects"] for r in meta if r["split"] == "train"}
    for path in sorted((DATA/"labels/train").glob("*.txt")):
        im = cv2.imread(str(DATA/"images/train"/(path.stem+".png")), cv2.IMREAD_GRAYSCALE)
        height, width = im.shape
        for i, row in enumerate(path.read_text().splitlines()):
            k, x, y, w, h = map(float, row.split())
            category = CATEGORIES[int(k)]
            variant = "legado"
            if path.stem in variants:
                obj = variants[path.stem][i]
                if category != obj["type"]:
                    raise ValueError(path.name)
                variant = obj["variant"]
            add(("train", category, variant), im, x*width, y*height, w*width, h*height)
    for _, name, path, gt in cases():
        im = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        for i, obj in enumerate(gt):
            variant, w, h = estimate(name, i, obj["type"])
            add((name, obj["type"], variant), im, obj["x"], obj["y"], w, h)
    for category in CATEGORIES:
        groups["train", category, "total"] = [
            row for (source, kind, _), rows in groups.items()
            if source == "train" and kind == category for row in rows]
    for (source, category, variant), rows in sorted(groups.items()):
        record = dict(source=source, category=category, variant=variant, n=len(rows))
        for column, values in zip(("short", "long", "contrast", "stroke"), zip(*rows)):
            for q in (10, 50, 90):
                record[f"{column}_p{q}"] = round(float(np.percentile(values, q)), 2)
        yield record


if __name__ == "__main__":
    write_csv(DATA/"escalas.csv", list(distributions()))
