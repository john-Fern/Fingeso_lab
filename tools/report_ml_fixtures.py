"""Vista HTML ligera de resultados existentes; no vuelve a inferir."""
from pathlib import Path
import html
import json
ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'docs/p3-02';report=json.loads((out/'results/summary.json').read_text(encoding='utf-8'));body=''
    total={k:sum(p['total'][k] for p in report['plans']) for k in ['expected','detected','tp','fp','fn']}
    def rate(v):return 'N/D' if v is None else f'{v*100:.1f}%'
    real=json.loads((out/'casa-tipo-c-evidencia.json').read_text(encoding='utf-8'))
    real_table='<table><tr><th>Categoría</th><th>Real</th><th>Detectado</th><th>TP</th><th>FP</th><th>FN</th><th>Precisión</th><th>Recall</th><th>F1</th></tr>'
    for category,m in [*real['metrics'].items(),('TOTAL',real['total'])]:
        vals=[category,*[m[k] for k in ['real','detected','tp','fp','fn']],*[rate(m[k]) for k in ['precision','recall','f1']]]
        real_table+='<tr>'+''.join(f'<td>{v}</td>' for v in vals)+'</tr>'
    real_table+='</table>'
    for plan in report['plans']:
        body+=f"<h2>{html.escape(plan['case'])}</h2><p>CPU: {plan['cpu_seconds']:.3f} s.</p><table><tr><th>Categoría</th><th>Real</th><th>Detectado</th><th>TP</th><th>FP</th><th>FN</th><th>Precisión</th><th>Recall</th><th>F1</th></tr>"
        for c,m in plan['metrics'].items():
            vals=[c,*[m[k] for k in ['expected','detected','tp','fp','fn']],*[rate(m[k]) for k in ['precision','recall','f1']]]
            body+='<tr>'+''.join(f'<td>{v}</td>' for v in vals)+'</tr>'
        body+=f"</table><img src=\"results/{plan['case']}.anotado.png\" alt=\"Detecciones y omisiones de {plan['case']}\"><p><a href=\"../../tests/fixtures/ml/{plan['case']}.png\">PNG de entrada</a> · <a href=\"../../tests/fixtures/ml/{plan['case']}.json\">Referencia real</a> · <a href=\"results/{plan['case']}.json\">Predicciones y métricas</a></p>"
    text=f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>P3-02: planos de prueba ML</title><style>body{{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:40px auto;padding:0 20px;color:#172b42}}img{{max-width:100%;height:auto}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccd6df;padding:8px;text-align:left}}th{{background:#edf3f9}}.note{{padding:16px;background:#fff1dc}}</style>
<h1>P3-02: cinco planos de prueba reproducibles</h1><p>Modelo P3-03 seleccionado, sin cambios. {total['tp']} aciertos / {total['expected']} componentes reales, {total['fp']} falsos positivos y {total['fn']} omisión. Referencias generadas antes de inferir, con posiciones de dibujo conocidas.</p>
<p class="note">Son pruebas funcionales sintéticas, no una demostración de precisión en planos reales. Se conserva la omisión de una luminaria sobre x=480 en el plano intermedio. La evidencia de Casa C sigue mostrando cuatro interruptores omitidos de cinco.</p>
<p><a href="README.md">Instrucciones para backend, frontend y exportación</a> · <a href="results/metrics.csv">Métricas CSV</a> · <a href="no-training-overlap.json">Separación respecto al entrenamiento</a> · <a href="casa-tipo-c-evidencia.json">Evidencia real adicional sin PDF</a></p>
<img src="../../tests/fixtures/ml/vista-conjunto.png" alt="Cinco planos y sus cantidades reales">
<p>TP exige categoría correcta e IoU ≥0,30 con correspondencia uno a uno. FN es omisión; cajas discontinuas. Los tiempos son una pasada caliente en CPU con cuatro hilos y no incluyen anotación. Inicialización y calentamiento compartidos: {report['startup_and_warmup_seconds']:.3f} s. No se ejecutaron pruebas de endpoints/UI/exportadores.</p>
<h2>Evidencia real complementaria: Casa Tipo C, primer piso</h2>
<p>Resultados previamente obtenidos, reutilizados sin nueva inferencia. Referencias manuales, no símbolos generados. El primer piso se utilizó para ajuste: es evidencia de regresión funcional, no un conjunto independiente.</p>
{real_table}
<p>El experimento real usa categoría y proximidad de centros (distancia ≤máximo de 8 px o 0,35 de la diagonal de referencia, en coordenadas a 100 dpi), con correspondencia uno a uno. Los casos sintéticos usan IoU ≥0,30. No se suman estos conjuntos ni se interpretan sus métricas como una comparación controlada. El recall real de interruptores sigue en 20%, aunque los casos sintéticos sean mucho más sencillos. No se distribuyen PDF, renders ni recortes reales.</p>
<p><a href="dependencias-p3-04.md">Estado remoto y dependencias para P3-04</a> · <a href="cierre-verificacion.json">Verificación del cierre sin regeneración</a></p>
<h2>Resultados sintéticos por plano</h2>{body}</html>'''
    (out/'informe.html').write_text(text,encoding='utf-8')
    print('HTML generated from saved predictions only')
if __name__=='__main__':main()
