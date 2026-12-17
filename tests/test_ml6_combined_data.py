"""T18 · Controles previos al entrenamiento y descripción de escalas."""
import unittest

import numpy as np
import yaml

from tools.ml6.inference import ROOT
from tools.ml6.scale_study import measure
from tools.ml6.train_combined import similarities


class CombinedDataTests(unittest.TestCase):
    def test_receta_congelada(self):
        recipe = yaml.safe_load((ROOT/"tools/ml6/proximo.yaml").read_text())
        self.assertEqual([recipe[k] for k in ("epochs", "patience", "batch", "imgsz")],
                         [24, 5, 4, 640])
        self.assertTrue(recipe["pretrained"])
        self.assertFalse(recipe["exist_ok"])

    def test_similitud_detecta_rotacion_reflejo_y_contraste(self):
        rng = np.random.default_rng(12)
        a, b = rng.integers(0, 200, size=(2, 96, 96))
        variants = [np.rot90(a), np.fliplr(a)*.8+10, np.flipud(b)]
        scores = similarities([a, b], variants)
        np.testing.assert_array_equal(scores.argmax(axis=1), [0, 0, 1])
        np.testing.assert_allclose(scores.max(axis=1), 1., atol=1e-5)

    def test_contraste_y_carreras(self):
        im = np.full((20, 20), 225, np.uint8)
        im[7:9, :] = 45
        self.assertEqual(measure(im), (180., 2.))
        self.assertEqual(measure(im[:4]), (0., 0.))
