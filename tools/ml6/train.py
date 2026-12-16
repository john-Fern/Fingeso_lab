"""Experimento offline aislado. El destino debe ser nuevo."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time


def main(folder):
    from p3_detector_ml.detector import DEFAULT_WEIGHTS, EXPECTED_SHA256

    folder = folder.resolve()
    config = folder / "data/data.yaml"
    if not config.is_file() or (folder / "candidato").exists():
        raise ValueError("Falta dataset o ya existe un candidato")
    if hashlib.sha256(DEFAULT_WEIGHTS.read_bytes()).hexdigest() != EXPECTED_SHA256:
        raise ValueError("Base distinta de la publicada")
    os.environ.update(YOLO_CONFIG_DIR=str(folder / "gpu-config"), YOLO_OFFLINE="true",
                      YOLO_AUTOINSTALL="false", CUBLAS_WORKSPACE_CONFIG=":4096:8")
    import torch
    from ultralytics import YOLO, settings
    if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0] < 2 * 1024**3:
        raise RuntimeError("Se requieren CUDA y al menos 2 GiB libres")
    torch.set_num_threads(4)
    settings.update({"sync": False, "runs_dir": str(folder / "runs")})
    os.chdir(folder)
    start = time.perf_counter()
    model = YOLO(str(DEFAULT_WEIGHTS))
    model.train(data=str(config), epochs=8, imgsz=640, batch=4, workers=0, device=0,
                amp=False, cache=False, project=str(folder), name="candidato", exist_ok=False,
                optimizer="AdamW", lr0=.0002, lrf=.2, weight_decay=.0005, warmup_epochs=0,
                seed=61216, deterministic=True, patience=0, pretrained=True, mosaic=0,
                copy_paste=0, mixup=0, degrees=0, fliplr=0, flipud=0, translate=.04,
                scale=.1, hsv_h=0, hsv_s=0, hsv_v=.08, close_mosaic=0,
                plots=False, save=True, verbose=False)
    weight = folder / "candidato/weights/last.pt"
    report = dict(seconds=round(time.perf_counter()-start, 2), gpu=torch.cuda.get_device_name(0),
                  torch=torch.__version__, peak_bytes=torch.cuda.max_memory_allocated(),
                  base=EXPECTED_SHA256, candidate=hashlib.sha256(weight.read_bytes()).hexdigest())
    with (folder / "training.json").open("x") as out:
        json.dump(report, out, indent=2)
    print(report)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
