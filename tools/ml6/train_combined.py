"""Verifica el inventario privado y entrena una sola corrida de proximo.yaml."""
import argparse
from hashlib import sha256
import json
import os
from time import perf_counter

import cv2
import numpy as np
from PIL import Image
import yaml

from tools.ml6.evaluate import ROOT, verify
from tools.ml6.inference import MODELS
from tools.ml6.prepare_combined import MANIFEST

DATA = ROOT / ".runtime/fusion/combinado"
RUN = DATA / "runs/combinado"


def normalized(images):
    rows = np.asarray(images, dtype=np.float32).reshape(len(images), -1)
    rows = rows - rows.mean(axis=1, keepdims=True)
    return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-8)


def similarities(train, val):
    """Máxima correlación por par, incluidas rotaciones de 90° y reflexiones."""
    matrix = normalized(train).T
    scores = np.full((len(val), len(train)), -1., np.float32)
    for k in range(4):
        rotated = np.rot90(val, k, axes=(1, 2))
        for flipped in (rotated, rotated[:, :, ::-1]):
            np.maximum(scores, normalized(flipped) @ matrix, out=scores)
    return scores


def audit():
    verify(DATA/"manifest.json", MANIFEST)
    inventory = json.loads((DATA/"manifest.json").read_bytes())
    names = {"train": [], "val": []}
    images = {"train": [], "val": []}
    seen = set()
    for group, name, digest, labels in inventory:
        path = DATA/"images"/group/(name+".png")
        with Image.open(path) as im:
            rgb = im.convert("RGB")
            if sha256(rgb.tobytes()).hexdigest() != digest or digest in seen:
                raise ValueError(name)
            seen.add(digest)
            images[group].append(cv2.resize(np.asarray(rgb.convert("L")), (96, 96),
                                            interpolation=cv2.INTER_AREA))
        names[group].append(name)
        verify(DATA/"labels"/group/(name+".txt"), labels)
    for group, size in (("train", 2196), ("val", 222)):
        files = {p.name for p in (DATA/"images"/group).iterdir()}
        if len(names[group]) != size or files != {s+".png" for s in names[group]}:
            raise ValueError(group)
    scores = similarities(images["train"], images["val"])
    top = []
    sheet = Image.new("RGB", (4*320, 4*160), "white")
    for i, index in enumerate(np.argsort(scores.ravel())[::-1][:16]):
        v, t = np.unravel_index(index, scores.shape)
        top.append([float(scores[v, t]), names["train"][t], names["val"][v]])
        for j, group in enumerate(("train", "val")):
            with Image.open(DATA/"images"/group/(top[-1][j+1]+".png")) as im:
                sheet.paste(im.resize((158, 158)), ((i%4)*320+j*160, i//4*160))
    sheet.save(DATA/"pares.png")
    result = dict(pairs=scores.size, unique=len(seen), top=top,
                  nearest=np.percentile(scores.max(axis=1), [50, 95, 100]).tolist())
    (DATA/"audit.json").write_text(json.dumps(result, indent=2))
    print(result, flush=True)
    if scores.max() >= .95:
        raise ValueError("Revisar posible contaminación entre particiones")


def train():
    params = yaml.safe_load((DATA/"train.yaml").read_text())
    source, digest = MODELS["last"]
    verify(source, digest)
    recipe = yaml.safe_load((ROOT/"tools/ml6/proximo.yaml").read_text())
    expected = dict(path=DATA.as_posix(), train="images/train", val="images/val",
                    names=["luminaria", "enchufe", "interruptor"])
    if (RUN.exists() or yaml.safe_load((DATA/"data.yaml").read_text()) != expected
            or params.pop("model") != str(source)
            or params != dict(recipe, data=str(DATA/"data.yaml"), project=str(DATA/"runs"))):
        raise ValueError("Configuración distinta o destino ocupado")
    os.environ.update(YOLO_CONFIG_DIR=str(DATA/"cfg"), YOLO_OFFLINE="true",
                      YOLO_AUTOINSTALL="false", CUBLAS_WORKSPACE_CONFIG=":4096:8")
    os.chdir(DATA)
    import torch
    from ultralytics import YOLO, settings, __version__
    if not torch.cuda.is_available() or "GTX 1650" not in torch.cuda.get_device_name(0):
        raise RuntimeError("GTX 1650 no disponible")
    torch.set_num_threads(4)
    settings.update({"sync": False, "runs_dir": str(DATA/"runs")})
    torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    model = YOLO(str(source), task="detect")
    model.train(**params, plots=False, verbose=False)
    result = dict(seconds=round(perf_counter()-start, 2), peak_bytes=torch.cuda.max_memory_allocated(),
                  reserved_bytes=torch.cuda.max_memory_reserved(), gpu=torch.cuda.get_device_name(0),
                  torch=torch.__version__, ultralytics=__version__, base=digest, manifest=MANIFEST,
                  weights={k: sha256((RUN/f"weights/{k}.pt").read_bytes()).hexdigest()
                           for k in ("best", "last")})
    with (RUN/"summary.json").open("x") as f:
        json.dump(result, f, indent=2)
    print(result, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    audit()
    if args.train:
        train()
