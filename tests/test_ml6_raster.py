"""T16/T17 · Extensión RF-01–05, RNF-01/02. Solo adaptadores de entrada."""
from pathlib import Path

import pytest
from PIL import Image

from tools.ml6.raster import render_pdf, render_dxf

pdf = pytest.importorskip("pymupdf")
ezdxf = pytest.importorskip("ezdxf")


def black(result, point):
    x, y = result.pixel(*point)
    assert result.source(x, y) == pytest.approx(point)
    with Image.open(result.path) as im:
        assert im.size == (result.width, result.height)
        assert im.convert("L").crop((x-2, y-2, x+3, y+3)).getextrema()[0] < 100


def test_pdf_pagina_girada_y_region(tmp_path):
    path = tmp_path/"p.pdf"
    with pdf.open() as doc:
        doc.new_page()
        p = doc.new_page(width=200, height=100)
        p.draw_circle((70, 40), 4, fill=(0,0,0))
        p.set_rotation(90)
        doc.save(path)
    result = render_pdf(path, tmp_path/"p.png", page=2, dpi=144, roi=(20, 30, 90, 160))
    assert (result.width, result.height) == (140, 260)
    black(result, (60, 70))
    with pytest.raises(ValueError):
        render_pdf(path, result.path, page=1)


def test_pdf_escaneo_y_detector(tmp_path):
    from p3_detector_ml import detect
    path = tmp_path/"p.pdf"
    with pdf.open() as doc:
        page = doc.new_page(width=640, height=480)
        page.insert_image(page.rect, filename="tests/fixtures/ml/01_sencillo.png")
        doc.save(path)
    result = render_pdf(path, tmp_path/"p.png", dpi=72)
    found = detect(result.path)
    assert sorted(obj["type"] for obj in found) == ["enchufe"]*2 + ["interruptor"]*2 + ["luminaria"]*2
    assert all(set(obj) == {"type", "x", "y"} for obj in found)


@pytest.mark.parametrize("args", [{"page":0}, {"page":2}, {"dpi":601}, {"roi":(-1,0,40,30)},
                                  {"roi":(12,10,10,12)}, {"dpi":300}])
def test_pdf_limites(tmp_path, args):
    path = tmp_path/"p.pdf"
    with pdf.open() as doc:
        doc.new_page(width=2000, height=2000)
        doc.save(path)
    with pytest.raises(ValueError):
        render_pdf(path, tmp_path/"p.png", **args)
    assert not (tmp_path/"p.png").exists()


def test_pdf_protegido(tmp_path):
    with pdf.open() as doc:
        doc.new_page()
        doc.save(tmp_path/"p.pdf", encryption=pdf.PDF_ENCRYPT_AES_256, owner_pw="owner-test", user_pw="fixture")
    with pytest.raises(ValueError):
        render_pdf(tmp_path/"p.pdf", tmp_path/"p.png")


def drawing(tmp_path):
    doc = ezdxf.new(units=ezdxf.units.MM)
    doc.layers.add("lineas")
    doc.layers.add("oculta").off()
    m = doc.modelspace()
    m.add_line((0, 90), (90, 90), dxfattribs={"layer":"oculta"})
    # El nombre del bloque no codifica una categoría. Solo se dibuja su geometría.
    doc.blocks.new("A1").add_circle((0, 0), 10)
    m.add_blockref("A1", (40, 20), dxfattribs={"layer":"lineas"})
    m.add_line((0, 50), (80, 50), dxfattribs={"layer":"lineas"})
    path = tmp_path/"p.dxf"
    doc.saveas(path)
    return path


def test_dxf_capas_escala_y_eje_y(tmp_path):
    path = drawing(tmp_path)
    r = render_dxf(path, tmp_path/"p.png", scale=1, dpi=144, roi=(0,0,100,100), layers=["lineas","oculta"])
    assert abs(r.width - 567) <= 2
    black(r, (40,50))
    black(r, (30,20))
    assert r.sy < 0
    with Image.open(r.path) as im:
        assert im.getpixel(tuple(map(round, r.pixel(30,90)))) == (255,255,255)
    auto = render_dxf(path, tmp_path/"auto.png", scale=1)
    black(auto, (40,50))


@pytest.mark.parametrize("case", ["vacio", "unidades", "referencia", "exceso", "capas"])
def test_dxf_rechazos(tmp_path, case):
    path = tmp_path/"p.dxf"
    doc = ezdxf.new(units=ezdxf.units.MM)
    if case != "vacio":
        doc.modelspace().add_line((0,0),(60,60))
    if case == "unidades":
        doc.units = 0
    if case == "referencia":
        doc.modelspace().add_blockref("ausente",(0,0))
    doc.saveas(path)
    with pytest.raises(ValueError):
        render_dxf(path, tmp_path/"p.png", scale=.001 if case=="exceso" else 1,
                   layers=[] if case=="capas" else None)


def test_dxf_unidades_explicitas_y_contrato(tmp_path):
    from p3_detector_ml import detect
    doc = ezdxf.new()
    doc.units = 0
    doc.modelspace().add_circle((2, 2), .6)
    path = tmp_path/"ejemplo.dxf"
    doc.saveas(path)
    result = render_dxf(path, tmp_path/"planta.png", roi=(1,1,4,4),
                        scale=100, mm_per_unit=1000, dpi=300)
    black(result, (2.6, 2))
    found = detect(result.path)
    assert isinstance(found, list)
    assert all(set(obj) == {"type", "x", "y"} for obj in found)


def test_dxf_exceso_inserciones(tmp_path):
    doc = ezdxf.new(units=ezdxf.units.MM)
    doc.blocks.new("A").add_circle((0,0), 1)
    ref = doc.modelspace().add_blockref("A", (0,0))
    ref.grid((101, 101), (2, 2))
    path = tmp_path/"grande.dxf"
    doc.saveas(path)
    with pytest.raises(ValueError, match="excesiva"):
        render_dxf(path, tmp_path/"grande.png", scale=1)
