"""Ejecuta P3-03 sin cambiarlo; referencia y salida del modelo siempre separadas."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw
from p3_detector_ml import DetectorML,as_contract
from p3_detector_ml.classifier import CATEGORIES
from p3_detector_ml.geometry import iou

COLORS={'luminaria':'#0b7892','enchufe':'#b45309','interruptor':'#8b28bd'}

def metrics(predictions,truth):
    all_matches=[];summary={}
    for category in CATEGORIES:
        pi=[i for i,p in enumerate(predictions) if p['type']==category]
        gi=[i for i,g in enumerate(truth) if g['type']==category]
        edges = {}
        for i in pi:
            overlaps = [(iou(predictions[i]['bbox'], truth[j]['bbox']), j) for j in gi]
            edges[i] = [j for overlap, j in sorted(overlaps, reverse=True) if overlap >= .30]
        assigned={}
        def augment(i,seen):
            for j in edges[i]:
                if j in seen:continue
                seen.add(j)
                if j not in assigned or augment(assigned[j],seen):assigned[j]=i;return True
            return False
        for i in sorted(pi,key=lambda i:-predictions[i]['confidence']):augment(i,set())
        tp=len(assigned);fp=len(pi)-tp;fn=len(gi)-tp
        summary[category]={'expected':len(gi),'detected':len(pi),'tp':tp,'fp':fp,'fn':fn,
           'precision':tp/len(pi) if pi else None,'recall':tp/len(gi) if gi else None,
           'f1':2*tp/(2*tp+fp+fn) if pi or gi else None}
        all_matches.extend({'prediction_index':i,'reference_id':truth[j]['reference_id'],'iou':iou(predictions[i]['bbox'],truth[j]['bbox'])} for j,i in assigned.items())
    total={k:sum(m[k] for m in summary.values()) for k in ['expected','detected','tp','fp','fn']}
    total.update({'precision':total['tp']/total['detected'] if total['detected'] else None,'recall':total['tp']/total['expected'] if total['expected'] else None,
                  'f1':2*total['tp']/(2*total['tp']+total['fp']+total['fn']) if total['detected'] or total['expected'] else None})
    return summary,total,all_matches

def annotate(image,reference,predictions,matches,total,destination):
    canvas=Image.new('RGB',(max(800,image.width),image.height+120),'#f3f6fa');canvas.paste(image,(0,50));d=ImageDraw.Draw(canvas)
    d.text((12,10),reference['case']+' | P3-03 CPU',fill='#172b42')
    matched_p={m['prediction_index'] for m in matches};matched_g={m['reference_id'] for m in matches}
    for g in reference['symbols']:
        if g['reference_id'] in matched_g:continue
        x1,y1,x2,y2=g['bbox'];y1+=50;y2+=50;c=COLORS[g['type']]
        for x in range(x1,x2,8):d.line((x,y1,min(x+4,x2),y1),fill=c,width=2);d.line((x,y2,min(x+4,x2),y2),fill=c,width=2)
        for y in range(y1,y2,8):d.line((x1,y,x1,min(y+4,y2)),fill=c,width=2);d.line((x2,y,x2,min(y+4,y2)),fill=c,width=2)
        d.text((x1,y2+2),g['reference_id']+' FN',fill=c)
    for i,p in enumerate(predictions):
        b=p['bbox'];box=[b[0],b[1]+50,b[2],b[3]+50];c=COLORS[p['type']]
        d.rectangle(box,outline=c,width=2);d.text((box[0],box[1]-13),f"D{i+1:02d} {'TP' if i in matched_p else 'FP'} {p['confidence']:.2f}",fill=c)
    d.text((12,image.height+62),f"Real {total['expected']} | detectado {total['detected']} | TP {total['tp']} | FP {total['fp']} | omisiones {total['fn']}",fill='#172b42')
    d.text((12,image.height+83),'Turquesa: luminaria | naranja: enchufe | morado: interruptor. Discontinua: FN.',fill='#172b42')
    canvas.save(destination)

def evaluate(fixtures,output):
    # Las métricas y sus pruebas no necesitan cargar PyTorch.
    import torch

    output.mkdir(parents=True,exist_ok=True);manifest=json.loads((fixtures/'manifest.json').read_text(encoding='utf-8'))
    torch.set_num_threads(4);detector=DetectorML();start=time.perf_counter()
    # Carga única y calentamiento explícitos; no se mezclan con tiempos por plano.
    detector.detectar(fixtures/'04_sin_componentes.png');startup=time.perf_counter()-start
    rows=[];plans=[]
    for case in manifest['cases']:
        path=fixtures/case['image'];ref=json.loads((fixtures/case['reference']).read_text(encoding='utf-8'))
        assert hashlib.sha256(path.read_bytes()).hexdigest()==ref['image_sha256']
        start=time.perf_counter();predictions=detector.detectar(path);seconds=time.perf_counter()-start
        m,total,matches=metrics(predictions,ref['symbols'])
        result={'case':case['case'],'image_sha256':ref['image_sha256'],'cpu_seconds':seconds,'expected_counts':ref['expected_counts'],
          'detected_counts':{c:sum(p['type']==c for p in predictions) for c in CATEGORIES},'metrics':m,'total':total,'predictions':predictions,'matches':matches}
        (output/f"{case['case']}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        (output/f"{case['case']}.contract.json").write_text(json.dumps(as_contract(predictions),ensure_ascii=False,indent=2),encoding='utf-8')
        annotate(Image.open(path).convert('RGB'),ref,predictions,matches,total,output/f"{case['case']}.anotado.png")
        rows.extend({'case':case['case'],'category':c,**v,'cpu_seconds_plan':seconds} for c,v in m.items());plans.append({k:v for k,v in result.items() if k not in ['predictions','matches']})
        print(case['case'],total,f'{seconds:.3f}s',flush=True)
    report={'fixture_version':manifest['version'],'device':'cpu','torch':torch.__version__,'cuda_available':torch.cuda.is_available(),'cpu_threads':4,
      'weights_sha256':hashlib.sha256(detector.weights.read_bytes()).hexdigest(),'model_unchanged':True,
      'timing':'One timed pass per plan after one shared warmup; includes read/decode, inference and postprocessing, excludes annotation/metrics; not a latency SLA.',
      'startup_and_warmup_seconds':startup,'matching':manifest['matching'],'plans':plans}
    (output/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    with (output/'metrics.csv').open('w',newline='',encoding='utf-8-sig') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--fixtures',type=Path,default=ROOT/'tests/fixtures/ml');parser.add_argument('--output',type=Path,default=ROOT/'docs/p3-02/results')
    args=parser.parse_args();evaluate(args.fixtures,args.output)
