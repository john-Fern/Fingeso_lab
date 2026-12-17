"""T16/T17. Adaptadores opcionales de entrada. No forman parte del servicio web."""
from dataclasses import dataclass
import math
from pathlib import Path

MAX_BYTES = 32 * 1024**2
MAX_PIXELS = 16_000_000
MAX_SIDE = 10000


@dataclass(frozen=True)
class Raster:
    path: Path
    width: int
    height: int
    dpi: int
    sx: float
    sy: float
    tx: float
    ty: float

    def pixel(self, x, y):
        return x*self.sx+self.tx, y*self.sy+self.ty

    def source(self, x, y):
        return (x-self.tx)/self.sx, (y-self.ty)/self.sy


def _validate(path, target, ext, dpi):
    if path.suffix.lower() != ext or not path.is_file() or not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("Entrada vacía, incorrecta o mayor de 32 MiB")
    if target.suffix.lower() != ".png" or target.exists():
        raise ValueError("El destino debe ser un PNG nuevo")
    if type(dpi) is not int or not 72 <= dpi <= 600:
        raise ValueError("DPI entero fuera de 72 a 600")


def _budget(width, height):
    if not (0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE and width*height <= MAX_PIXELS):
        raise ValueError("Reduzca DPI o el área del plano")


def _box(roi):
    x0, y0, x1, y1 = roi
    if not all(map(math.isfinite, roi)) or x0 >= x1 or y0 >= y1:
        raise ValueError("Región inválida")
    return x0, y0, x1, y1


def _store(target, pix, dpi, sx, sy, tx, ty):
    _budget(pix.width, pix.height)
    data = pix.tobytes("png")
    with target.open("xb") as file:
        file.write(data)
    return Raster(target, pix.width, pix.height, dpi, sx, sy, tx, ty)


def render_pdf(path, target, *, page=1, roi=None, dpi=300):
    """Página desde 1. ROI en puntos del PDF ya rotado, esquina superior izquierda."""
    import pymupdf as pdf

    path, target = Path(path), Path(target)
    _validate(path, target, ".pdf", dpi)
    try:
        doc = pdf.open(path)
    except (RuntimeError, pdf.FileDataError) as exc:
        raise ValueError("PDF ilegible") from exc
    with doc:
        if not doc.is_pdf or doc.needs_pass or type(page) is not int or not 1 <= page <= len(doc):
            raise ValueError("PDF protegido o página inválida")
        sheet = doc[page-1]
        clip = sheet.rect if roi is None else pdf.Rect(_box(roi))
        if not sheet.rect.contains(clip):
            raise ValueError("Región fuera de página")
        s = dpi / 72
        bounds = (clip * pdf.Matrix(s, s)).irect
        _budget(bounds.width, bounds.height)
        if any(info[2]*info[3] > 40_000_000 for info in sheet.get_images(full=True)):
            raise ValueError("Imagen interna demasiado grande")
        pix = sheet.get_pixmap(dpi=dpi, clip=clip, colorspace=pdf.csRGB, alpha=False, annots=False)
        return _store(target, pix, dpi, s, s, -pix.x, -pix.y)


def render_dxf(path, target, *, scale, roi=None, layers=None, dpi=300, mm_per_unit=None):
    """Espacio modelo 2D. ROI en unidades de dibujo, Y hacia arriba. Escala 1:scale."""
    import pymupdf as _pdf  # Verificar la dependencia opcional antes de cargar el adaptador.
    import ezdxf
    from ezdxf import units
    from ezdxf.addons.drawing import Frontend, RenderContext, config, layout, pymupdf
    from ezdxf.math import BoundingBox2d

    path, target = Path(path), Path(target)
    _validate(path, target, ".dxf", dpi)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Escala inválida")
    try:
        doc = ezdxf.readfile(path)
    except (ezdxf.DXFError, UnicodeError, OSError) as exc:
        raise ValueError("DXF ilegible") from exc
    if mm_per_unit is None:
        if not doc.units:
            raise ValueError("Especifique mm_per_unit si faltan unidades")
        mm_per_unit = units.conversion_factor(doc.units, units.MM)
    if not math.isfinite(mm_per_unit) or mm_per_unit <= 0:
        raise ValueError("Unidades inválidas")
    allowed = {layer.dxf.name for layer in doc.layers if layer.is_on() and not layer.is_frozen()}
    if layers is not None:
        allowed.intersection_update(layers)
    if not allowed or len(doc.entitydb) > 100_000:
        raise ValueError("Sin capas visibles o dibujo demasiado complejo")
    for entity in doc.entitydb.values():
        if entity.dxftype() in {"IMAGE", "PDFUNDERLAY", "DWFUNDERLAY", "DGNUNDERLAY"}:
            raise ValueError("No se admiten referencias externas")
        if entity.dxftype() == "INSERT":
            if entity.mcount > 10000:
                raise ValueError("Matriz de inserciones excesiva")
            block = doc.blocks.get(entity.dxf.name)
            if block is None or block.block.is_xref:
                raise ValueError("Referencia ausente o externa")
    backend = pymupdf.PyMuPdfBackend()
    style = config.Configuration(background_policy=config.BackgroundPolicy.WHITE,
                                 color_policy=config.ColorPolicy.BLACK)
    Frontend(RenderContext(doc), backend, config=style).draw_layout(
        doc.modelspace(), filter_func=lambda e: e.dxf.layer in allowed)
    bounds = backend.player().bbox()
    if not bounds.has_data:
        raise ValueError("No hay geometría visible")
    if roi is not None:
        x0, y0, x1, y1 = _box(roi)
        bounds = BoundingBox2d([(x0, y0), (x1, y1)])
    else:
        bounds.grow(max(bounds.size.x, bounds.size.y)*.02)
    mm = mm_per_unit / scale
    w, h = bounds.size.x*mm, bounds.size.y*mm
    if min(w, h) < 1:
        raise ValueError("Extensión insuficiente para representar el dibujo")
    _budget(math.ceil(w*dpi/25.4), math.ceil(h*dpi/25.4))
    settings = layout.Settings(fit_page=False, scale=mm, output_layers=False)
    transform = layout.Layout(bounds, flip_y=True)
    page = transform.get_final_page(layout.Page(w, h), settings)
    settings.output_coordinate_space = pymupdf.get_coordinate_output_space(page)
    matrix = transform.get_placement_matrix(page, settings)
    origin = matrix.transform((0, 0, 0))
    unit = matrix.transform_direction((1, 1, 0))
    replay = backend.get_replay(page, settings=settings, render_box=bounds)
    try:
        pix = replay.get_pixmap(dpi=dpi)
        if pix.is_unicolor:
            raise ValueError("Región sin trazos visibles")
        s = dpi/72
        return _store(target, pix, dpi, unit.x*s, unit.y*s, origin.x*s-pix.x, origin.y*s-pix.y)
    finally:
        replay.doc.close()
