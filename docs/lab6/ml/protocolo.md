# T18 · Protocolo previo a inferencia

16 de diciembre de 2026 · Base de código 8372fae. Se conserva YOLO11n, SHA-256 48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe y la configuración de producción en [model.json](../../../p3_detector_ml/models/model.json). El ensayo de entrenamiento es un experimento aparte autorizado por Bryan. T18 evalúa pesos fijos.

## Separación y fuentes

- Entrenamiento local. 420 escenas de yolo-mejora, incluidas 120 negativas. Solo sintéticas y símbolos de la leyenda de Casa C. Añadir 216 escenas positivas y 24 negativas procedurales. Validar durante el entrenamiento con 30 escenas sintéticas distintas.
- Desarrollo. Casa C piso 1 fue usado para ajuste. Piso 2 comparte proyecto y leyenda, por lo que se informa solo como referencia histórica. La escuela Campo Lindo de Requínoa, MOP 115779, ya fue inspeccionada. Sector histórico sin enchufes. PNG y anotaciones de validacion-vivienda y validacion-chile a 300 dpi. Los PDF de Casa C y escuela son aportes locales sin permiso de redistribución confirmado.
- Evaluación externa reservada. Selección previa por legibilidad, sin consultar predicciones. Tres proyectos, cuatro regiones, 62 posiciones. Dos proyectos con interruptores. No usar sus imágenes, leyendas, símbolos ni métricas para entrenar, ajustar o elegir épocas. Tras abrir esta evaluación se necesitarán otros proyectos para validar una revisión posterior.

| Documento de acceso público | Página y recorte x0,y0,x1,y1 en puntos desde arriba a la izquierda | L/E/I | Lectura |
|---|---|---|---|
| [Vivienda en Paine, SII](https://www.sii.cl/noticias/2025/indice_compilado_16_07_2025.pdf#page=31) | 31 · 1115,240,1405,488 | 15/0/10 | Segundo piso. Escaneo, cruces y apliques, mandos simples y conmutados |
| [Posta rural y vivienda, MOP 107537](https://aph.mop.gob.cl/wp-content/plugins/planimetria/inc/pdf/107537.pdf) | 1 · 362,307,585,625 | 7/0/4 | Sector izquierdo de alumbrado escaneado. Plafones, empotrados y apliques |
| Mismo proyecto MOP 107537 | 1 · 1470,307,1687,625 | 0/13/0 | Sector homólogo de enchufes |
| [Oficinas de la Corporación de Desarrollo Araucanía](https://cdaraucania.sfo2.cdn.digitaloceanspaces.com/01.resources/02.cdaraucania/08.concurso/2022/04.junio/habilitacion/12.-%20PLANO%20ELECTRICO%282%29.pdf) | 1 · 640,555,835,1017 | 0/13/0 | Vectorial en color, piso 4. Dos glifos enfrentados en caja de piso cuentan dos |

Fuentes consultadas el 16/12/2026. Acceso público sin licencia abierta verificada. Solo inspección y medición local, sin publicar láminas, recortes ni datos derivados de terceros. Son proyectos distintos, sin verificación independiente de la autoría de cada diseño. Los sectores no representan edificios completos. Un mando cuenta una vez aunque tenga varios efectos. Una toma doble o triple cuenta por símbolo. Los rótulos de circuito, cajas, flechas y mobiliario se excluyen.

SHA-256 de las referencias locales ya anotadas y revisadas en pantalla, incluidas las huellas de cada imagen, en .runtime/ml6/cases.json
4b5c7b4f3966408c3b8e616fe7697ee641f52f12035dd76175be40fb34109286

## Decisión congelada

1. Un candidato desde la copia publicada, ocho épocas a 640, lote 4, AdamW, lr inicial 0,0002, sin AMP ni mosaico, semilla 61216. Evaluar last.pt para no elegir según el examen. La inicialización COCO conserva rasgos genéricos pero requiere reaprender el dominio y cambiar la cabeza de 80 clases. Se prioriza la continuación por presupuesto y por las tres clases ya aprendidas. No se afirma superioridad experimental frente a COCO.
2. Emparejamiento bipartito de cardinalidad máxima por clase y recorte. Distancia euclídea entre centros ≤24 px a 300 dpi para nuevas referencias. Para históricas conservar el umbral previo de max(8, 0,35 × diagonal manual) multiplicado por tres y compensar orígenes del render. Duplicados sobrantes son FP. Error de categoría produce FP y FN. P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Denominador cero se informa como N/D. Sumar cuentas antes de calcular índices.
3. Solo recomendar revisión para promoción si en el conjunto externo F1 de interruptores sube ≥0,10 absoluto, recall sube y FP no aumenta, F1 de cada otra categoría cae como máximo 0,03, el conteo sencillo y vacío sigue en 2/2/2 y 0/0/0 y la mediana de latencia caliente por imagen no supera 1,25 veces la base. Medir tres repeticiones intercaladas en CPU con cuatro hilos. El criterio mide cambio relativo, no acredita uso sin revisión humana. La aprobación final corresponde a Bryan.
