"""Informes HTML privados y sin dependencias externas para el ensayo de contexto."""
import csv
import html
import json
import os
from pathlib import Path

from tools.ml6.context import BASE, CATEGORIES, COLORS

STYLE = """
*{box-sizing:border-box}
body{background:#f1f5f8;color:#1c334b;margin:0;font:16px/1.5 "Segoe UI",sans-serif}
main{max-width:1240px;margin:auto;padding:28px 3vw 72px}
header{background:#102d42;color:white;border-radius:14px;padding:21px 28px}
header small{color:#82e0d5;font-weight:bold;letter-spacing:.15em}
h1,h2,h3,p{margin:6px 0}h1{font-size:clamp(23px,3vw,35px)}h2{margin-top:26px;font-size:22px}
a{color:#12658b;text-underline-offset:4px}header a{color:#acf5df}
section{border:1px solid #d8e1e8;background:white;border-radius:12px;padding:16px;margin:12px 0;overflow:auto}
table{width:100%;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:7px 9px;border-bottom:1px solid #e0e8f0}
th:first-child,td:first-child{text-align:left}th{font-size:14px;color:#445f76}
button,select{font:inherit;padding:6px 12px;color:#173449;border:1px solid #bcccd7;border-radius:7px;background:white;cursor:pointer}
button:hover,select:hover{background:#e6f2f7}
label{display:flex;flex-direction:column;gap:3px;font-size:14px}
nav{display:flex;align-items:end;flex-wrap:wrap;gap:9px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,365px),1fr));gap:15px}
img,svg{width:100%;display:block}img{max-height:510px;object-fit:contain}
.canvas{position:relative;max-width:640px;margin:0 auto}
.canvas img{max-height:none}.box{position:absolute;border:2px solid;pointer-events:none}
.note{font-size:14px;color:#47627c}.tag{border-left:5px solid;padding-left:8px;margin-right:12px}
.good{background:#e9f8f5}details{padding:6px 0}summary{cursor:pointer;font-weight:600}
"""


def page(title,desc,body):
    return f"""<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>{STYLE}</style><main>
<header><small>LAB 6 &nbsp; / &nbsp; YOLO11n &nbsp; / &nbsp; 16 DIC 2026</small>
<h1>{title}</h1><p>{desc}</p></header>{body}</main></html>"""


def table(head,rows):
    def tr(fields,tag):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(x))}</{tag}>" for x in fields)+"</tr>"
    return "<table><thead>"+tr(head,"th")+"</thead><tbody>"+"".join(
        tr(row,"td") for row in rows)+"</tbody></table>"


def gallery():
    data=BASE/"data"
    stats=json.loads((data/"summary.json").read_text())
    records=json.loads((data/"records.json").read_text())
    counts=[]
    variants=[]
    for split in ("train","val"):
        row=stats[split]
        counts.append([split,row["images"],row["negatives"],row["scans"],*row["counts"].values()])
        variants.extend([split,k,n] for k,n in sorted(row["variants"].items()))
    body="<section>"+table(["Grupo","Imágenes","Negativas","Escaneo","Luminarias","Enchufes",
                            "Interruptores"],counts)+"</section>"
    body+="""<p>Entrenamiento con distribuciones residenciales y fondos de arquitectura.
    Validación en una galería con tres aulas y familias de símbolos diferentes.
    Cada imagen es un PNG de 640 × 640. Un enchufe múltiple cuenta como un símbolo.</p>
    <h2>Inspeccionar anotaciones</h2><section>
    <nav><label>Grupo<select id="split"><option>train</option><option>val</option></select></label>
    <label>Contenido<select id="kind"><option value="">Todos</option>
    <option value="neg">Solo negativos</option><option value="pos">Con símbolos</option></select></label>
    <label>Acabado<select id="scan"><option value="">Todos</option><option value="1">Escaneado</option>
    <option value="0">Limpio</option></select></label>
    <label>Variante<select id="variant"></select></label>
    <button id="prev">Anterior</button><button id="next">Siguiente</button>
    <button id="toggle">Ocultar cajas</button></nav>
    <div class="grid"><div class="canvas"><img id="img" alt="Plano sintético"><div id="boxes"></div></div>
    <div><h3 id="name"></h3><p id="sub" class="note"></p><p id="tags"></p>
    <p id="objects"></p><a id="link" target="_blank">Ver original</a>
    <p class="note">Los negativos contienen solo arquitectura o motivos gráficos. La red no interviene en las etiquetas.</p>
    </div></div></section>"""
    body+="<details><summary>Frecuencia de cada variante</summary><section>"+table(
        ["Grupo","Variante","Símbolos"],variants)+"</section></details>"
    body+="<script>const data="+json.dumps(records)+", colors="+json.dumps(dict(zip(CATEGORIES,COLORS)))+";"
    body+="""
const $=id=>document.getElementById(id);
let current=0, filtered=[];
function loadVariants(){
 const variants=new Set(data.filter(r=>r.split===$('split').value).flatMap(r=>r.objects.map(o=>o.variant)));
 $('variant').replaceChildren(new Option('Todas',''),...[...variants].sort().map(k=>new Option(k,k)));
}
function filter(){
 const kind=$('kind').value, scan=$('scan').value, variant=$('variant').value;
 filtered=data.filter(r=>r.split===$('split').value && (!kind || (kind==='neg')===r.negative)
 && (!scan || +scan===+r.scan) && (!variant || r.objects.some(o=>o.variant===variant)));
 current=0; show();
}
function show(){
 const r=filtered[current];
 $('boxes').replaceChildren();
 $('name').textContent=r?r.key+'   ·   '+(current+1)+' de '+filtered.length:'Sin coincidencias';
 $('sub').textContent=r?[r.family,r.wall,r.scan?'escaneo':'limpio'].filter(Boolean).join('  /  '):'';
 $('tags').replaceChildren();$('objects').textContent='';$('link').hidden=!r;$('img').hidden=!r;
 if (!r) return;
 $('img').src=$('link').href='data/images/'+r.split+'/'+r.key+'.png';
 for(const [k,c] of Object.entries(colors)){
   const tag=document.createElement('span');tag.className='tag';tag.style.borderColor=c;
   tag.textContent=k+' '+r.objects.filter(o=>o.type===k).length;$('tags').append(tag);
 }
 $('objects').textContent=r.negative?'Fondo sin componentes':r.objects.map(o=>o.variant).join(' · ');
 for(const o of r.objects){
   const [l,t,u,v]=o.bbox;
   const b=document.createElement('span');b.className='box';
   Object.assign(b.style,{left:l/6.4+'%',top:t/6.4+'%',width:(u-l)/6.4+'%',height:(v-t)/6.4+'%',borderColor:colors[o.type]});
   $('boxes').append(b);
 }
}
$('split').onchange=()=>{loadVariants();filter()};
for (let id of ['kind','scan','variant']) $(id).onchange=filter;
for (let [id,d] of [['prev',-1],['next',1]]) $(id).onclick=()=>{
 if(filtered.length){current=(current+d+filtered.length)%filtered.length;show()}
};
$('toggle').onclick=()=>{const b=$('boxes');b.hidden=!b.hidden;$('toggle').textContent=b.hidden?'Mostrar cajas':'Ocultar cajas'};
loadVariants();filter();</script>"""
    (BASE/"dataset.html").write_text(page("Símbolos en contexto arquitectónico",
        f'{len(records)} imágenes · {sum(len(r["objects"]) for r in records):,} símbolos · 3 clases',body),
        encoding="utf8")


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def fmt(x):
    return f"{float(x):.3f}".replace(".",",") if x!="" else "—"


def learning(name, folder=BASE):
    runs=folder/name
    history=read(runs/"results.csv")
    summary=json.loads((runs/"summary.json").read_text())
    n=len(history)
    title=f'{name} · {n} épocas · {summary["seconds"]:.1f} s'
    parts=[f'<h3>{title}</h3>','<svg viewBox="0 0 480 267" role="img" aria-label="Evolución de mAP">']
    for i in range(6):
        y=215-38*i
        parts.append(f'<path d="M45 {y} H455" stroke="#d5dfe7"/>'
                     f'<text x="7" y="{y+5}" font-size="13">{i/5:.1f}</text>')
    for key,color in [("mAP50","#017968"),("mAP50-95","#385fb4")]:
        points=[]
        for i,r in enumerate(history):
            x=48+393*i/max(1,n-1)
            value=float(r[f"metrics/{key}(B)"])
            y=215-190*value
            if key=="mAP50" and (n<=16 or i%2==0 or i==n-1):
                parts.append(f'<text x="{x-4}" y="238" font-size="13">{i+1}</text>')
            points.append(f"{x},{y}")
            parts.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}">'
                         f'<title>Época {i+1} · {key} {fmt(value)}</title></circle>')
        parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="2"/>')
    parts.append('<text x="195" y="261" font-size="13">Época</text></svg>')
    rows=[[r["epoch"],fmt(r["train/box_loss"]),fmt(r["val/box_loss"]),fmt(r["metrics/mAP50(B)"]),
           fmt(r["metrics/mAP50-95(B)"])] for r in history]
    parts.append(table(["Época","Caja train","Caja val","mAP50","mAP50–95"],rows))
    parts.append(f'<p><a href="{name}/results.csv">Curva completa y pérdidas</a> · '
                 f'<a href="{name}/summary.json">Ajustes y pesos</a></p>')
    return "<section>"+"".join(parts)+"</section>"




def atlas(folder,profiles,images):
    """Recortes de solo inspección, jamás se agregan al dataset."""
    from PIL import Image
    from tools.ml6.context_eval import extra
    from tools.ml6.sweep import validation
    source={k:path for k,path,_ in validation(Path(os.environ["ML_POC"]))}
    source.update({r["name"]:BASE/"desarrollo"/r["file"] for r in extra()})
    target=folder/"detalles"
    target.mkdir(exist_ok=True)
    chips=[]
    for name,path in source.items():
        with Image.open(path) as image:
            im=image.convert("RGB")
        for label in profiles:
            row=json.loads((folder/label/(name+".json")).read_text())
            matched=set(row["pairs"].values())
            objects=[(o,"TP" if i in matched else "FP") for i,o in enumerate(row["pred"])]
            objects.extend((o,"FN") for i,o in enumerate(row["objects"]) if str(i) not in row["pairs"])
            for i,(obj,kind) in enumerate(objects):
                x,y=round(obj["x"]),round(obj["y"])
                region=(max(0,x-86),max(0,y-86),min(im.width,x+86),min(im.height,y+86))
                crop=im.crop(region)
                tile=Image.new("RGB",(172,172),"#dae4eb")
                tile.paste(crop,(86+region[0]-x,86+region[1]-y))
                file=f"{label}-{name}-{i}.png"
                tile.save(target/file)
                chips.append(dict(plan=name,model=label,kind=kind,category=obj["type"],
                                  confidence=obj.get("confidence"),file=file))
    expected=sum(int(r["tp"])+int(r["fp"])+int(r["fn"]) for r in images if r["category"]=="global")
    if len(chips)!=expected:
        raise ValueError("Faltan ejemplos en la revisión")
    return chips


def details(chips):
    return """<details><summary>Explorar aciertos, falsas alarmas y omisiones en detalle</summary>
    <p class="note">La marca circular centra el ejemplo en el recorte. No representa el tamaño de la detección.
    Orden por confianza descendente para las predicciones. Abre cada imagen para ver el recorte sin marca.</p>
    <nav id="filters"></nav><p id="subtotal"></p>
    <div id="chips" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,175px));gap:10px"></div>
    </details><script>const chips="""+json.dumps(chips)+""";
    const names={model:'Perfil',plan:'Plano',category:'Categoría',kind:'Resultado'};
    const filters={};
    for(const [k,title] of Object.entries(names)){
      const lab=document.createElement('label'); lab.textContent=title;
      const s=document.createElement('select');s.add(new Option('Todos',''));
      for(const val of new Set(chips.map(r=>r[k]))) s.add(new Option(val,val));
      filters[k]=s;s.onchange=showChips;lab.append(s);el('filters').append(lab);
    }
    filters.model.value='A';filters.kind.value='FP';
    function showChips(){
      const selected=chips.filter(r=>Object.keys(filters).every(k=>!filters[k].value||filters[k].value===r[k]))
        .sort((a,b)=>(b.confidence||0)-(a.confidence||0));
      el('chips').replaceChildren();
      el('subtotal').textContent=selected.length+' casos';
      for(const r of selected){
        const a=document.createElement('a');a.style.cssText='display:block;position:relative;font-size:14px';
        const img=new Image();img.loading='lazy';img.alt=r.plan+' '+r.category;
        a.href=img.src='evaluacion/detalles/'+r.file;
        a.target='_blank';a.append(img);
        const dot=document.createElement('span');
        const color={TP:'#008259',FP:'#b52fa2',FN:'#e12b38'}[r.kind];
        dot.style.cssText='border:2px solid '+color+';width:28%;aspect-ratio:1;border-radius:100%;position:absolute;top:0;left:36%;margin-top:36%';
        a.append(dot);
        a.append(r.model+' · '+r.plan,document.createElement('br'),r.kind+' · '+r.category+' '+(r.confidence||0).toFixed(2).replace(/^0.00$/,''));
        el('chips').append(a);
      }
    }
    showChips();</script>"""


def report():
    folder=BASE/"evaluacion"
    metrics=read(folder/"metrics.csv")
    times=read(folder/"times.csv")
    variants=read(folder/"variants.csv")
    images=read(folder/"individual.csv")
    profiles=list(dict.fromkeys(row["profile"] for row in metrics))
    titles={"publicado":"Publicado","anterior":"Anterior","ajustado":"Anterior con ajuste",
            "A":"A · continuidad","B":"B · desde COCO"}
    heading=["Modelo","TP","FP","FN","Precisión","Recall","F1","F1 macro","CPU (s)"]

    def comparison(group,category="global"):
        rows=[]
        for row in metrics:
            if row["group"]!=group or row["category"]!=category:
                continue
            time=next(t["median_s"] for t in times if t["profile"]==row["profile"] and t["group"]==group)
            rows.append([titles[row["profile"]],row["tp"],row["fp"],row["fn"],
                         *[fmt(row[k]) for k in ("precision","recall","f1","macro")],fmt(time)])
        return table(heading,rows)

    def group_table(group):
        result="<section>"+comparison(group)
        for k in CATEGORIES:
            result+=f"<details><summary>{k.capitalize()}</summary>"+comparison(group,k)+"</details>"
        return result+"</section>"

    choice=max((r for r in metrics if r["category"]=="global" and r["group"]=="historico"),
               key=lambda r:(float(r["macro"]),-int(r["fp"]),float(r["f1"])))
    body=f"""<h2>1. Desarrollo histórico · 49 componentes</h2>
    <p>Casa C, primer piso, y escuela Campo Lindo. Mayor F1 macro en este conjunto limitado
    para <b>{titles[choice["profile"]]}</b> con {fmt(choice["macro"])}. Ningún resultado sustituye la revisión manual.</p>
    <p class="note">TP son aciertos, FP son falsas alarmas y FN son omisiones. El F1 global agrega los conteos.
    El macro promedia las tres clases. El guion indica una métrica sin denominador o no aplicable.
    CPU muestra el tiempo del grupo completo, también en el detalle por clase.</p>"""
    body+=group_table("historico")
    body+="""<h2>2. Desarrollo adicional · 36 componentes</h2>
    <p>Bodega con focos circulares, sala con luminarias rectangulares, planta de tomas y control de
    arquitectura. Estas fuentes se conocen por sus leyendas. No hay interruptores de referencia en este grupo.
    Para los dos conjuntos reales se informa la mediana de tres pasadas en CPU.</p>"""
    body+=group_table("adicional")
    body+="""<h2>3. Inspección por plano</h2>
    <p>Elige dos perfiles y abre la imagen para verla a tamaño completo. Los anillos corresponden
    a referencias manuales y los rectángulos a predicciones. Verde indica acierto,
    magenta indica falsa alarma y rojo indica omisión.</p>
    <section><nav><label>Plano<select id="plan"></select></label>
    <label>Izquierda<select id="left"></select></label><label>Derecha<select id="right"></select></label></nav>
    <div class="grid"><div id="first"></div><div id="second"></div></div></section>"""
    body+="<script>const models="+json.dumps(titles)+", scores="+json.dumps(
        [r for r in images if r["category"]=="global"])+";"
    body+="""
    const el=k=>document.getElementById(k);
    for(const item of new Set(scores.map(r=>r.group))) el('plan').add(new Option(item,item));
    for(const side of ['left','right']) for(const [key,name] of Object.entries(models))
      el(side).add(new Option(name,key));
    el('left').value='ajustado';el('right').value='A';
    function refresh(){
      for(const [side,id] of [['left','first'],['right','second']]){
        const model=el(side).value, plan=el('plan').value;
        const r=scores.find(row=>row.profile===model&&row.group===plan);
        const link=document.createElement('a'),img=new Image();
        img.alt=models[model]+' · '+plan;
        link.href=img.src='evaluacion/'+model+'/'+plan+'.png';link.target='_blank';link.append(img);
        const title=document.createElement('h3');title.textContent=models[model];
        const caption=document.createElement('p');
        caption.textContent=r.tp+' aciertos · '+r.fp+' FP · '+r.fn+' omisiones';
        el(id).replaceChildren(title,caption,link);
      }
    }
    for (const k of ['plan','left','right']) el(k).onchange=refresh;
    refresh();</script>"""
    body+=details(atlas(folder,profiles,images))
    body+="""<h2>4. Validación sintética · 192 escenas</h2>
    <p>Galerías con tres aulas. Las 32 escenas negativas contribuyen a los FP. Se exige coincidencia de clase
    e IoU de al menos 0,30. Tiempo acumulado de una pasada en CPU. El mAP del entrenamiento utiliza
    criterios distintos y se muestra más abajo.</p>"""
    body+=group_table("val")
    rows=[]
    for variant in dict.fromkeys(v["variant"] for v in variants):
        items=[v for v in variants if v["variant"]==variant]
        rows.append([variant,items[0]["n"],*[fmt(v["recall"]) for v in items]])
    body+="<section><h3>Recall por variante</h3>"+table(["Variante","Reales",*profiles],rows)
    rows=[]
    for profile in profiles:
        def stat(group,field):
            return next(r[field] for r in metrics if r["profile"]==profile and
                        r["category"]=="global" and r["group"]==group)
        rows.append([titles[profile],stat("negativos","fp"),fmt(stat("limpio","f1")),fmt(stat("escaneo","f1"))])
    body+="<h3>Fondos sin símbolos y calidad del raster</h3>"+table(
        ["Modelo","FP en 32 fondos","F1 limpio","F1 escaneado"],rows)+"</section>"
    body+="""<h2>5. Aprendizaje en la GTX 1650</h2>
    <p><span class="tag" style="border-color:#017968">mAP50</span>
    <span class="tag" style="border-color:#385fb4">mAP50–95</span>
    Pasa el cursor por cada punto para consultar su valor.</p>"""
    body+='<div class="grid">'+learning("A")+learning("B")+"</div>"
    body+="""<p><a href="evaluacion/metrics.csv">Métricas</a> · <a href="evaluacion/individual.csv">Detalle real</a>
    · <a href="evaluacion/variants.csv">Variantes</a> · <a href="evaluacion/fixtures.csv">Controles LAB 5</a>
    · <a href="evaluacion/times.csv">Tiempos</a></p>
    <p class="note">Archivos de revisión local. Las fuentes, imágenes, anotaciones y pesos no se deben redistribuir.
    Los proyectos de evaluación final permanecen fuera del experimento.</p>"""
    desc='Dos entrenamientos · cinco perfiles · tres categorías · <a href="dataset.html">Explorar el dataset</a>'
    (BASE/"index.html").write_text(page("Comparación de detecciones",desc,body),encoding="utf8")


if __name__=="__main__":
    gallery()
    report()
