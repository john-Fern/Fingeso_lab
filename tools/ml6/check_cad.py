"""Control local de la proyección con segmentos rectos de dos muestras DXF externas."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image
from tools.ml6.raster import render_dxf


def check(source, scale, layer):
    import ezdxf
    doc = ezdxf.readfile(source)
    with TemporaryDirectory() as tmp:
        raster = render_dxf(source, Path(tmp)/"control.png", scale=scale, layers=[layer])
        with Image.open(raster.path) as image:
            gray = image.convert("L")
    tested = hits = 0
    for e in doc.modelspace():
        if e.dxf.layer != layer:
            continue
        if e.dxftype() == "LINE":
            points = [e.dxf.start, e.dxf.end]
        elif e.dxftype() == "LWPOLYLINE" and not e.has_arc:
            points = list(e.get_points("xy"))
        else:
            continue
        for a, b in zip(points, points[1:]):
            center = tuple((a[i]+b[i])/2 for i in range(2))
            x, y = raster.pixel(*center)
            if max(abs(t-u) for t,u in zip(center, raster.source(x,y))) > 1e-6:
                raise ValueError("Transformación inversa inconsistente")
            if not (2 <= x < gray.width-3 and 2 <= y < gray.height-3):
                raise ValueError("Punto fuera del área")
            x, y = round(x), round(y)
            hits += gray.crop((x-2,y-2,x+3,y+3)).getextrema()[0] < 240
            tested += 1
    if not tested or tested != hits:
        raise ValueError(f"{source.name} con {hits}/{tested} centros sobre trazos")
    return hits


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    print("Instalación", check(folder/"instalacion.dxf", 50, "ARCH_WAND"))
    print("Planta", check(folder/"floorplan.dxf", 6, "xref-Bishop-Overland-08$0$A-WALL"))
