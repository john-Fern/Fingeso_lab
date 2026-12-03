"""Integridad de referencias y evaluación; no exige perfección del modelo."""
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from generate_ml_fixtures import generate
from evaluate_ml_fixtures import metrics

class MLFixtureTests(unittest.TestCase):
    def test_five_cases_have_exact_ground_truth_and_readable_images(self):
        folder=ROOT/'tests/fixtures/ml';manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual([c['expected_total'] for c in manifest['cases']],[6,12,24,0,6])
        hashes=set()
        for case in manifest['cases']:
            p=folder/case['image'];r=json.loads((folder/case['reference']).read_text(encoding='utf-8'))
            digest=hashlib.sha256(p.read_bytes()).hexdigest();self.assertEqual(digest,r['image_sha256']);hashes.add(digest)
            with Image.open(p) as im:self.assertEqual(im.size,(r['width'],r['height']));im.verify()
            self.assertEqual(sum(r['expected_counts'].values()),len(r['symbols']))
            self.assertEqual(len({g['reference_id'] for g in r['symbols']}),len(r['symbols']))
            for g in r['symbols']:
                a,b,c,d=g['bbox'];self.assertTrue(0<=a<c<=r['width'] and 0<=b<d<=r['height'])
                self.assertEqual((g['x'],g['y']),((a+c)/2,(b+d)/2))
        self.assertEqual(len(hashes),5)

    def test_generator_is_reproducible_without_external_assets(self):
        original=ROOT/'tests/fixtures/ml'
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp);generate(out)
            for file in original.iterdir():
                if file.suffix in ['.json','.png']:self.assertEqual(file.read_bytes(),(out/file.name).read_bytes(),file.name)

    def test_duplicate_and_wrong_class_are_not_counted_as_extra_true_positives(self):
        truth=[{'reference_id':'GT01','type':'luminaria','bbox':[10,10,30,30]},
               {'reference_id':'GT02','type':'enchufe','bbox':[50,50,70,70]}]
        preds=[{'type':'luminaria','bbox':[10,10,30,30],'confidence':.9},
               {'type':'luminaria','bbox':[10,10,30,30],'confidence':.8},
               {'type':'interruptor','bbox':[50,50,70,70],'confidence':.9}]
        m,total,matches=metrics(preds,truth)
        self.assertEqual((total['tp'],total['fp'],total['fn']),(1,2,1))
        self.assertEqual(len(matches),1)
        _,empty,_=metrics([],[]);self.assertIsNone(empty['f1'])

    def test_saved_results_match_ground_truth_contract_and_summary(self):
        # Verifica la entrega sin generar planos ni volver a ejecutar YOLO.
        fixtures=ROOT/'tests/fixtures/ml';results=ROOT/'docs/p3-02/results'
        manifest=json.loads((fixtures/'manifest.json').read_text(encoding='utf-8'))
        summary=json.loads((results/'summary.json').read_text(encoding='utf-8'))
        for case in manifest['cases']:
            name=case['case']
            reference=json.loads((fixtures/case['reference']).read_text(encoding='utf-8'))
            saved=json.loads((results/f'{name}.json').read_text(encoding='utf-8'))
            contract=json.loads((results/f'{name}.contract.json').read_text(encoding='utf-8'))
            m,total,matches=metrics(saved['predictions'],reference['symbols'])
            self.assertEqual(m,saved['metrics']);self.assertEqual(total,saved['total']);self.assertEqual(matches,saved['matches'])
            self.assertEqual(contract,[{k:p[k] for k in ['type','x','y']} for p in saved['predictions']])
            self.assertEqual(saved['image_sha256'],reference['image_sha256'])
            summary_plan=next(p for p in summary['plans'] if p['case']==name)
            self.assertEqual(summary_plan['total'],total)
            self.assertEqual(summary_plan['metrics'],m)

if __name__=='__main__':unittest.main()
