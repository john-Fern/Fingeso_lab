"""Casos procedurales de fondo. No usa ni copia píxeles de validación."""
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tools.ml6.inference import DEFAULT, FOLDER, GEOMETRIES, model_for, proposals, select
from tools.ml6.evaluate import write_csv


def draw_background(kind, seed):
    rng = random.Random(seed)
    im = Image.new("L", (640,640), 255)
    d = ImageDraw.Draw(im)
    for i in range(4):
        for j in range(4):
            x,y = 80+i*160+rng.randint(-20,20),80+j*160+rng.randint(-20,20)
            w = rng.randint(1,3)
            if kind=="flechas":
                d.line((x,y-43,x,y+65),0,w)
                d.polygon([(x,y-44),(x-9,y-4),(x,y-12),(x+9,y-4)],255,0,width=2)
                d.text((x+10,y),str(i+2),fill=0,font=ImageFont.load_default(size=16))
            elif kind=="cotas":
                d.polygon([(x-57,y),(x+26,y-32),(x+57,y-20),(x+57,y+20),(x+26,y+32)],255,90)
                d.text((x-20,y-17),f"+0.{j+1}",fill=0,font=ImageFont.load_default(size=30))
            elif kind=="texto":
                d.line((x-11,y-68,x-11,y+67),0,w)
                d.text((x-7,y),rng.choice("34hd6b"),fill=0,font=ImageFont.load_default(size=21))
                d.line((x-10,y-14,x+62,y-14),45,2)
            elif kind=="muros":
                d.rectangle((x-15,y-29,x+16,y+32),outline=23,width=w)
                for n in range(0,32,5):
                    d.line((x-14+n,y-28,x-14,y-28+n),35,1)
                    d.line((x+15,y+31-n,x+15-n,y+31),35,1)
                d.line((x+16,y,x+60,y),20,w)
                d.line((x+16,y+6,x+60,y+6),20,w)
            else:
                d.line((x-63,y-40,x+53,y-40),48,w)
                d.line((x-63,y-45,x+53,y-45),89,w)
                d.line((x+53,y-45,x+53,y+60),66,w)
    if seed%2:
        im = im.transpose(Image.Transpose.ROTATE_90)
    if seed%3:
        im = im.filter(ImageFilter.GaussianBlur(.7))
        im.putdata([max(0,p-rng.randint(0,19)) for p in im.tobytes()])
    return im.convert("RGB")


if __name__ == "__main__":
    dest = FOLDER/"negativos-sinteticos"
    dest.mkdir(exist_ok=False)
    model = model_for("last")
    rows = []
    for kind in ("flechas","cotas","texto","muros","fondo"):
        for seed in range(6):
            path = dest/f"{kind}-{seed}.png"
            draw_background(kind,seed).save(path)
            row = dict(file=path.name, motif=kind, expected=0)
            for profile,g,cuts in [("base","original",DEFAULT),("ajuste","segmento_768",(.60,.50,.35))]:
                boxes,_ = proposals(model,path,GEOMETRIES[g])
                fp = select(boxes,cuts)
                row[profile] = len(fp)
                row["tipos_"+profile] = " ".join(b["type"] for b in fp)
            rows.append(row)
    write_csv(dest/"control.csv",rows)
