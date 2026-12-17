"""T18 · Controles del comparador local y reserva del conjunto final."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import hashlib

from tools.ml6.compare import AVAILABLE, Engine, PRESETS, pairing
from tools.ml6.inference import GEOMETRIES, THRESHOLDS


class ComparisonTests(TestCase):
    def test_perfiles_disponibles(self):
        for model, geometry, cuts in PRESETS.values():
            self.assertIn(model, AVAILABLE)
            self.assertIn(geometry, GEOMETRIES)
            self.assertTrue(all(cut in THRESHOLDS for cut in cuts))

    def test_reserva_rechazada_antes_de_inferencia(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/"copia.png"
            file.write_bytes(b"reserva")
            h = hashlib.sha256(file.read_bytes()).hexdigest()
            with patch("tools.ml6.compare.catalog", return_value=({}, {}, {h})):
                with self.assertRaisesRegex(ValueError, "reservada"):
                    Engine().run(file,"publicado","original")

    def test_correspondencia_por_tipo_de_referencia(self):
        pred = [dict(type="enchufe",x=10,y=10,bbox=[9,9,11,11],confidence=.6)]
        self.assertEqual(pairing([dict(type="enchufe",x=10,y=10,radius=3)],pred), {0:0})
        synthetic = [dict(type="enchufe",bbox=[0,0,20,20],reference_id="GT")]
        self.assertEqual(pairing(synthetic,pred), {})
        self.assertEqual(pairing(synthetic,[dict(synthetic[0],confidence=.6)]), {0:0})
        self.assertEqual(pairing([],pred), {})
