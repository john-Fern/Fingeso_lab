"""T18 · Selección de clase, procedencia y supresión entre dos redes."""
import unittest
from unittest.mock import patch

from tools.ml6.fusion import BASE_CUTS, collect, filter_profile
from tools.ml6.inference import GEOMETRIES


def box(kind, conf, x=20., owned=True):
    return dict(type=kind,confidence=conf,x=x,y=40.,bbox=[x-6,34.,x+6,46.],owned=owned)


class FusionTests(unittest.TestCase):
    def test_especialistas_filtra_clases_antes_de_suprimir(self):
        e=box("enchufe",.88)
        l=box("luminaria",.79,100)
        boxes={"last":[e,box("luminaria",.98)],"contexto-A":[box("enchufe",.99,100),l]}
        self.assertEqual(filter_profile(boxes,"especialistas",BASE_CUTS),[e,l])

    def test_complemento_conserva_base_y_centros(self):
        base=box("enchufe",.51)
        extra=box("luminaria",.7,80.25)
        boxes={"last":[base,box("luminaria",.59,130)],
               "contexto-A":[box("luminaria",.99),extra,box("luminaria",.9,300,False)]}
        self.assertEqual(filter_profile(boxes,"complemento",(.70,.50,.35)),[base,extra])
        self.assertIs(filter_profile(boxes,"complemento",(.70,.50,.35))[1],extra)

    def test_dos_geometrias_y_reutilizacion(self):
        models={}
        with patch("tools.ml6.fusion.model_for",side_effect=["red1","red2"]) as load, \
                patch("tools.ml6.fusion.proposals",return_value=([],.1)) as run:
            for _ in range(2):
                boxes,sec=collect("cualquier.png","especialistas","original",models)
                self.assertEqual(boxes,{"last":[],"contexto-A":[]})
                self.assertAlmostEqual(sec,.2)
            self.assertEqual(load.call_count,2)
            self.assertEqual(run.call_args_list[0].args[2],GEOMETRIES["segmento_768"])
            self.assertEqual(run.call_args_list[1].args[2],GEOMETRIES["original"])
