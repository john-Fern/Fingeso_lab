"""Evaluación única del protocolo 6dc323e. No efectúa calibración."""
from collections import defaultdict
import json
from statistics import median
from time import perf_counter

from tools.ml6.evaluate import annotate, match, verify, write_csv
from tools.ml6.fusion import collect, filter_profile
from tools.ml6.fusion_eval import aggregate, counts
from tools.ml6.inference import CATEGORIES, FOLDER, ROOT

PRIVATE = ROOT/".runtime/entrega6"
PROFILES = {
    "publicado": ("publicado", "original", (.35, .35, .25)),
    "tomas-768": ("combinado-768", "segmento_512", (.35, .50, .60)),
    "especialistas-LI": ("especialistas-LI", "segmento_512", (.35, .50, .60)),
}
PROJECTS = {
    "casa-e-alumbrado": "Casa E", "casa-e-enchufes": "Casa E",
    "isabel-alumbrado-norte": "Isabel", "duran-enchufes": "Duran",
}


def references():
    inventory = FOLDER/"fuentes.json"
    truth = PRIVATE/"referencia.json"
    verify(inventory, "57e2d8526fd8add95d53cb167b080ca7b89e49585520f37b9ab7000f46baf02a")
    verify(truth, "984d7d462376bba0dfcfee84dd7d806d58cea4b8db204e0d2636c436d8025b48")
    meta = json.loads(inventory.read_bytes())["reserved"]
    for row in json.loads(truth.read_bytes()):
        name = row["name"]
        path = FOLDER/"reserva"/(name+".png")
        verify(path, meta[path.name]["sha256"])
        yield name, path, row["objects"]


def evaluate(label, data, target):
    model, geometry, thresholds = PROFILES[label]
    models = {}

    def run(path):
        proposals, _ = collect(path, model, geometry, models)
        return filter_profile(proposals, model, thresholds)

    run(ROOT/"tests/fixtures/ml/01_sencillo.png")
    saved, elapsed, groups = {}, defaultdict(list), defaultdict(list)
    for rep in range(3):
        for name, path, gt in data:
            start = perf_counter()
            pred = run(path)
            elapsed[name].append(perf_counter()-start)
            if rep and pred != saved[name]:
                raise RuntimeError("Predicciones no reproducibles")
            saved[name] = pred
    for name, path, gt in data:
        pred = saved[name]
        stem = target/(label+"-"+name)
        stem.with_suffix(".json").write_text(json.dumps(pred))
        annotate(path, gt, pred, match(gt, pred), stem.with_suffix(".png"))
        groups[PROJECTS[name]].append(name)
        if PROJECTS[name] != "Casa E":
            groups["Colegios"].append(name)
    results = []
    by_plan = {n: counts(gt, saved[n]) for n, _, gt in data}
    for group, names in groups.items():
        by_class, overall = aggregate([by_plan[n] for n in names])
        seconds = median(sum(elapsed[n][i] for n in names) for i in range(3))
        for category, values in zip((*CATEGORIES, "global"), (*by_class, overall)):
            results.append(dict(profile=label, project=group, category=category,
                                seconds=round(seconds, 4) if category == "global" else None,
                                **({"macro": None} | values)))
    return results


if __name__ == "__main__":
    records = list(references())
    dest = PRIVATE/"final"
    dest.mkdir(exist_ok=False)
    rows = []
    for profile in PROFILES:
        rows.extend(evaluate(profile, records, dest))
        print(profile, "OK", flush=True)
    write_csv(dest/"resultados.csv", rows)
