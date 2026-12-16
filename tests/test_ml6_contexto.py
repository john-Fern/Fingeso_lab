"""T18 · RF-04/05. Integridad y separación de las escenas de contexto."""
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from tools.ml6.context import TRAIN, VAL, SIZES, glyph, scene, write


class ContextTests(TestCase):
    def test_formatos_por_fuente(self):
        training={v for group in TRAIN for v in group}
        validation={v for group in VAL for v in group}
        self.assertFalse(training & validation)
        for kind in training|validation:
            ink=glyph(kind,3)
            self.assertEqual(ink.min(),0)
            self.assertTrue(all(dim>5 for dim in ink.shape))
        with self.assertRaises(ValueError):
            glyph("desconocido",2)

    def test_semilla_y_resolucion(self):
        im,row=scene("train",1)
        other,meta=scene("train",1)
        self.assertEqual(row,meta)
        self.assertEqual(im.size,(640,640))
        self.assertEqual(im.tobytes(),other.tobytes())
        self.assertNotEqual(im.tobytes(),scene("val",1)[0].tobytes())

    def test_negativos_sin_funcion_de_simbolos(self):
        with patch("tools.ml6.context.glyph",side_effect=AssertionError):
            for split in SIZES:
                for i in (0,6,12,18):
                    im,row=scene(split,i)
                    self.assertTrue(row["negative"])
                    self.assertFalse(row["objects"])
                    self.assertGreater(np.std(im),1)

    def test_cajas_tras_rotacion(self):
        for split in SIZES:
            for i in range(1,18):
                im,row=scene(split,i)
                for obj in row["objects"]:
                    l,t,r,b=obj["bbox"]
                    self.assertTrue(0<=l<r<=640 and 0<=t<b<=640)
                    self.assertLess(im.crop((l,t,r,b)).getextrema()[0],180)
                    self.assertEqual(row["family"]=="galeria",split=="val")

    def test_etiquetas_yolo_y_fondos_dificiles(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for sub in ("images/train","labels/train","samples"):
                (root/sub).mkdir(parents=True)
            for i in [1,SIZES["train"]-1]:
                row=write(("train",i,root))
                labels=(root/"labels/train"/(row["key"]+".txt")).read_text().splitlines()
                self.assertEqual(len(labels),len(row["objects"]))
                self.assertEqual(row["negative"],i!=1)
                for obj,line in zip(row["objects"],labels):
                    _,x,y,w,h=map(float,line.split())
                    self.assertTrue(np.allclose(obj["bbox"],[(x-w/2)*640,(y-h/2)*640,
                                                             (x+w/2)*640,(y+h/2)*640]))
