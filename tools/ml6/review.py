"""Comprobación directa de los finalistas y minería de recortes para revisión humana."""
from collections import Counter
import csv
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from PIL import Image
from p3_detector_ml import detect, as_contract
from tools.ml6.evaluate import match, score, write_csv
from tools.ml6.inference import (CATEGORIES, FOLDER, GEOMETRIES, MODELS, ROOT, model_for,
                                 proposals, select)
from tools.ml6.sweep import validation


def review(poc, dest):
    dest.mkdir(parents=True, exist_ok=False)
    with (FOLDER/"results/winners.csv").open() as f:
        winners = list(csv.DictReader(f))
    validation_cases = list(validation(poc))
    controls = sorted((ROOT/"tests/fixtures/ml").glob("0[1-5]_*.png"))
    timings, cases, tests, negatives = [], [], [], []
    for name in MODELS:
        net = model_for(name)
        proposals(net, controls[0], GEOMETRIES["original"])
        for row in (r for r in winners if r["model"] == name):
            scenario = row["scenario"]
            geom = GEOMETRIES[row["geometry"]]
            thresholds = tuple(float(row[k]) for k in "LEI")

            def run(path):
                boxes, _ = proposals(net, path, geom)
                return select(boxes, thresholds, row["mode"])

            for file in controls:
                result = Counter(p["type"] for p in run(file))
                tests.append(dict(model=name, scenario=scenario, image=file.stem,
                                  **{k:result[k] for k in CATEGORIES}))
            times = []
            for iteration in range(3):
                start = perf_counter()
                results = [run(file) for _,file,_ in validation_cases]
                times.append(perf_counter()-start)
                if iteration and previous != results:
                    raise ValueError("Resultados inestables")
                previous = results
            timings.append(dict(model=name, scenario=scenario, median_s=median(times),
                                runs_s=times))
            sums = Counter()
            for (key, path, truth), pred in zip(validation_cases, results):
                if name == "publicado" and scenario == "produccion":
                    if as_contract(pred) != detect(path):
                        raise ValueError("Diferencia respecto del detector publicado")
                pairs = match(truth, pred)
                sums.update(tp=len(pairs), fp=len(pred)-len(pairs), fn=len(truth)-len(pairs))
                for category in CATEGORIES:
                    cases.append(dict(model=name, scenario=scenario, case=key, category=category,
                                      **score(truth, pred, pairs, category)))
                if name == "last" and scenario != "uniforme":
                    mine(path, key, scenario, pred, truth, pairs, dest, negatives)
            if any(sums[k] != int(row[k]) for k in ("tp","fp","fn")):
                raise ValueError("Diferencia respecto de la caché")
    for filename, rows in [("timings",timings), ("validation",cases), ("controls",tests),
                           ("negatives",negatives)]:
        write_csv(dest/(filename+".csv"), rows)


def mine(path, key, scenario, predictions, truth, pairs, dest, rows):
    """Nunca crear etiquetas vacías automáticamente. Puede haber positivos próximos."""
    with Image.open(path) as source:
        image = source.convert("RGB")
    for i, p in enumerate(predictions):
        if i in pairs.values():
            continue
        x, y = round(p["x"]), round(p["y"])
        region = (max(0,x-80), max(0,y-80), min(image.width,x+80), min(image.height,y+80))
        close = [o for o in truth if region[0]-o["radius"] <= o["x"] <= region[2]+o["radius"]
                 and region[1]-o["radius"] <= o["y"] <= region[3]+o["radius"]]
        filename = f"fp-{len(rows):03d}.png"
        image.crop(region).save(dest/filename)
        rows.append(dict(file=filename, case=key, scenario=scenario, category=p["type"],
                         confidence=p["confidence"], x=x, y=y, region=region,
                         references_nearby=len(close), status="pendiente_revision"))


if __name__ == "__main__":
    review(Path(sys.argv[1]), FOLDER/"review")
