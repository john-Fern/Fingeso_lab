"""P3-02: cinco planos originales, sin leer entrenamiento ni ejecutar el modelo."""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ('luminaria', 'enchufe', 'interruptor')
VERSION = 'p3-02-v1'

def symbol(category, size, angle):
    """Dibujo procedural nuevo: cruz/disco, semicírculo+toma, círculo+palanca."""
    scale=4
    im=Image.new('L',(64*scale,64*scale),255);d=ImageDraw.Draw(im)
    def line(points,width=2,fill=0):d.line([(x*scale,y*scale) for x,y in points],fill=fill,width=max(1,round(width*scale)))
    def ellipse(box,fill=None,width=2):d.ellipse(tuple(v*scale for v in box),fill=fill,outline=0,width=round(width*scale))
    if category=='luminaria':
        line([(10,10),(54,54)],1.7);line([(10,54),(54,10)],1.7)
        ellipse((20,20,44,44),fill=0)
    elif category=='enchufe':
        d.pieslice((8*scale,14*scale,44*scale,50*scale),90,270,fill=0)
        line([(17,15),(17,49)],.8,255);line([(21,14),(21,50)],.8,255)
        ellipse((34,19,60,45),width=1.5);line([(3,32),(47,32)],1.4)
    else:
        ellipse((15,30,41,56),width=1.6);line([(28,43),(37,12),(52,12)],1.6)
    ink=ImageOps.invert(im)
    ink=ink.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC)
    ink=ink.crop(ink.point(lambda v:255 if v>32 else 0).getbbox())
    ink=ink.resize((round(ink.width*size/max(ink.size)),round(ink.height*size/max(ink.size))),Image.Resampling.LANCZOS)
    # bbox cubre el símbolo, no los conductores que puedan pasar debajo.
    return ink

def background(width,height,complexity):
    im=Image.new('RGB',(width,height),'white');d=ImageDraw.Draw(im)
    for inset in [24,30]:d.rectangle((inset,inset,width-inset-1,height-inset-1),outline='#b2b2b2',width=1)
    if complexity:
        for x in [width//3,2*width//3]:
            d.line((x,30,x,height-30),fill='#b8b8b8',width=1)
            d.line((x+5,30,x+5,height-30),fill='#b8b8b8',width=1)
        d.line((30,height//2,width-30,height//2),fill='#c4c4c4',width=1)
        for x in [90,width-180]:
            for y in [24,27,30]:d.line((x,y,x+85,y),fill='#808080',width=1)
        d.arc((width//3-75,height//2,width//3+75,height//2+150),270,360,fill='#b2b2b2',width=1)
        d.line((width//3,height//2,width//3+75,height//2),fill='#a0a0a0',width=1)
    return im

def layout():
    simple=[('luminaria',150,140,38,0),('luminaria',420,140,32,0),
            ('enchufe',90,330,38,0),('enchufe',490,330,34,180),
            ('interruptor',250,280,38,0),('interruptor',390,280,34,90)]
    medium=[]
    for i,c in enumerate(['luminaria']*5+['enchufe']*4+['interruptor']*3):
        medium.append((c,[120,350,480,800][i%4],[130,350,580][i//4],36 if i%2 else 42,[0,90,180,270][i%4]))
    dense=[]
    for i,c in enumerate(['luminaria']*10+['enchufe']*8+['interruptor']*6):
        dense.append((c,[100,300,576,760,1000,1170][i%6],[130,330,480,800][i//6],32+(i%3)*4,[0,90,180,270][i%4]))
    distracting=[('luminaria',140,150,36,0),('luminaria',780,160,42,0),
                 ('enchufe',140,470,40,0),('enchufe',780,470,36,180),
                 ('interruptor',360,320,36,0),('interruptor',600,320,40,270)]
    return [
        ('01_sencillo',640,480,0,simple,'Caso sencillo con dos puntos de cada categoría.'),
        ('02_intermedio',960,720,1,medium,'Tres filas; incluye centros sobre el límite de propiedad x=480.'),
        ('03_muchos_componentes',1280,960,1,dense,'24 componentes; incluye centros en límites x=576 e y=480.'),
        ('04_sin_componentes',640,480,1,[],'Arquitectura sencilla sin símbolos eléctricos.'),
        ('05_distractores',960,640,1,distracting,'Seis componentes con círculos, ventanas, puertas, números, letras y flechas.')]

def generate(output):
    output.mkdir(parents=True,exist_ok=True);manifest={'version':VERSION,'source':'Original procedural drawings; no PDF crops, training images or predictions used','matching':{'same_category':True,'one_to_one':True,'iou_min':.30},'cases':[]}
    overview=Image.new('RGB',(1200,660),'#f3f6fa');preview_draw=ImageDraw.Draw(overview)
    for index,(name,w,h,complexity,placements,description) in enumerate(layout()):
        im=background(w,h,complexity);d=ImageDraw.Draw(im);distractors=[]
        if name=='05_distractores':
            for x,y in [(60,90),(450,100),(880,550),(500,520)]:
                d.ellipse((x-12,y-12,x+12,y+12),outline='#777777',width=1)
                d.line((x-35,y+12,x+45,y+12),fill='#777777',width=1)
                distractors.append({'kind':'circle_next_to_line','x':x,'y':y})
            for text,x,y in [('S',270,120),('6',600,110),('+2.80',480,400),('13',300,530)]:
                # Bitmap básico de Pillow: sin dependencia de fuentes del sistema.
                label=Image.new('RGB',(70,18),'white');ImageDraw.Draw(label).text((0,0),text,fill='#555555')
                im.paste(label.resize((140,36),Image.Resampling.NEAREST),(x,y));distractors.append({'kind':'text','text':text,'x':x,'y':y})
            for x,y in [(220,390),(680,560)]:
                d.line((x,y,x+45,y+35),fill='#555555',width=2);d.polygon([(x,y),(x+18,y+4),(x+5,y+17)],outline='#555555')
                distractors.append({'kind':'arrow','x':x,'y':y})
        objects=[]
        for i,(cat,cx,cy,size,angle) in enumerate(placements,1):
            mask=symbol(cat,size,angle);x=round(cx-mask.width/2);y=round(cy-mask.height/2)
            im.paste(Image.new('RGB',mask.size,'black'),(x,y),mask)
            bbox=[x,y,x+mask.width,y+mask.height]
            objects.append({'reference_id':f'GT{i:02d}','type':cat,'x':(bbox[0]+bbox[2])/2,'y':(bbox[1]+bbox[3])/2,'bbox':bbox,'rotation_deg':angle})
        counts={c:sum(o['type']==c for o in objects) for c in CATEGORIES}
        png=output/f'{name}.png';im.save(png,dpi=(300,300))
        reference={'schema_version':1,'fixture_version':VERSION,'case':name,'description':description,'image':png.name,
          'image_sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'width':w,'height':h,
          'coordinate_system':'stored raster pixels; top-left origin; x right, y down; bbox xyxy; x/y is bbox center',
          'reference_method':'Deterministic placement coordinates recorded before any inference; no model-derived labels',
          'expected_counts':counts,'expected_total':len(objects),'symbols':objects,'distractors':distractors}
        (output/f'{name}.json').write_text(json.dumps(reference,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
        manifest['cases'].append({'case':name,'image':png.name,'reference':f'{name}.json','sha256':reference['image_sha256'],'expected_counts':counts,'expected_total':len(objects)})
        thumbnail=im.copy();thumbnail.thumbnail((380,285),Image.Resampling.LANCZOS)
        px=(index%3)*400+10;py=(index//3)*330+35;overview.paste(thumbnail,(px,py));preview_draw.text((px,py-25),f'{name} | L{counts[CATEGORIES[0]]} E{counts[CATEGORIES[1]]} I{counts[CATEGORIES[2]]}',fill='#172b42')
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    overview.save(output/'vista-conjunto.png')
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'tests/fixtures/ml')
    args=parser.parse_args();m=generate(args.output)
    print(json.dumps([{k:c[k] for k in ['case','expected_counts','expected_total']} for c in m['cases']],indent=2))
