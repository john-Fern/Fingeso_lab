"""Entrenamiento experimental acotado. No reemplaza checkpoints previos."""
from hashlib import sha256
import gc
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from tools.ml6.context import BASE
from tools.ml6.inference import MODELS
from tools.ml6.evaluate import verify

COCO = "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1"
EPOCHS = {"pilot":1,"A":6,"B":8}


def run(name, batch):
    import torch
    from ultralytics import YOLO, settings
    if name=="B":
        source=Path(os.environ["ML_POC"])/"yolo-transfer/model/yolo11n.pt"
        digest=COCO
    else:
        source,digest=MODELS["last"]
    verify(source,digest)
    config=BASE/"data"/("pilot.yaml" if name=="pilot" else "data.yaml")
    dest=BASE/name
    if dest.exists() or not config.is_file():
        raise ValueError("Destino ocupado o datos ausentes")
    torch.set_num_threads(4)
    settings.update({"sync":False, "runs_dir":str(BASE/"runs")})
    torch.cuda.reset_peak_memory_stats()
    start=perf_counter()
    params=dict(epochs=EPOCHS[name],imgsz=640,batch=batch,workers=0,device=0,amp=False,
                cache=False,exist_ok=False,optimizer="AdamW",lr0=.0007 if name=="B" else .00025,
                lrf=.2,weight_decay=.0005,warmup_epochs=.5 if name=="B" else 0,
                seed=1650616,deterministic=True,patience=3,pretrained=True,mosaic=0,
                copy_paste=0,mixup=0,degrees=0,fliplr=0,flipud=0,translate=.025,
                scale=.08,hsv_h=0,hsv_s=0,hsv_v=.06,close_mosaic=0,plots=False,
                save=True,save_period=2,verbose=False)
    model=YOLO(str(source),task="detect")
    model.train(data=str(config),project=str(BASE),name=name,**params)
    result=dict(seconds=round(perf_counter()-start,2),peak_bytes=torch.cuda.max_memory_allocated(),
                gpu=torch.cuda.get_device_name(0),torch=torch.__version__,params=params,
                base=digest,weights={k:sha256((dest/f"weights/{k}.pt").read_bytes()).hexdigest()
                                     for k in ("best","last")})
    with (dest/"summary.json").open("x") as f:
        json.dump(result,f,indent=2)
    print(result,flush=True)


def main(name):
    os.environ.update(YOLO_CONFIG_DIR=str(BASE/"cfg"),YOLO_OFFLINE="true",
                      YOLO_AUTOINSTALL="false",CUBLAS_WORKSPACE_CONFIG=":4096:8")
    import torch
    if name not in EPOCHS or not torch.cuda.is_available():
        raise ValueError("Revise el nombre y la disponibilidad de CUDA")
    if name!="pilot" and not (BASE/"pilot/summary.json").exists():
        raise ValueError("Falta piloto")
    os.chdir(BASE)
    for batch in (4,2,1):
        try:
            run(name,batch)
            return
        except RuntimeError as exc:
            if "out of memory" not in str(exc).lower() or batch==1:
                raise
            dest=BASE/name
            if dest.exists():
                dest.rename(BASE/f"{name}-oom-{batch}")
        gc.collect()
        torch.cuda.empty_cache()


if __name__=="__main__":
    main(sys.argv[1])
