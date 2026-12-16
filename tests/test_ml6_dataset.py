"""T18 · RF-04/05. Generación determinista y aislamiento."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.ml6.dataset import check, scene


class DatasetTests(unittest.TestCase):
    def test_reproducible_balanceado_y_negativo(self):
        a, labels = scene(11)
        b, again = scene(11)
        self.assertEqual(sha256(a.tobytes()).digest(), sha256(b.tobytes()).digest())
        self.assertEqual(labels, again)
        self.assertEqual(sorted(p[0] for p in labels), [0]*3+[1]*3+[2]*3)
        self.assertEqual(scene(20)[1], [])

    def test_rechaza_fuga_entre_splits(self):
        with TemporaryDirectory() as folder:
            data = Path(folder)
            for split in ("train", "val"):
                for sub in ("images", "labels"):
                    (data/sub/split).mkdir(parents=True)
                scene(0)[0].save(data/"images"/split/"a.png")
                (data/"labels"/split/"a.txt").write_text("")
            with self.assertRaisesRegex(ValueError, "repetida"):
                check(data)
