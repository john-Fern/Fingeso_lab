"""T18. Comparación secuencial, limitada a los siete PNG de desarrollo."""
from collections import defaultdict
from itertools import product
import json
import subprocess
import sys

from tools.ml6.evaluate import write_csv
from tools.ml6.fusion import BASE_CUTS, GEOM, OPTIMIZED, alternatives, collect, filter_profile
from tools.ml6.fusion_eval import aggregate, cases, counts, measure
from tools.ml6.inference import DEFAULT, ROOT

OUT = ROOT/".runtime/fusion/combinado/runs/evaluacion"
RAW = ("combinado", "original", DEFAULT)
BASELINES = {
    "publicado": ("publicado", "original", DEFAULT),
    "anterior": ("last", GEOM, BASE_CUTS),
    **{key: (key, *value) for key, value in OPTIMIZED.items()},
    "especialistas": ("especialistas", OPTIMIZED["contexto-A"][0],
                      (OPTIMIZED["contexto-A"][1][0], *BASE_CUTS[1:])),
}
CUTS = ((.35, .45, .60), (.35, .50, .60), (.25, .35, .50, .60))


def records():
    data = list(cases())
    sizes = {key: sum(len(gt) for g, _, _, gt in data if key == g)
             for key in ("historico", "adicional")}
    if sizes != {"historico": 49, "adicional": 36} or len(data) != 7:
        raise ValueError("Inventario de desarrollo distinto")
    return data


def calibrate(data):
    models = {}
    cache = [(g, n, gt, collect(path, *RAW[:2], models)[0]) for g, n, path, gt in data]
    scan = []
    for cuts in product(*CUTS):
        groups = defaultdict(list)
        for group, name, gt, boxes in cache:
            pred = filter_profile(boxes, RAW[0], cuts)
            groups[group].append(counts(gt, pred))
            if name == "arquitectura":
                empty = len(pred)
        h, a = (aggregate(groups[k])[1] for k in ("historico", "adicional"))
        _, all85 = aggregate(groups["historico"] + groups["adicional"])
        scan.append(dict(L=cuts[0], E=cuts[1], I=cuts[2], hist_macro=h["macro"],
                         extra_macro=a["macro"], objective=(h["macro"]+a["macro"])/2,
                         empty_fp=empty, hist_tp=h["tp"], **all85))
    write_csv(OUT/"calibracion.csv", scan)
    best = max(scan, key=lambda r: (r["objective"], -r["empty_fp"], r["hist_tp"],
                                    -sum(r[k] for k in "LEI")))
    return tuple(best[k] for k in "LEI")


def benchmark(label, config):
    subprocess.run([sys.executable, "-m", "tools.ml6.combined_eval", "--measure",
                    label, json.dumps(config)], check=True)


def extend():
    path = OUT/"perfiles.json"
    profiles = json.loads(path.read_text())
    for label, config in alternatives(profiles["ajustado"][2]).items():
        benchmark(label, config)
        profiles[label] = config
    path.write_text(json.dumps(profiles, indent=2))


def run():
    data = records()
    OUT.mkdir(exist_ok=False)
    benchmark("inicial", RAW)
    cuts = calibrate(data)
    print("Cortes elegidos en 640", cuts, flush=True)
    profiles = {
        "inicial": RAW,
        "ajustado": ("combinado", "original", cuts),
        "pequenos": ("combinado", "segmento_512", cuts),
        "multiescala": ("combinado-multi", "segmento_512", cuts),
        **BASELINES,
    }
    for name, config in profiles.items():
        if name != "inicial":
            benchmark(name, config)
    (OUT/"perfiles.json").write_text(json.dumps(profiles, indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    elif sys.argv[1:] == ['--alternativas']:
        extend()
    elif len(sys.argv) == 4 and sys.argv[1] == "--measure":
        measure(sys.argv[2], *json.loads(sys.argv[3]), OUT, combined=True)
    else:
        raise SystemExit("Ejecute python -m tools.ml6.combined_eval")
