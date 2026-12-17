"""T18 · RF-04, RF-05, RF-06 y RNF-01. El perfil es optativo y local."""
from unittest.mock import patch

import pytest

from p3_detector_ml import detect as publicado
from p3_detector_ml.errors import ModeloNoDisponibleError, PlanoIlegibleError
from tools.ml6 import detector_entrega as candidato
from tools.ml6.inference import COMBINED_WEIGHTS, MODELS, ROOT


def test_fallo_de_pesos_no_sustituye_detector():
    with patch.object(candidato, "_MODELS", {}), patch.object(
            candidato, "model_for", side_effect=ValueError("sha")):
        with pytest.raises(ModeloNoDisponibleError):
            candidato.detect("ejemplo.png")
    assert publicado is not candidato.detect


def test_contrato_carga_unica_y_centro_original():
    sample = dict(type="enchufe", x=1812.5, y=12.75, bbox=[1800, 0, 1825, 25.5],
                  owned=True, confidence=.50)
    with patch.object(candidato, "_MODELS", {}), patch.object(candidato, "model_for") as load, \
            patch.object(candidato, "collect", return_value=([sample], .1)) as collect:
        for _ in range(2):
            assert candidato.detect("a.png") == [dict(type="enchufe", x=1812.5, y=12.75)]
        assert load.call_count == 2
        assert collect.call_args.args[1:3] == ("especialistas-LI", "segmento_512")


def test_integracion_local_con_candidato_y_respaldo():
    if not all(p.exists() for p, _ in (COMBINED_WEIGHTS["combinado"], MODELS["last"])):
        pytest.skip("Requiere los dos pesos privados verificados")
    plano = ROOT/"tests/fixtures/ml/01_sencillo.png"
    from tools.ml6.fusion import collect, filter_profile
    from PIL import Image
    with Image.open(plano) as im:
        w, h = im.size
    before = publicado(plano)
    actual = candidato.detect(plano)
    boxes, _ = collect(plano, "especialistas-LI", "segmento_512", {})
    expected = filter_profile(boxes, "especialistas-LI", (.35, .50, .60))
    assert actual and actual == [{k: r[k] for k in ("type", "x", "y")} for r in expected]
    assert all(0 <= r["x"] < w and 0 <= r["y"] < h for r in actual)
    with pytest.raises(PlanoIlegibleError):
        candidato.detect("inexistente.png")
    assert publicado(plano) == before and len(before) == 6
