"""Escenas T18. Solo usa el split train histórico y formas dibujadas por código."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SEED = 61216
N = 640
COLORS = ["#d47b00", "#1861cc", "#00a05c"]


def scene(index):
    rng = random.Random(SEED + index)
    pick = rng.choice
    r = rng.randint
    image = Image.new("L", (2*N, 2*N), 255)
    d = ImageDraw.Draw(image)
    labels = []

    def line(points, ink, w=1):
        d.line([(round(2*x), round(2*y)) for x, y in points], ink, w)

    def ring(x, y, radius, ink, w=2, fill=None):
        d.ellipse((2*(x-radius), 2*(y-radius), 2*(x+radius), 2*(y+radius)), fill, ink, w)

    def text(x, y, value):
        d.text((2*x, 2*y), value, r(0, 100), font=ImageFont.load_default(size=r(24, 44)))

    # Muros, vanos, arcos de apertura, ventanas y mobiliario.
    wall = r(95, 220)
    for y in (25, 316, 610):
        for offset in (0, 9):
            for a, b in [(12, 152), (220, 418), (488, 628)]:
                line([(a, y+offset), (b, y+offset)], wall, 2)
        line([(152, y), (152, y-65)], wall, 2)
        d.arc((174, 2*y-130, 434, 2*y+130), 270, 360, wall, 2)
        for offset in (1, 5, 9):
            line([(418, y+offset), (488, y+offset)], wall, 2)
    for x in (12, 22, 302, 316, 618, 628):
        line([(x, 14), (x, 625)], wall, 2)
    for _ in range(7):
        x, y = r(0, 550), r(0, 584)
        d.rounded_rectangle((2*x, 2*y, 2*x+145, 2*y+82), 10, outline=r(150, 225), width=2)
    for _ in range(14):
        x, y = r(18, 612), r(20, 610)
        kind = r(0, 4)
        if kind < 2:
            ring(x, y, r(7, 19), r(25, 190))
            if kind == 0:
                text(x-5, y-9, str(r(1, 9)))
        elif kind == 2:
            line([(x, y-35), (x, y+24), (x+19, y+24)], wall, 3)
            ring(x, y, 6, wall)
        else:
            text(x, y, pick(["6", "9", "2", "3", "Ø20", "TDA", "+0.20", "h=1,1", "A", "BAÑO"]))

    negative = index % 10 == 0
    kinds = [0, 1, 2] * 3
    rng.shuffle(kinds)
    for j, k in enumerate(kinds):
        x = [100, 320, 530][j % 3] + r(-46, 46)
        y = [105, 314, 530][j // 3] + r(-42, 42)
        ink, wire = r(0, 60), pick([2, 4, 5, 6, 7])
        direction = pick([-1, 1])
        if k == 2:
            x = pick([38, 287, 331, 602]) if j % 3 != 1 else pick([287, 331])
            if j % 3 == 0:
                x = 38
            if j % 3 == 2:
                x = 602
        lead = pick([-1, 1])
        bend = y + lead * r(50, 112)
        start = y if k != 2 or negative else y - pick([0, 5, 9])
        line([(x, start), (x, bend), (x+direction*r(65, 180), bend)], ink, wire)
        text(x+6, bend-16, str(r(2, 5)))
        if negative:
            ring(x, y, r(2, 6), ink, fill=ink)
            continue
        a = r(8, 15)
        w = pick([2, 2, 3, 4])
        if k == 0:
            form = r(0, 4)
            if form == 4:
                d.rectangle((2*x-55, 2*y-12, 2*x+55, 2*y+12), outline=ink, width=w)
                ring(x, y, 3, ink)
                box = (x-30, y-9, x+30, y+9)
            else:
                for dy in (-a, a):
                    line([(x-a, y-dy), (x+a, y+dy)], ink, w)
                if form in (0, 1):
                    ring(x, y, a//2, ink, fill=ink)
                if form == 2:
                    ring(x, y, a, ink, w)
                box = (x-a-2, y-a-2, x+a+2, y+a+2)
        elif k == 1:
            side = pick([0, 180])
            factor = 1 if side == 0 else -1
            d.pieslice((2*x-2*a, 2*y-2*a, 2*x+2*a, 2*y+2*a), side, side+180,
                       fill=pick([ink, ink, 245]), outline=ink, width=w)
            for dx in pick([[0], [-5, 5], [-6, 0, 6]]):
                line([(x+dx, y+factor*a//2), (x+dx, y+factor*(a+8))], ink, w)
            box = (x-a-2, min(y, y+factor*(a+8))-2, x+a+2, max(y, y+factor*(a+8))+2)
        else:
            # Centro circular a menudo atravesado por la canalización.
            a = r(7, 12)
            h = r(22, 34)
            slant = r(0, 8)
            ring(x, y, a, ink, w)
            tip = x + slant
            line([(x-a, y), (tip, y-h)], ink, w)
            variant = pick([1, 1, 2, 2, 3, 4])
            for t in range(variant if variant < 4 else 1):
                line([(tip-2*t, y-h+t*5), (tip+11-2*t, y-h+t*5)], ink, w)
            bottom = y+a
            if variant == 4:
                line([(tip, y-h), (x-8, y+h), (x-18, y+h)], ink, w)
                bottom = y+h
            box = (x-(20 if variant == 4 else a+2), y-h-2, tip+13, bottom+2)
        text(x+17, y-r(15, 34), pick(["a", "b", "c", "gh", "d", "e", "k"]))
        l, t, right, b = box
        labels.append((k, (l+right)/2/N, (t+b)/2/N, (right-l)/N, (b-t)/N))
    image = image.resize((N, N), Image.Resampling.LANCZOS)
    if index % 4 == 1:
        image = image.filter(ImageFilter.GaussianBlur(.65))
    return image.convert("RGB"), labels


def check(data):
    seen = set()
    result = {}
    for split in ("train", "val"):
        counts = Counter()
        negative = 0
        files = sorted((data / "images" / split).glob("*.png"))
        for path in files:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen:
                raise ValueError("Imagen repetida")
            seen.add(digest)
            rows = (data / "labels" / split / (path.stem + ".txt")).read_text().splitlines()
            negative += not rows
            for row in rows:
                k, x, y, w, h = map(float, row.split())
                if not (k in (0, 1, 2) and w > 0 and h > 0 and w/2 <= x <= 1-w/2 and h/2 <= y <= 1-h/2):
                    raise ValueError(path.name)
                counts[int(k)] += 1
        result[split] = dict(images=len(files), negatives=negative, counts=dict(sorted(counts.items())))
    return result


def build(poc, data):
    old = poc / "yolo-mejora/dataset"
    data.mkdir(parents=True, exist_ok=False)
    for kind, suffix in (("images", ".png"), ("labels", ".txt")):
        for split in ("train", "val"):
            (data / kind / split).mkdir(parents=True)
        sources = sorted((old / kind / "train").glob("*" + suffix))
        if len(sources) != 420:
            raise ValueError("Se requieren las 420 escenas y sus etiquetas originales")
        for path in sources:
            shutil.copyfile(path, data / kind / "train" / path.name)
    for index in range(270):
        split = "train" if index < 240 else "val"
        key = f"lab6-{index:03d}"
        image, labels = scene(index)
        image.save(data / "images" / split / (key + ".png"))
        text = "".join(f"{k} {x} {y} {w} {h}\n" for k, x, y, w, h in labels)
        (data / "labels" / split / (key + ".txt")).write_text(text)
        if index in (0, 1, 12, 46, 175, 251):
            draw = ImageDraw.Draw(image)
            for k, x, y, w, h in labels:
                draw.rectangle(((x-w/2)*N, (y-h/2)*N, (x+w/2)*N, (y+h/2)*N), outline=COLORS[k], width=2)
            image.save(data / (key + ".png"))
    stats = check(data)
    (data / "summary.json").write_text(json.dumps(stats, indent=2))
    (data / "data.yaml").write_text(
        f"path: {data.resolve().as_posix()}\ntrain: images/train\nval: images/val\n"
        "names: [luminaria, enchufe, interruptor]\n", encoding="utf8")
    print(stats)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
