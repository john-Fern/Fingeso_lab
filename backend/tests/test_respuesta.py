"""P2-03 · Pruebas de count_components y armar_respuesta.

Los IDs coinciden con los casos PD-11 a PD-13, PA-24 y PA-25 de docs/lab5/plan-pruebas.md.
"""

import json
from pathlib import Path

import pytest

from app.detection.counter import count_components
from app.services.respuesta import armar_respuesta

RAIZ = Path(__file__).resolve().parents[2]
# Predicciones reales del modelo guardadas por P3-02 para los planos sintéticos.
PREDICCIONES = RAIZ / "docs/p3-02/results"


def predicciones(caso: str) -> list[dict]:
    return json.loads((PREDICCIONES / f"{caso}.contract.json").read_text(encoding="utf-8"))


def test_pd11_sin_detecciones_devuelve_las_tres_claves_en_cero():
    assert count_components([]) == {"luminaria": 0, "enchufe": 0, "interruptor": 0}


def test_pd12_cuenta_por_categoria():
    # 01_sencillo: 2 luminarias, 2 enchufes y 2 interruptores (CP-07 del informe).
    assert count_components(predicciones("01_sencillo")) == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
    # Si falta una categoría, igual aparece con 0.
    solo_luces = [{"type": "luminaria", "x": 1, "y": 1}] * 8
    assert count_components(solo_luces) == {"luminaria": 8, "enchufe": 0, "interruptor": 0}


def test_pd13_tipo_desconocido_es_error():
    with pytest.raises(ValueError):
        count_components([{"type": "mueble", "x": 0, "y": 0}])


def test_pa24_armar_respuesta_cumple_el_contrato():
    cubicacion = {"project_id": 7, "estado": "PENDIENTE_REVISION"}
    simbolos = [{"id": 10 + i, **d} for i, d in enumerate(predicciones("01_sencillo"))]

    respuesta = armar_respuesta(cubicacion, simbolos)

    # LAB6 · T05: el contrato suma version, reviewed_at y corrections, y en cada símbolo
    # origin, excluded y original_type. Las claves de LAB5 siguen iguales (D07).
    assert set(respuesta) == {"project_id", "status", "symbols", "counts", "total",
                              "version", "reviewed_at", "corrections"}
    assert respuesta["project_id"] == 7
    assert respuesta["status"] == "analyzed"
    assert [{k: s[k] for k in ("id", "type", "x", "y")} for s in respuesta["symbols"]] == simbolos
    assert all(set(s) == {"id", "type", "x", "y", "origin", "excluded", "original_type"}
               for s in respuesta["symbols"])
    assert all(s["origin"] == "auto" and s["excluded"] is False and s["original_type"] == s["type"]
               for s in respuesta["symbols"])
    assert respuesta["corrections"] == 0
    assert respuesta["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
    assert respuesta["total"] == 6 == sum(respuesta["counts"].values())

    vacia = armar_respuesta({"project_id": 8, "estado": "PENDIENTE_ANALISIS"}, [])
    assert vacia == {
        "project_id": 8,
        "status": "uploaded",
        "symbols": [],
        "counts": {"luminaria": 0, "enchufe": 0, "interruptor": 0},
        "total": 0,
        "version": 1,
        "reviewed_at": None,
        "corrections": 0,
    }


def test_pa25_repositorio_arma_la_respuesta_con_lo_guardado(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("Casa", "01_sencillo.png", "/tmp/a.png")
    repo.reemplazar_detecciones(project_id, predicciones("01_sencillo"))

    respuesta = nuevo_repositorio().armar_respuesta(project_id)  # otra sesión: lee la base

    assert respuesta["project_id"] == project_id
    assert respuesta["status"] == "analyzed"
    assert respuesta["total"] == 6
    assert [s["type"] for s in respuesta["symbols"]] == [d["type"] for d in predicciones("01_sencillo")]
    for guardado, original in zip(respuesta["symbols"], predicciones("01_sencillo"), strict=True):
        assert guardado["x"] == pytest.approx(original["x"])
        assert guardado["y"] == pytest.approx(original["y"])
