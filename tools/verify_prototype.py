"""Regresión CPU contra salidas YA guardadas; no ejecuta código experimental."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
import torch
from p3_detector_ml import DetectorML, as_contract

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--images',type=Path,required=True)
    ap.add_argument('--reference',type=Path,required=True)
    ap.add_argument('--prototype',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();torch.set_num_threads(4)
    reference=json.loads(args.reference.read_text(encoding='utf-8'));prototype=json.loads(args.prototype.read_text(encoding='utf-8'))
    detector=DetectorML();rows=[];model_id=None
    for plan in prototype['plans']:
        if plan['floor']!=1:continue
        name=plan['name'];source=args.images/f'{name}-300dpi.png';p=reference['plans'][name]
        start=time.perf_counter();actual=detector.detectar(source);elapsed=time.perf_counter()-start
        if model_id is None:model_id=id(detector._model)
        assert model_id==id(detector._model),'model reloaded'
        assert len(actual)==len(plan['predictions']),(name,len(actual),len(plan['predictions']))
        unmatched=actual.copy();max_box_error=0.;max_score_error=0.
        for expected in plan['predictions']:
            o100=p['render_origins']['100'];o300=p['render_origins']['300'];b=expected['box']
            target=[(b[0]+o100[0])*3-o300[0],(b[1]+o100[1])*3-o300[1],(b[2]+o100[0])*3-o300[0],(b[3]+o100[1])*3-o300[1]]
            candidates=[r for r in unmatched if r['type']==expected['category']]
            assert candidates,(name,expected['category'])
            nearest=min(candidates,key=lambda r:sum(abs(x-y) for x,y in zip(r['bbox'],target)))
            error=max(abs(x-y) for x,y in zip(nearest['bbox'],target));score_error=abs(nearest['confidence']-expected['score'])
            assert error<.1,(name,error);assert score_error<.002,(name,score_error)
            max_box_error=max(max_box_error,error);max_score_error=max(max_score_error,score_error);unmatched.remove(nearest)
        assert detector.detectar(source)==actual,'CPU results not repeatable'
        assert all(set(d)=={'type','x','y'} for d in as_contract(actual))
        rows.append({'image':source.name,'image_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'counts':dict(Counter(d['type'] for d in actual)),
                     'detections':actual,'max_bbox_error_pixels':max_box_error,'max_confidence_error':max_score_error,'seconds_including_first_load_if_applicable':elapsed})
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder);blank=path/'blank.png';Image.new('RGB',(640,640),'white').save(blank)
        assert detector.detectar(blank)==[],'blank image generated predictions'
        Image.open(args.images/'enchufes-p1-300dpi.png').save(path/'plan.jpg',quality=95)
        jpeg=detector.detectar(path/'plan.jpg');assert {d['type'] for d in jpeg}=={'luminaria','enchufe','interruptor'}
    assert {d['type'] for row in rows for d in row['detections']}=={'luminaria','enchufe','interruptor'}
    report={'torch':torch.__version__,'cuda_available':torch.cuda.is_available(),'device':'cpu','cpu_threads':4,
            'weights_sha256':hashlib.sha256(detector.weights.read_bytes()).hexdigest(),'prototype_sha256':hashlib.sha256(args.prototype.read_bytes()).hexdigest(),
            'same_model_instance':True,'repeatable':True,'blank_image_empty':True,'jpeg_counts':dict(Counter(d['type'] for d in jpeg)),'plans':rows}
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='plans'},indent=2))
    print([(p['image'],p['counts'],p['max_bbox_error_pixels']) for p in rows])

if __name__=='__main__':main()
