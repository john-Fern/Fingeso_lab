"""Calibración y medición con las referencias de desarrollo autorizadas."""
from collections import defaultdict
from itertools import product
import json
import os
from pathlib import Path
from statistics import median, mean
import subprocess
import sys
from time import perf_counter

import psutil
from tools.ml6.context import BASE
from tools.ml6.context_eval import extra
from tools.ml6.evaluate import match, score, write_csv, annotate
from tools.ml6.inference import GEOMETRIES, CATEGORIES, ROOT, THRESHOLDS
from tools.ml6.fusion import collect, filter_profile, BASE_CUTS, GEOM, MIXED
from tools.ml6.sweep import validation, total

OUT = ROOT/".runtime/fusion-geometrias"
PROJECT = {"sector":"Campo Lindo","bodega":"USM","sede":"La Primavera","tomas":"La Primavera",
           "arquitectura":"La Primavera","iluminacion-p1":"Casa C","enchufes-p1":"Casa C"}


def cases():
    for name,path,gt in validation(Path(os.environ["ML_POC"])):
        yield "historico",name,path,gt
    for row in extra():
        yield "adicional",row["name"],BASE/"desarrollo"/row["file"],row["objects"]


def counts(gt,pred):
    pairs=match(gt,pred)
    return [score(gt,pred,pairs,c) for c in CATEGORIES]


def aggregate(rows):
    by_class=[total(items) for items in zip(*rows)]
    valid=[r["f1"] for r in by_class if r["tp"]+r["fn"]]
    return by_class,dict(**total(by_class),macro=mean(valid) if valid else None)


def tune(geometries):
    OUT.mkdir(parents=True,exist_ok=False)
    winners={}
    scan=[]
    for profile in ("contexto-A","contexto-B"):
        models={}
        best=None
        for geom in geometries:
            cache=[(group,name,gt,collect(path,profile,geom,models)[0]) for group,name,path,gt in cases()]
            for cuts in product(THRESHOLDS,repeat=3):
                groups=defaultdict(list)
                for group,name,gt,boxes in cache:
                    pred=filter_profile(boxes,profile,cuts)
                    groups[group].append(counts(gt,pred))
                    if name=="arquitectura":
                        false_alarms=len(pred)
                h,a=[aggregate(groups[g])[1] for g in ("historico","adicional")]
                value=mean([h["macro"],a["macro"]])
                rank=(value,-false_alarms,h["tp"],-sum(cuts))
                if best is None or rank>best:
                    best=rank
                    winners[profile]=dict(geometry=geom,cuts=cuts)
                scan.append(dict(profile=profile,geometry=geom,L=cuts[0],E=cuts[1],I=cuts[2],objective=value,
                                 hist_macro=h["macro"],extra_macro=a["macro"],empty_fp=false_alarms))
        del models
    write_csv(OUT/"calibracion.csv",scan)
    (OUT/"cortes.json").write_text(json.dumps(winners,indent=2))
    print(winners,flush=True)


def benchmark(profile):
    wins=json.loads((OUT/"cortes.json").read_text())
    config=wins.get("contexto-A" if profile in MIXED else profile,dict(cuts=BASE_CUTS,geometry=GEOM))
    geom=config["geometry"]
    cuts=(config["cuts"][0],*BASE_CUTS[1:]) if profile in MIXED else config["cuts"]
    measure(profile, profile, geom, cuts, OUT)


def measure(profile, model, geom, cuts, folder, *, combined=False):
    """Una ejecución por proceso con idéntico calentamiento para cada perfil."""
    models={}
    process=psutil.Process()
    initial=process.memory_info().rss
    def run(path):
        return filter_profile(collect(path,model,geom,models)[0],model,cuts)
    run(ROOT/"tests/fixtures/ml/01_sencillo.png")
    dest=folder/profile
    dest.mkdir()
    detail=[]
    groups=defaultdict(list)
    records=list(cases())
    times=defaultdict(list)
    saved={}
    for rep in range(3):
        for group,name,path,gt in records:
            start=perf_counter()
            pred=run(path)
            times[name].append(perf_counter()-start)
            if rep and saved[name]!=pred:
                raise ValueError("Variación entre repeticiones")
            saved[name]=pred
    mem=process.memory_info()
    for group,name,path,gt in records:
        pred=saved[name]
        scores=counts(gt,pred)
        for level,key in [("grupo",group),("proyecto",PROJECT[name]),("plano",name)]:
            groups[level,key].append(scores)
        pairs=match(gt,pred)
        if combined:
            groups["grupo","total85"].append(scores)
            (dest/(name+".json")).write_text(json.dumps(dict(pred=pred,objects=gt,pairs=pairs)))
        annotate(path,gt,pred,pairs,dest/(name+".png"))
    for (level,key),items in groups.items():
        per,overall=aggregate(items)
        for c,row in zip((*CATEGORIES,"global"),[*per,overall]):
            detail.append(dict(profile=profile,level=level,name=key,category=c,macro=row.get("macro"),
                               **{k:row[k] for k in ("tp","fp","fn","precision","recall","f1")}))
    write_csv(dest/"metrics.csv",detail)
    timings=[]
    keys = ("historico","adicional",*PROJECT)
    for key in (*keys,"total85") if combined else keys:
        names=[n for g,n,_,_ in records if key in (g,n,"total85")]
        samples=[sum(times[n][i] for n in names) for i in range(3)]
        timings.append(dict(profile=profile,name=key,median_s=median(samples),runs_s=samples,
                            initial_mib=initial/2**20,rss_mib=mem.rss/2**20,peak_mib=mem.peak_wset/2**20))
    write_csv(dest/"coste.csv",timings)
    empty=run(ROOT/"tests/fixtures/ml/04_sin_componentes.png")
    print(profile,cuts,"FP vacío sintético",len(empty),flush=True)
    (dest/"vacio.json").write_text(json.dumps(len(empty)))


if __name__=="__main__":
    common = "--comun-768" in sys.argv[1:]
    if common:
        OUT = ROOT/".runtime/fusion-control-768"
    profiles = [arg for arg in sys.argv[1:] if arg != "--comun-768"]
    if profiles:
        benchmark(profiles[0])
    else:
        tune([GEOM] if common else GEOMETRIES)
        for profile in ("last","contexto-A","contexto-B",*MIXED):
            flags = ["--comun-768"] if common else []
            subprocess.run([sys.executable,"-m","tools.ml6.fusion_eval",profile,*flags],check=True)
