"""T18 · Inferencia del combinado aislada de la aplicación."""
from itertools import product
import unittest
from unittest.mock import patch

from tools.ml6.combined_eval import CUTS, RAW, BASELINES
from tools.ml6.fusion import collect, filter_profile
from tools.ml6.fusion_eval import aggregate, counts
from tools.ml6.inference import DEFAULT, GEOMETRIES, MODELS


class CombinedTests(unittest.TestCase):
    def test_original_y_barrido_acotado(self):
        self.assertEqual(RAW, ("combinado", "original", DEFAULT))
        self.assertEqual(BASELINES["publicado"], ("publicado", "original", DEFAULT))
        self.assertNotIn("combinado", MODELS)
        self.assertIn(DEFAULT, list(product(*CUTS)))
        self.assertEqual(len(list(product(*CUTS))), 36)

    def test_dos_escalas_misma_red_y_supresion_en_original(self):
        first = dict(type="luminaria", bbox=[100, 120, 122, 162], x=111, y=141,
                     confidence=.81, owned=True)
        second = dict(first, bbox=[102, 120, 124, 162], x=113, confidence=.86)
        edge = dict(first, owned=False, confidence=.98)
        with patch("tools.ml6.fusion.model_for") as load, patch(
                "tools.ml6.fusion.proposals", side_effect=[([first, edge], .2), ([second], .1)]) as run:
            boxes, seconds = collect("plano.png", "combinado-multi", "segmento_512", {})
        load.assert_called_once_with("combinado")
        self.assertEqual(run.call_args_list[0].args[2], GEOMETRIES["segmento_512"])
        self.assertEqual(run.call_args_list[1].args[2].tile, 1280)
        self.assertAlmostEqual(seconds, .3)
        pred = filter_profile(boxes, "combinado-multi", DEFAULT)
        self.assertEqual(pred, [second])
        self.assertIs(pred[0], second)

    def test_por_clase_evita_duplicar_pasada_y_filtra_antes_de_nms(self):
        def box(category, x):
            return dict(type=category, x=x, y=20, confidence=.8,
                        bbox=[x-5, 15, x+5, 25], owned=True)
        light = box("luminaria", 12)
        switch = box("interruptor", 40)
        socket = box("enchufe", 72)
        results = [([light, box("enchufe", 40)], .2), ([], .1),
                   ([switch, socket, box("luminaria", 72)], .3)]
        with patch("tools.ml6.fusion.model_for") as load, patch(
                "tools.ml6.fusion.proposals", side_effect=results) as run:
            boxes, seconds = collect("plano.png", "combinado-clase", "segmento_512", {})
        load.assert_called_once_with("combinado")
        self.assertEqual(run.call_count, 3)
        self.assertAlmostEqual(seconds, .6)
        self.assertEqual(boxes, [light, socket, switch])

    def test_agregado_con_clase_ausente_y_alarma_en_negativo(self):
        gt = dict(type="enchufe", x=1, y=3, radius=1)
        per, all85 = aggregate([counts([gt], [gt]), counts([], [dict(gt, type="interruptor")])])
        self.assertEqual(per[2]["fp"], 1)
        self.assertAlmostEqual(all85["f1"], 2/3)
        self.assertEqual(all85["macro"], 1.)

    def test_perfiles_locales_coinciden_con_evaluacion(self):
        from tools.ml6.combined_eval import OUT
        from tools.ml6.compare import PRESETS
        import json

        if not (OUT/"perfiles.json").exists():
            self.skipTest("Se requieren resultados privados del combinado")
        presets = {json.dumps(config) for config in PRESETS.values()}
        profiles = json.loads((OUT/"perfiles.json").read_text())
        self.assertEqual(len(profiles), 13)
        for name, config in profiles.items():
            with self.subTest(profile=name):
                self.assertIn(json.dumps(config), presets)

    def test_metricas_desde_predicciones_guardadas(self):
        from tools.ml6.combined_eval import OUT
        from tools.ml6.context_report import read
        from tools.ml6.fusion_eval import PROJECT
        import json

        if not (OUT/"metricas.csv").exists():
            self.skipTest("Se requieren predicciones privadas del combinado")
        totals = {(r["profile"], r["name"]): r for r in read(OUT/"metricas.csv")
                  if r["level"] == "grupo" and r["category"] == "global"}
        for (profile, group), expected in totals.items():
            with self.subTest(profile=profile, group=group):
                rows = []
                for name, project in PROJECT.items():
                    historical = project in ("Casa C", "Campo Lindo")
                    if group != "total85" and historical != (group == "historico"):
                        continue
                    sample = json.loads((OUT/profile/(name+".json")).read_text())
                    rows.append(counts(sample["objects"], sample["pred"]))
                _, actual = aggregate(rows)
                self.assertEqual(actual["tp"]+actual["fn"],
                                 {"total85": 85, "historico": 49, "adicional": 36}[group])
                for key, value in actual.items():
                    self.assertAlmostEqual(value, float(expected[key]))
