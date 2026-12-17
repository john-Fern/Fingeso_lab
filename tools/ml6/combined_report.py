"""Informe privado con comparaciones sobre el mismo plano en coordenadas originales."""
import json

from tools.ml6.combined_eval import OUT
from tools.ml6.context_report import STYLE, fmt, learning, read, table
from tools.ml6.evaluate import write_csv
from tools.ml6.fusion_eval import PROJECT


def summary(profiles):
    metrics, cost = [], []
    for name in profiles:
        folder = OUT/name
        metrics.extend(read(folder/"metrics.csv"))
        empty = json.loads((folder/"vacio.json").read_text())
        cost.extend(dict(row, empty_synthetic_fp=empty) for row in read(folder/"coste.csv"))
    for name, rows in (("metricas", metrics), ("coste", cost)):
        temp = OUT/(name+".tmp")
        write_csv(temp, rows)
        temp.replace(OUT/(name+".csv"))
    return metrics, cost


def report():
    profiles = json.loads((OUT/"perfiles.json").read_text())
    metrics, cost = summary(profiles)
    body = ""
    for group, title in (("total85", "Desarrollo completo · 85"),
                         ("historico", "Histórico · 49"), ("adicional", "Adicional · 36")):
        rows = []
        for name in profiles:
            row = next(r for r in metrics if r["profile"] == name and r["name"] == group
                       and r["category"] == "global")
            timing = next(r for r in cost if r["profile"] == name and r["name"] == group)
            rows.append([name, row["tp"], row["fp"], row["fn"],
                         *[fmt(row[k]) for k in ("precision", "recall", "f1", "macro")],
                         fmt(timing["median_s"]), round(float(timing["peak_mib"]))])
        body += f"<h2>{title}</h2><section>" + table(
            ["Perfil", "TP", "FP", "FN", "Precisión", "Recall", "F1 micro",
             "F1 macro", "CPU (s)", "Pico (MiB)"], rows) + "</section>"
    detail = {name: {r["name"]: [int(r[k]) for k in ("tp", "fp", "fn")] for r in metrics
                     if r["profile"] == name and r["level"] == "plano" and r["category"] == "global"}
              for name in profiles}
    body += """
    <h2>Revisión del mismo plano</h2>
    <p>Verde para aciertos, círculo rojo para omisiones y caja violeta para falsas alarmas.
    Pulsa una imagen para abrirla a resolución original.</p>
    <nav><label>Plano<select id="plano"></select></label></nav>
    <div class="grid" id="duelo"></div>
    <script>
    const data = """ + json.dumps(detail) + """;
    const plan = document.querySelector('#plano');
    for(const n of Object.keys(data.inicial)) plan.add(new Option(n,n));
    function panel(initial){
        const slot=document.createElement('section');
        slot.innerHTML='<select aria-label="Perfil"></select><p></p><a target="_blank"><img></a>';
        document.querySelector('#duelo').append(slot);
        const model=slot.querySelector('select');
        for(const name of Object.keys(data)) model.add(new Option(name,name));
        model.value=initial;
        function refresh(){
            const [tp,fp,fn]=data[model.value][plan.value];
            slot.querySelector('p').textContent=tp+' aciertos · '+fp+' FP · '+fn+' omisiones';
            const file='evaluacion/'+model.value+'/'+plan.value+'.png';
            slot.querySelector('a').href=file;
            slot.querySelector('img').src=file;
            slot.querySelector('img').alt=plan.value+' · '+model.value;
        }
        model.onchange=refresh;
        plan.addEventListener('change',refresh);
        refresh();
    }
    panel('especialistas-LI'); panel('por-clase-768');
    </script>"""
    body += "<h2>Validación sintética</h2><p>mAP50 en verde y mAP50–95 en azul.</p>"
    body += learning("combinado", OUT.parent)
    html = f"""<!doctype html><html lang="es"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Entrenamiento combinado · LAB 6</title><style>{STYLE}</style><main>
    <header><small>LAB 6 &nbsp; / &nbsp; YOLO11n &nbsp; / &nbsp; CPU</small>
    <h1>Detector combinado y referencias</h1>
    <p>{len(PROJECT)} planos de desarrollo. El ajuste y la medición comparten estos ejemplos.</p>
    <a href="evaluacion/metricas.csv">Detalle por proyecto y clase</a> ·
    <a href="evaluacion/coste.csv">Tiempos y memoria</a> ·
    <a href="evaluacion/calibracion.csv">Umbrales</a></header>
    <p class="note">F1 macro promedia las categorías con referencia en cada grupo.
    CPU muestra la mediana de tres recorridos en caliente. Pico corresponde al proceso completo.</p>
    {body}</main></html>"""
    (OUT.parent/"index.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    report()
