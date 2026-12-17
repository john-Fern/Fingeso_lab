"""T18. Evaluación por centro y clase, fuera de la aplicación."""
from collections import Counter
import csv
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from PIL import Image, ImageDraw
from p3_detector_ml.detector import (CATEGORIES, DEFAULT_WEIGHTS, EXPECTED_SHA256,
                                    DetectorML, _create_model, as_contract)

REFERENCE = "4b5c7b4f3966408c3b8e616fe7697ee641f52f12035dd76175be40fb34109286"
ROOT = Path(__file__).resolve().parents[2]


def verify(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Huella incorrecta en {path.name}")


def match(gt, predictions):
    """Camino aumentante. Permite reasignar una detección si dos centros compiten."""
    edges = []
    for pred in predictions:
        choices = []
        for i, obj in enumerate(gt):
            distance = hypot(pred["x"]-obj["x"], pred["y"]-obj["y"])
            if pred["type"] == obj["type"] and distance <= obj["radius"]:
                choices.append((distance, i))
        edges.append(sorted(choices))
    assigned = {}

    def assign(j, seen):
        for _, i in edges[j]:
            if i not in seen:
                seen.add(i)
                if i not in assigned or assign(assigned[i], seen):
                    assigned[i] = j
                    return True
        return False

    for j in range(len(predictions)):
        assign(j, set())
    return assigned


def metrics(tp, fp, fn):
    def ratio(a, b):
        return a/b if b else None
    return dict(tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                f1=ratio(2*tp, 2*tp+fp+fn))


def score(gt, predictions, pairs, category):
    tp = sum(gt[i]["type"] == category for i in pairs)
    return metrics(tp, sum(p["type"] == category for p in predictions)-tp,
                   sum(g["type"] == category for g in gt)-tp)


def locate(folder, poc, case):
    if case["split"] == "externo":
        return folder / case["file"]
    sub = "validacion-chile" if case["name"] == "sector" else "validacion-vivienda"
    return poc / sub / case["file"]


def load_cases(folder, poc):
    path = folder / "cases.json"
    verify(path, REFERENCE)
    cases = json.loads(path.read_text(encoding="utf8"))
    for case in cases:
        verify(locate(folder, poc, case), case["sha256"])
    return cases


def annotate(image, truth, predictions, pairs, output):
    with Image.open(image) as src:
        im = src.convert("RGB")
    draw = ImageDraw.Draw(im)
    for i, obj in enumerate(truth):
        x, y = obj["x"], obj["y"]
        color = "#098247" if i in pairs else "#e12836"
        draw.ellipse((x-24,y-24,x+24,y+24), outline=color, width=4)
    for i, obj in enumerate(predictions):
        draw.rectangle(obj["bbox"], outline="#098247" if i in pairs.values() else "#c026d3", width=3)
    im.save(output)


def write_csv(file, rows):
    with file.open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(folder, poc):
    cases = load_cases(folder, poc)
    record = json.loads((folder / "training.json").read_text())
    weights = folder / "candidato/weights/last.pt"
    verify(weights, record["candidate"])
    verify(DEFAULT_WEIGHTS, EXPECTED_SHA256)
    out = folder / "revision"
    out.mkdir(exist_ok=False)
    # El adaptador solo existe aquí. La ruta pública sigue exigiendo el SHA de producción.
    models = {"base": DetectorML(DEFAULT_WEIGHTS), "candidato": DetectorML(weights)}
    models["candidato"]._model = _create_model(weights)
    controls = {}
    for key in ("01_sencillo", "04_sin_componentes"):
        for name, detector in models.items():
            result = as_contract(detector.detectar(ROOT / "tests/fixtures/ml" / (key+".png")))
            counts = Counter(p["type"] for p in result)
            controls[key+"_"+name] = [counts[c] for c in CATEGORIES]
    rows, times, raw = [], [], {}
    for idx, case in enumerate(cases):
        image = locate(folder, poc, case)
        truth = case["objects"]
        repeated = {k: [] for k in models}
        outputs = {}
        for run in range(3):
            for name in list(models)[::1 if (run+idx)%2 == 0 else -1]:
                start = perf_counter()
                found = models[name].detectar(image)
                repeated[name].append(round(perf_counter()-start, 5))
                if name in outputs and found != outputs[name]:
                    raise RuntimeError("Predicción no determinista")
                outputs[name] = found
        for name, predictions in outputs.items():
            key = case["name"]+"_"+name
            pairs = match(truth, predictions)
            raw[key] = dict(predictions=predictions, pairs=pairs)
            annotate(image, truth, predictions, pairs, out/(key+".png"))
            times.append(dict(case=case["name"], model=name, median_s=median(repeated[name]),
                              runs=repeated[name]))
            for category in CATEGORIES:
                rows.append(dict(split=case["split"], case=case["name"], model=name, category=category,
                                 **score(truth, predictions, pairs, category)))
    write_csv(out/"cases.csv", rows)
    write_csv(out/"cpu.csv", times)
    aggregate = []
    for split in ("ajuste", "historico", "externo"):
        for category in CATEGORIES:
            for model in models:
                group = [r for r in rows if (r["split"], r["category"], r["model"]) == (split, category, model)]
                aggregate.append(dict(split=split, category=category, model=model,
                                      **metrics(*(sum(r[k] for r in group) for k in ("tp", "fp", "fn")))))
    write_csv(out/"summary.csv", aggregate)
    cpu = {k: median(t["median_s"] for t in times if t["model"] == k) for k in models}
    (out/"predictions.json").write_text(json.dumps(raw, indent=2))
    (out/"control.json").write_text(json.dumps(dict(controls=controls, cpu=cpu), indent=2))
    print(cpu, controls)


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]), Path(sys.argv[2]))
