"""T18 · RF-04/05 y RNF-01/02. Inferencia experimental aislada."""
from pathlib import Path
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

from PIL import Image
from p3_detector_ml.geometry import tiles
from tools.ml6.inference import GEOMETRIES, THRESHOLDS, select, segments, model_for, MODELS
from tools.ml6.review import mine
from tools.ml6.sweep import validation, measure


def box(k, confidence, owned=True):
    return dict(type=k, confidence=confidence, x=10, y=10, bbox=[5,5,15,15], owned=owned)


class InferenceTests(unittest.TestCase):
    def test_equivalencia_produccion(self):
        for shape in [(1200,1733), (640,640), (300,1100), (641,641)]:
            self.assertEqual(list(segments(*shape, GEOMETRIES["original"])), list(tiles(*shape)))

    def test_region_unica(self):
        for g in GEOMETRIES.values():
            parts = list(segments(1599,1100,g))
            for x in {0,1598.99,*(p.owner[0] for p in parts)}:
                for y in {0,1099.99,*(p.owner[1] for p in parts)}:
                    self.assertEqual(sum(p.owns(x,y) for p in parts), 1)

    def test_cortes(self):
        for t in THRESHOLDS:
            self.assertTrue(select([box("luminaria",t)], (t,.25,.25)))
            self.assertFalse(select([box("luminaria",t-.001)], (t,.25,.25)))
        for cuts in [(.2,.5,.5), (.9,), (.9,1.1,.25)]:
            with self.assertRaises(ValueError):
                select([],cuts)

    def test_duplicados(self):
        a, b, c = box("luminaria",.8,False), box("enchufe",.55), box("interruptor",.32)
        self.assertEqual(select([a,b,c]), [b])
        self.assertEqual(select([a,b,c],mode="solo_nms"), [a])
        self.assertEqual(select([a,b,c],mode="solo_region"), [b,c])
        self.assertEqual(select([a,b,c],mode="ninguna"), [a,b,c])
        self.assertEqual(select([a,b,c],(.35,.60,.30)), [c])

    def test_reserva_fuera_del_barrido(self):
        with patch("tools.ml6.sweep.verify"), patch("tools.ml6.sweep.Path.read_text",
                return_value='[{"name":"iluminacion-p1","project":"Casa C","split":"externo"}]'):
            with self.assertRaises(ValueError):
                list(validation(Path(".")))

    def test_no_cargar_pesos_alterados(self):
        for name in MODELS:
            with patch("tools.ml6.inference.verify",side_effect=ValueError), \
                    patch("tools.ml6.inference._create_model") as loader:
                with self.assertRaises(ValueError):
                    model_for(name)
                loader.assert_not_called()

    def test_metricas_tres_clases(self):
        truth = [dict(type=k,x=10,y=10,radius=5) for k in ("luminaria","enchufe","interruptor")]
        p = [box("luminaria",.7), box("luminaria",.65), box("enchufe",.5)]
        row = measure([dict(boxes=p, gt=truth, seconds=1)], (.6,.5,.35), "ninguna")
        self.assertEqual((row["tp"],row["fp"],row["fn"]), (2,1,1))
        self.assertAlmostEqual(row["macro"], (2/3+1+0)/3)
        self.assertAlmostEqual(row["f1"],2/3)
        self.assertGreaterEqual(row["seconds"],1)

    def test_recorte_con_vecino_en_cuarentena(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"plano.png"
            Image.new("RGB",(120,120)).save(path)
            rows = []
            mine(path,"sector","produccion",[box("luminaria",.6)],
                 [dict(type="enchufe",x=95,y=15,radius=6)],{},Path(tmp),rows)
            self.assertEqual(rows[0]["references_nearby"],1)
            self.assertEqual(rows[0]["status"],"pendiente_revision")
            self.assertFalse(list(Path(tmp).glob("*.txt")))
