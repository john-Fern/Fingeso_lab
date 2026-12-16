"""T18 · RF-04, RF-05, RNF-02."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.ml6.evaluate import match, metrics, score, verify


def obj(x, k="interruptor"):
    return dict(x=x, y=0, type=k, radius=5)


class EvaluationTests(unittest.TestCase):
    def test_reasignacion_para_cardinalidad_maxima(self):
        self.assertEqual(match([obj(0), obj(6)], [obj(2), obj(-4)]), {0: 1, 1: 0})

    def test_limite_duplicado_y_error_de_tipo(self):
        gt, pred = [obj(0), obj(20)], [obj(5), obj(0), obj(20, "enchufe")]
        pairs = match(gt, pred)
        self.assertEqual(score(gt, pred, pairs, "interruptor"), metrics(1, 1, 1))
        self.assertEqual(score(gt, pred, pairs, "enchufe"), metrics(0, 1, 0))
        self.assertEqual(match([obj(0)], [obj(5.01)]), {})

    def test_vacio(self):
        self.assertIsNone(metrics(0, 0, 0)["f1"])
        self.assertEqual(metrics(0, 0, 1)["f1"], 0)

    def test_huella(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp)/"imagen"
            f.write_bytes(b"prueba")
            with self.assertRaises(ValueError):
                verify(f, "0"*64)
