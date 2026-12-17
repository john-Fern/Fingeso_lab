"""Verificar cada etiqueta y descartar contaminación de negativos, sin ejecutar YOLO."""
import json
from hashlib import sha256
from collections import Counter
from unittest.mock import patch

import numpy as np
from PIL import Image

from tools.ml6.context import BASE, CATEGORIES, scene
from tools.ml6.inference import FOLDER


def digest(im):
    return sha256(im.tobytes()).hexdigest()


def audit(folder):
    rows=json.loads((folder/"records.json").read_text())
    hard=set()
    for path in (FOLDER/"negativos-sinteticos").glob("*.png"):
        with Image.open(path) as image:
            hard.add(digest(image.convert("L")))
    counts=Counter()
    for row in rows:
        split,key=row["split"],row["key"]
        lines=(folder/"labels"/split/(key+".txt")).read_text().splitlines()
        if len(lines)!=len(row["objects"]) or bool(lines)==row["negative"]:
            raise ValueError(f"Etiquetas inconsistentes en {key}")
        with Image.open(folder/"images"/split/(key+".png")) as im:
            if digest(im)!=row["sha"]:
                raise ValueError(f"Imagen modificada en {key}")
            if row["negative"]:
                if row["family"] in ("flechas","cotas","muros"):
                    if row["sha"] not in hard:
                        raise ValueError("Falta o cambió el control negativo previo")
                    counts["hard"]+=1
                else:
                    with patch("tools.ml6.context.glyph",side_effect=AssertionError):
                        orig,_=scene(split,int(key[-4:]))
                    if digest(orig)!=row["sha"]:
                        raise ValueError(f"Fondo distinto en {key}")
                counts["negative"]+=1
            for obj,line in zip(row["objects"],lines):
                k,x,y,w,h=map(float,line.split())
                box=[(x-w/2)*640,(y-h/2)*640,(x+w/2)*640,(y+h/2)*640]
                if (k!=CATEGORIES.index(obj["type"]) or not np.allclose(obj["bbox"],box)
                        or im.crop(obj["bbox"]).getextrema()[0]>=185):
                    raise ValueError(f"Clase, coordenadas o tinta incorrectas en {key}")
                counts["verified"]+=1
    return dict(counts)


if __name__=="__main__":
    print(audit(BASE/"data"))
