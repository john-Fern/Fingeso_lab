"""Evaluación T18 en CPU con perfiles y referencias fijados antes de ver predicciones."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from tools.evaluate_ml_fixtures import metrics as fixture_metrics
from tools.ml6.context import BASE, SIZES
from tools.ml6.evaluate import annotate, match, score, verify, write_csv
from tools.ml6.inference import (CATEGORIES, DEFAULT, GEOMETRIES, ROOT, model_for, proposals, select)
from tools.ml6.sweep import total, validation

REFERENCE_CONTEXT = "0c2cd4040df1552ec89f9cbb36f07720d1754eb4290ccc3c21736c897aa724eb"
PROFILES = {
    "publicado":("publicado","original",DEFAULT),
    "anterior":("last","original",DEFAULT),
    "ajustado":("last","segmento_768",(.60,.50,.35)),
    "A":("contexto-A","original",DEFAULT),
    "B":("contexto-B","original",DEFAULT),
}


def extra():
    d=BASE/"desarrollo"
    verify(d/"casos.json",REFERENCE_CONTEXT)
    for row in json.loads((d/"casos.json").read_text()):
        verify(d/row["file"],row["sha256"])
        yield row


def summarize(label,group,classes):
    rows=[]
    for c in CATEGORIES:
        sums=total(classes[c])
        rows.append(dict(profile=label,group=group,category=c,**sums,macro=None))
    overall=total(rows)
    macro=sum(r["f1"] for r in rows)/3 if all(r["tp"]+r["fn"]>0 for r in rows) else None
    rows.append(dict(profile=label,group=group,category="global",**overall,macro=macro))
    return rows


def real(profile,run,cases,dest):
    records,measurements,per_image=[],[],[]
    for group,source in cases.items():
        times=[]
        for j in range(3):
            start=perf_counter()
            output=[run(path) for _,path,_ in source]
            times.append(perf_counter()-start)
            if j and previous!=output:
                raise ValueError("Predicciones inestables")
            previous=output
        measurements.append(dict(profile=profile,group=group,images=len(source),
                                 median_s=median(times),runs_s=times))
        classes=defaultdict(list)
        for (name,path,gt),pred in zip(source,output):
            pairs=match(gt,pred)
            for c in CATEGORIES:
                classes[c].append(score(gt,pred,pairs,c))
            per_image.extend(summarize(profile,name,{c:[classes[c][-1]] for c in CATEGORIES}))
            (dest/f"{name}.json").write_text(json.dumps(dict(objects=gt,pred=pred,pairs=pairs)))
            annotate(path,gt,pred,pairs,dest/f"{name}.png")
        records.extend(summarize(profile,group,classes))
    return records,measurements,per_image


def synthetic(profile,run,folder,dest):
    val=[r for r in json.loads((folder/"records.json").read_text()) if r["split"]=="val"]
    if len(val)!=SIZES["val"] or any(r["family"]!="galeria" for r in val):
        raise ValueError("Validación inesperada")
    groups=defaultdict(lambda:defaultdict(list))
    variants=defaultdict(Counter)
    elapsed=0.
    details=[]
    for row in val:
        path=folder/"images/val"/(row["key"]+".png")
        truth=[dict(o,reference_id=i) for i,o in enumerate(row["objects"])]
        start=perf_counter()
        pred=run(path)
        elapsed+=perf_counter()-start
        stats,counts,pairs=fixture_metrics(pred,truth)
        hit={p["reference_id"] for p in pairs}
        for i,o in enumerate(truth):
            variants[o["variant"]].update(n=1,tp=int(i in hit))
        for group in ("val","escaneo" if row["scan"] else "limpio",
                      "negativos" if row["negative"] else "con_simbolos"):
            for c in CATEGORIES:
                groups[group][c].append(stats[c])
        details.append(dict(profile=profile,image=row["key"],**counts))
    write_csv(dest/"synthetic.csv",details)
    rows=[]
    for group,classes in groups.items():
        rows.extend(summarize(profile,group,classes))
    tags=[dict(profile=profile,variant=k,n=v["n"],tp=v["tp"],recall=v["tp"]/v["n"])
          for k,v in sorted(variants.items())]
    return rows,tags,dict(profile=profile,group="val",images=len(val),median_s=elapsed,runs_s=[elapsed])


def regression(profile,run):
    rows=[]
    for path in sorted((ROOT/"tests/fixtures/ml").glob("0[1-5]_*.png")):
        ref=json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
        verify(path,ref["image_sha256"])
        _,stats,_=fixture_metrics(run(path),ref["symbols"])
        rows.append(dict(profile=profile,image=path.stem,**stats))
    return rows


def evaluate(poc,dest,profiles=PROFILES):
    dest.mkdir(exist_ok=False)
    cases={"historico":list(validation(poc)),
           "adicional":[(r["name"],BASE/"desarrollo"/r["file"],r["objects"]) for r in extra()]}
    metrics,timings,images,variants,controls=[],[],[],[],[]
    for label in profiles:
        name,geom,cuts=PROFILES[label]
        net=model_for(name)

        def run(path):
            boxes,_=proposals(net,path,GEOMETRIES[geom])
            return select(boxes,cuts)

        out=dest/label
        out.mkdir()
        controls.extend(regression(label,run))
        records,times,individual=real(label,run,cases,out)
        metrics.extend(records)
        timings.extend(times)
        images.extend(individual)
        rows,tags,elapsed=synthetic(label,run,BASE/"data",out)
        metrics.extend(rows)
        variants.extend(tags)
        timings.append(elapsed)
        print(label,[(r["group"],r["tp"],r["fp"],r["fn"]) for r in records+rows
                     if r["category"]=="global"],flush=True)
    for stem,data in (("metrics",metrics),("times",timings),("individual",images),
                      ("variants",variants),("fixtures",controls)):
        write_csv(dest/(stem+".csv"),data)


if __name__=="__main__":
    evaluate(Path(sys.argv[1]),BASE/"evaluacion")
