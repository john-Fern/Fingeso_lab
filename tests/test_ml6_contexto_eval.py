"""T18 · Métricas de contexto, integridad y límites de los reintentos."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, call

from tools.ml6.context_eval import summarize, PROFILES
from tools.ml6.evaluate import metrics
from tools.ml6.inference import CATEGORIES, DEFAULT, model_for
from tools.ml6.train_context import main


class EvaluationContextTests(TestCase):
    def test_tres_clases_y_agregacion(self):
        scores=[[metrics(2,0,0)],[metrics(1,0,1)],[metrics(0,2,1)]]
        result=summarize("A","control",dict(zip(CATEGORIES,scores)))[-1]
        self.assertEqual((result["tp"],result["fp"],result["fn"]),(3,2,2))
        self.assertAlmostEqual(result["macro"],(1+2/3)/3)
        self.assertAlmostEqual(result["f1"],.6)

    def test_control_sin_componentes(self):
        result=summarize("B","vacio",{k:[metrics(0,0,0)] for k in CATEGORIES})[-1]
        self.assertIsNone(result["macro"])
        self.assertIsNone(result["f1"])
        self.assertEqual(result["fp"],0)

    def test_sin_referencia_no_promediar_clase_ausente(self):
        scores=[[metrics(1,0,0)],[metrics(1,0,0)],[metrics(0,2,0)]]
        result=summarize("A","control",dict(zip(CATEGORIES,scores)))[-1]
        self.assertIsNone(result["macro"])
        self.assertAlmostEqual(result["f1"],2/3)

    def test_misma_geometria_y_cortes(self):
        for profile in ("publicado","anterior","A","B"):
            self.assertEqual(PROFILES[profile][1:],("original",DEFAULT))
        self.assertEqual(PROFILES["ajustado"][1:],("segmento_768",(.6,.5,.35)))

    def test_no_acepta_pesos_por_ruta(self):
        with self.assertRaises(KeyError):
            model_for("otro.pt")

    def test_reduce_batch_tras_agotar_memoria(self):
        # Solo prueba el controlador de reintentos, sin construir una red ni entrenar.
        with TemporaryDirectory() as tmp, patch.dict(os.environ), \
                patch("tools.ml6.train_context.BASE",Path(tmp)), \
                patch("tools.ml6.train_context.os.chdir"), \
                patch("torch.cuda.is_available",return_value=True), \
                patch("torch.cuda.empty_cache"), \
                patch("tools.ml6.train_context.run",side_effect=[RuntimeError("CUDA out of memory"),None]) as run:
            main("pilot")
            self.assertEqual(run.call_args_list,[call("pilot",4),call("pilot",2)])

    def test_no_reintenta_otros_errores(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ), \
                patch("tools.ml6.train_context.BASE",Path(tmp)), \
                patch("tools.ml6.train_context.os.chdir"), \
                patch("torch.cuda.is_available",return_value=True), \
                patch("tools.ml6.train_context.run",side_effect=RuntimeError("lectura")) as run:
            with self.assertRaisesRegex(RuntimeError,"lectura"):
                main("pilot")
            run.assert_called_once_with("pilot",4)
