"""Barrido T18 sobre el conjunto de desarrollo. No lee los PNG de la reserva."""
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

from tools.ml6.evaluate import (REFERENCE, ROOT, locate, verify, match, metrics, score, write_csv)
from tools.ml6.inference import (CATEGORIES, DEFAULT, FOLDER, GEOMETRIES, MODELS, MODES,
                                 THRESHOLDS, model_for, proposals, select)

VALIDATION = ("iluminacion-p1", "enchufes-p1", "sector")


def validation(poc):
    folder = ROOT / ".runtime/ml6"
    verify(folder/"cases.json", REFERENCE)
    cases = json.loads((folder/"cases.json").read_text(encoding="utf8"))
    by_name = {case["name"]:case for case in cases}
    for name in VALIDATION:
        case = by_name[name]
        if case["split"] == "externo" or case["project"] not in {"Casa C", "Escuela"}:
            raise ValueError("Caso fuera de validación")
        path = locate(folder, poc, case)
        verify(path, case["sha256"])
        yield name, path, case["objects"]


def collect(poc, folder):
    folder.mkdir(parents=True, exist_ok=False)
    cases = list(validation(poc))
    warm = ROOT / "tests/fixtures/ml/01_sencillo.png"
    for model in MODELS:
        net = model_for(model)
        proposals(net, warm, GEOMETRIES["original"])
        for key, g in GEOMETRIES.items():
            samples = []
            for name, path, gt in cases:
                boxes, elapsed = proposals(net, path, g)
                samples.append(dict(name=name, gt=gt, boxes=boxes, seconds=elapsed))
            with (folder/f"{model}-{key}.json").open("x") as f:
                json.dump(samples, f)
            print(model, key, round(sum(s["seconds"] for s in samples), 3), flush=True)


def total(counters):
    return metrics(*(sum(row[k] for row in counters) for k in ("tp", "fp", "fn")))


def measure(samples, thresholds, mode):
    per_class = {c:[] for c in CATEGORIES}
    elapsed = 0.
    for sample in samples:
        start = perf_counter()
        pred = select(sample["boxes"], thresholds, mode)
        elapsed += sample["seconds"] + perf_counter()-start
        truth = sample["gt"]
        pairs = match(truth, pred)
        for c in CATEGORIES:
            per_class[c].append(score(truth, pred, pairs, c))
    counts = {c:total(v) for c,v in per_class.items()}
    macro = sum(v["f1"] for v in counts.values())/len(CATEGORIES)
    return dict(macro=macro, seconds=elapsed, **total(counts.values()),
                **{c+"_"+k:v for c,row in counts.items() for k,v in row.items()})


def rank(row):
    original = int(row["geometry"]=="original") + int(row["mode"]=="ambas")
    return (row["macro"], row["f1"], -row["fp"], original, -sum(row[k] for k in "LEI"))


def sweep(cache, dest):
    dest.mkdir(parents=True, exist_ok=False)
    rows = []
    for model in MODELS:
        for key, g in GEOMETRIES.items():
            samples = json.loads((cache/f"{model}-{key}.json").read_text())
            if [s["name"] for s in samples] != list(VALIDATION):
                raise ValueError("Partición incorrecta")
            for mode in MODES if key == "original" else ("ambas",):
                for cuts in product(THRESHOLDS, repeat=3):
                    rows.append(dict(model=model, geometry=key, scale=g.scale, tile=g.tile,
                                     overlap=g.overlap, mode=mode, **dict(zip("LEI", cuts)),
                                     **measure(samples,cuts,mode)))
    write_csv(dest/"grid.csv",rows)
    winners = []
    for model in MODELS:
        group = [r for r in rows if r["model"] == model]
        for label, subset in [
            ("produccion", [r for r in group if r["mode"]=="ambas" and r["geometry"]=="original"
                              and tuple(r[k] for k in "LEI")==DEFAULT]),
            ("uniforme", [r for r in group if r["L"]==r["E"]==r["I"]]),
            ("por_clase",group),
        ]:
            winners.append(dict(scenario=label, **max(subset, key=rank)))
    write_csv(dest/"winners.csv", winners)
    print(len(rows), "configuraciones")


if __name__ == "__main__":
    if sys.argv[1] == "collect":
        collect(Path(sys.argv[2]), FOLDER/"raw")
    elif sys.argv[1] == "sweep":
        sweep(FOLDER/"raw", FOLDER/"results")
    else:
        raise SystemExit("collect RUTA_POC o sweep")
