"""Escenas eléctricas propias. Contextos y familias separados, sin leer planos de prueba."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

from tools.ml6.backgrounds import draw_background
from tools.ml6.dataset import check, COLORS
from tools.ml6.inference import ROOT, CATEGORIES

BASE = ROOT/".runtime/contexto"
SIDE = 640
SEED = 1650616
SIZES = {"train":1536, "val":192}
# Fuentes y convenciones verificadas en docs/lab6/ml/contexto.md.
TRAIN = (("centro","cruz","aro_cruz","aplique","plafon","panel","aro_mas"),
         ("simple","doble","fuerza","fuerza2","semi","semi2","caja_simple","caja_doble"),
         ("uno","dos","tres","combinado"))
VAL = (("led_aro","led_radial","led_cruz"),("toma1","toma2","toma3"),
       ("inclinado1","inclinado2","inclinado3"))


def glyph(kind, width):
    """Máscara negra local a escala doble. El recorte de tinta define la caja."""
    g = np.full((144,144),255,np.uint8)

    def line(x,y,u,v):
        cv2.line(g,(72+x,72+y),(72+u,72+v),0,width)

    def ring(x,y,r,fill=False):
        cv2.circle(g,(72+x,72+y),r,0,-1 if fill else width)

    if kind in ("centro","cruz","aro_cruz","aplique","led_cruz"):
        line(-22,-22,22,22)
        line(22,-22,-22,22)
        if kind in ("centro","led_cruz"):
            ring(0,0,9 if kind=="centro" else 4,True)
        if kind in ("aro_cruz","led_cruz"):
            ring(0,0,22 if kind=="aro_cruz" else 17)
        if kind=="aplique":
            line(0,0,0,42)
            line(-20,42,20,42)
    elif kind=="panel":
        cv2.rectangle(g,(15,59),(129,85),0,width)
        for x in (-34,0,34):
            line(x,-13,x,13)
        ring(0,0,6,True)
    elif kind in ("plafon","led_aro","led_radial","aro_mas"):
        ring(0,0,18 if kind=="led_aro" else 16)
        if kind=="led_aro":
            ring(0,0,12)
        elif kind=="plafon":
            ring(0,0,13)
        else:
            line(0,-16,0,16)
            line(-16,0,16,0)
            if kind=="led_radial":
                line(-11,-11,11,11)
                line(-11,11,11,-11)
    elif kind in TRAIN[1]+VAL[1]:
        filled = kind in ("simple","doble","fuerza2","caja_simple","caja_doble")
        cv2.ellipse(g,(72,72),(22,22),0,180,360,0,-1 if filled else width)
        line(-22,0,22,0)
        n = int(kind[-1]) if kind.startswith("toma") else (2 if kind.endswith(("2","doble")) else 1)
        for x in {1:[0],2:[-6,6],3:[-9,0,9]}[n]:
            line(x,-20,x,-22-(19 if kind.startswith("toma") else 11))
        if kind.startswith("caja"):
            ring(0,17,13)
        if kind=="fuerza":
            for x in range(-12,16,6):
                line(x,-11,x+4,-2)
    elif kind in TRAIN[2]+VAL[2]:
        ring(0,8,15)
        if kind=="combinado":
            line(-23,44,23,-28)
            line(-23,44,-40,44)
            line(23,-28,40,-28)
        else:
            sloped = kind.startswith("inclinado")
            n = int(kind[-1]) if sloped else ("uno","dos","tres").index(kind)+1
            end = 4 if sloped else -10
            line(-14,2,end,-44)
            for j in range(n):
                x = end-(3 if sloped else 1)*j
                line(x,-44+8*j,x+19,-44+8*j+(5 if sloped else 0))
    else:
        raise ValueError(kind)
    x,y,w,h = cv2.boundingRect(255-g)
    return g[y:y+h,x:x+w]


def scene(split,index):
    if split not in SIZES or not 0 <= index < SIZES[split]:
        raise ValueError("Índice inválido")
    val = split=="val"
    seed = SEED+index+100000*val
    rng = random.Random(seed)
    r,pick = rng.randint,rng.choice
    arr = np.full((1280,1280),255,np.uint8)
    tone = r(38,192)
    pen = pick([1,2,2,3,4])
    negative = index%6==0
    scan = index%5 in (1,3)
    scale = rng.uniform(.60,1.40) if not val else rng.uniform(.72,1.24)
    wall = pick(["simple","doble","achurado"])
    gap = r(6,13)
    forms = VAL if val else TRAIN
    labels = []

    def line(x,y,u,v,c=tone,w=pen):
        cv2.line(arr,(2*x,2*y),(2*u,2*v),c,w)

    def rect(x,y,u,v,c=tone,w=pen):
        cv2.rectangle(arr,(2*x,2*y),(2*u,2*v),c,w)

    def text(s,x,y,c=tone):
        cv2.putText(arr,s,(2*x,2*y),cv2.FONT_HERSHEY_SIMPLEX,rng.uniform(.65,1.25),c,r(1,3))

    def wall_h(x,y,u):
        line(x,y,u,y)
        if wall!="simple":
            line(x,y+gap,u,y+gap)
        if wall=="achurado":
            for a in range(x,u-gap,6):
                line(a,y+gap,a+gap,y,tone,1)

    def wall_v(x,y,v):
        line(x,y,x,v)
        if wall!="simple":
            line(x+gap,y,x+gap,v)
        if wall=="achurado":
            for b in range(y,v-gap,6):
                line(x,b+gap,x+gap,b,tone,1)

    # La validación tiene tres recintos sobre una galería. Entrenamiento usa
    # dos alas, una planta en L o una pareja de recintos con acceso inferior.
    if val:
        top,bottom = r(58,90),r(423,495)
        edges = [34,r(210,238),r(402,430),600]
        rooms = [(a,top,b,bottom) for a,b in zip(edges,edges[1:])]
        wall_h(26,bottom+91,603)
        for x in edges:
            rect(x,bottom+84,x+12,bottom+101)
        family = "galeria"
    else:
        mid = r(262,360)
        level = r(254,346)
        family = pick(["doble","ele","planta","desfase"])
        rooms = [(36,52,mid,level),(mid,52,596,level)]
        if family=="doble":
            rooms = [(36,52,mid,555),(mid,52,596,555)]
        else:
            second = mid if family!="desfase" else r(255,370)
            rooms.append((36,level,second,580))
            if family!="ele":
                rooms.append((second,level,596,580))
    plan = pick([(0,1,2),(0,1,2),(0,2),(1,),(0,1,2)])
    for a,b,c,e in rooms:
        # Ventana arriba y vano con hoja y arco abajo.
        cx,cy=(a+c)//2,(b+e)//2
        width=min((c-a)//4,r(36,66))
        if val or b==52:
            wall_h(a,b,cx-width)
            wall_h(cx+width,b,c)
            for off in (0,gap//2,gap):
                line(cx-width,b+off,cx+width,b+off,tone,1)
            for x in (cx-width,cx,cx+width):
                line(x,b,x,b+gap)
        wall_v(a,b,e)
        wall_v(c,b,e)
        x=a+r(18,32)
        door=r(45,66)
        wall_h(a,e,x)
        wall_h(x+door,e,c)
        line(x,e,x,e-door)
        cv2.ellipse(arr,(2*x,2*e),(door*2,door*2),0,270,360,tone,pen)
        # Lavamanos, mesa o cama y cotas interiores.
        fx,fy=c-53,b+49
        furniture = r(0,2)
        if furniture==0:
            rect(fx-27,fy-19,fx+25,fy+21)
            cv2.ellipse(arr,(2*fx,2*fy),(36,26),0,0,360,tone,pen)
            cv2.circle(arr,(2*fx,2*fy),5,tone,pen)
        elif furniture==1:
            rect(fx-45,fy-23,fx+19,fy+55)
            rect(fx-38,fy-17,fx+12,fy+4)
        else:
            rect(fx-54,fy-12,fx+9,fy+17)
            for tx in (fx-47,fx-20):
                rect(tx,fy+18,tx+16,fy+34)
        text(pick(["SALA","BANO","OF.","HALL","P1","ESTAR"]) if not val else "AULA",a+21,b+42)
        text(pick(["h=0.3","h:1.1","2.45","6","9","a","3"]),a+16,cy-8)
        # Motivos de falsas alarmas vistos en la revisión anterior.
        cv2.circle(arr,(2*(c-45),2*(e-40)),29,tone,pen)
        text(str(r(1,8)),c-52,e-34)
        line(a+12,b+gap+3,c-10,b+gap+3,tone,1)
        if negative or rng.random()<.45:
            line(a+23,cy,c-7,cy,42,2)
            line(cx,cy-44,cx,cy+52,42,2)
            for dy in (-9,9):
                line(cx+20,cy,cx-6,cy+dy,32,3)
                line(cx-6,cy+dy,cx,cy,32,2)
        if negative:
            continue
        # Centros y mandos unidos al acceso. Tomas al borde del muro.
        light = pick(forms[0])
        lx,ly = cx+r(-11,11),cy+r(-10,10)
        if light=="aplique":
            ly=b+gap+25
        sx,sy = x+door+r(20,31),e-24
        ex,ey = a+gap+r(8,20),cy+r(-25,28)
        if 0 in plan:
            line(lx,ly,sx,ly,30,pen)
            line(sx,ly,sx,sy,30,pen)
            text(pick(["a","b","2","c","4"]),sx+r(1,15),sy-r(6,23),51)
        if 1 in plan:
            line(ex,ey,ex,b+27,31,pen)
            line(ex,b+27,cx,b+27,31,pen)
        for k,kind,px,py,turn in [
                (0,light,lx,ly,2 if light=="aplique" else pick([0,1])),
                (1,pick(forms[1]),ex,ey,1),
                (2,pick(forms[2]),sx,sy,pick([0,0,0,1,3]))]:
            if k not in plan:
                continue
            g = np.rot90(glyph(kind,r(1,4)),turn)
            factor = scale*rng.uniform(.88,1.10)
            w,h = (max(12,round(v*factor)) for v in (g.shape[1],g.shape[0]))
            l,t = 2*px-w//2,2*py-h//2
            if any(l<right+6 and l+w>left-6 and t<bottom+6 and t+h>top-6
                   for _,_,(left,top,right,bottom) in labels):
                continue
            patch = cv2.resize(g,(w,h),interpolation=cv2.INTER_LINEAR)
            target = arr[t:t+h,l:l+w]
            target[:] = np.minimum(target,np.maximum(patch,r(0,45)))
            labels.append((k,kind,(l,t,l+w,t+h)))
    for i in range(4):
        q=35+142*i
        line(q,23,q+145,23)
        line(q,10,q,47)
        line(q-6,30,q+6,16)
        text(f"{r(1,5)}.{r(10,99)}",q+25,19)
        line(619,27,619,604)
        line(605,q,639,q)
        text(str(r(2,9)),611,q-6,12)
    if negative:
        # No hay llamadas de dibujo eléctrico en esta rama.
        assert not labels
    rot = r(0,3)
    arr = np.rot90(arr,rot)
    objects = []
    for k,kind,(l,t,u,v) in labels:
        for _ in range(rot):
            l,t,u,v = t,1280-u,v,1280-l
        objects.append(dict(type=CATEGORIES[k],variant=kind,bbox=[a/2 for a in (l,t,u,v)]))
    arr = cv2.resize(arr,(640,640),interpolation=cv2.INTER_AREA)
    if scan:
        gen=np.random.default_rng(seed)
        arr=cv2.GaussianBlur(arr,(5,5),rng.uniform(.34,.84))
        noise=gen.normal(-r(3,18),rng.uniform(1,6),arr.shape)
        arr=np.clip(arr+noise,0,255).astype(np.uint8)
        _,compressed=cv2.imencode(".jpg",arr,[cv2.IMWRITE_JPEG_QUALITY,r(48,89)])
        arr=cv2.imdecode(compressed,cv2.IMREAD_GRAYSCALE)
    return Image.fromarray(arr), dict(family=family,scan=scan,wall=wall,objects=objects,
                                      negative=negative,seed=seed,split=split)


def write(args):
    split,index,folder = args
    if split=="train" and index>=SIZES["train"]-14:
        motif,i=([("flechas",i) for i in range(6)]+[("muros",i) for i in range(6)]+
                 [("cotas",1),("cotas",3)])[index-SIZES["train"]]
        image=draw_background(motif,i).convert("L")
        meta=dict(negative=True,objects=[],family=motif,scan=bool(i%3),seed=i,split=split)
    else:
        image,meta=scene(split,index)
    key=f"{split}-{index:04d}"
    assert bool(meta["objects"])!=meta["negative"]
    lines=[]
    for obj in meta["objects"]:
        l,t,u,v=obj["bbox"]
        lines.append(f'{CATEGORIES.index(obj["type"])} {(l+u)/1280} {(t+v)/1280} {(u-l)/640} {(v-t)/640}\n')
    image.save(folder/"images"/split/(key+".png"),compress_level=1)
    (folder/"labels"/split/(key+".txt")).write_text("".join(lines))
    if index<18 or index>=SIZES[split]-14:
        annotate(image,meta).save(folder/"samples"/(key+".png"))
    # Huella perceptual de contraste espacial, 256 bits.
    small=np.asarray(image.resize((17,16)),dtype=int)
    meta.update(key=key,sha=sha256(image.tobytes()).hexdigest(),
                dhash=np.packbits(small[:,1:]>small[:,:-1]).tobytes().hex())
    return meta


def annotate(image,meta):
    out=image.convert("RGB")
    d=ImageDraw.Draw(out)
    for obj in meta["objects"]:
        d.rectangle(obj["bbox"],outline=COLORS[CATEGORIES.index(obj["type"])],width=2)
    return out


def build(folder):
    folder.mkdir(exist_ok=False,parents=True)
    (folder/"samples").mkdir()
    for split in SIZES:
        for what in ("images","labels"):
            (folder/what/split).mkdir(parents=True)
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(write,[(s,i,folder) for s,n in SIZES.items() for i in range(n)],chunksize=12))
    (folder/"records.json").write_text(json.dumps(data))
    if len({row["sha"] for row in data})!=len(data):
        raise ValueError("Imágenes duplicadas")
    stats=check(folder)
    hashes={s:[int(row["dhash"],16) for row in data if row["split"]==s] for s in SIZES}
    distance=min((x^y).bit_count() for x in hashes["train"] for y in hashes["val"])
    if distance<12:
        raise ValueError(f"Revisar casi duplicado {distance}")
    for s in SIZES:
        rows=[r for r in data if r["split"]==s]
        stats[s].update(families=Counter(r["family"] for r in rows),scans=sum(r["scan"] for r in rows),
                        variants=Counter(o["variant"] for r in rows for o in r["objects"]))
    if set(stats["train"]["families"]) & set(stats["val"]["families"]):
        raise ValueError("Familia compartida")
    stats["min_hamming_256"]=distance
    (folder/"summary.json").write_text(json.dumps(stats,indent=2))
    # Subconjunto piloto estratificado por índice. No se reutiliza su checkpoint.
    for s,n in (("train",96),("val",24)):
        (folder/(s+".txt")).write_text("".join(f"./images/{s}/{s}-{i:04d}.png\n" for i in range(n)))
    for name,tr,va in [("pilot","train.txt","val.txt"),("data","images/train","images/val")]:
        (folder/(name+".yaml")).write_text(f"path: {folder.resolve().as_posix()}\ntrain: {tr}\nval: {va}\n"
            "names: [luminaria, enchufe, interruptor]\n")
    print(stats)


if __name__=="__main__":
    build(BASE/"data")
