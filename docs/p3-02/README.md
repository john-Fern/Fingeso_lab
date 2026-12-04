# P3-02: planos PNG reproducibles para integración

Conjunto de cinco planos originales, 48 componentes reales, pequeño y sin dependencias de servicios. Se usa P3-03 tal como fue aprobado: pesos `7016d11c...736411`, confianza L/E/I = 0,35/0,35/0,25, segmentos 640, solapamiento 128, región exclusiva y NMS global entre categorías IoU 0,45. No hubo entrenamiento ni modificaciones al detector.

## Archivos entregados

- `tests/fixtures/ml/`: cinco PNG de entrada, cinco JSON de verdad de referencia, `manifest.json` y `vista-conjunto.png`.
- `tools/generate_ml_fixtures.py`: generación determinista mediante Pillow, sin fuentes externas, recortes de PDF, pesos ni datos de entrenamiento.
- `tools/evaluate_ml_fixtures.py`: ejecución del detector existente, métricas y anotaciones.
- `tests/test_ml_fixtures.py`: integridad, reproducción exacta y correspondencia uno a uno.
- `docs/p3-02/results/`: por plano, resultados completos, detecciones en contrato del equipo e imagen anotada; además `summary.json` y `metrics.csv`.
- `no-training-overlap.json`: evidencia de comparación con entrenamiento.
- `casa-tipo-c-evidencia.json`: evidencia real previa, sin distribuir planos reales.
- `informe.html`: vista de resultados con imágenes y métricas por categoría.

## Casos y resultados observados

L/E/I significa luminarias, enchufes e interruptores. Las cantidades reales se fijaron antes de inferir; las cantidades detectadas se guardan aparte.

| Caso | Reales L/E/I | Detectados L/E/I | TP | FP | Omisiones | CPU caliente |
|---|---|---|---:|---:|---:|---:|
| 01 sencillo | 2/2/2 | 2/2/2 | 6 | 0 | 0 | 0,023 s |
| 02 intermedio | 5/4/3 | 4/4/3 | 11 | 0 | 1 | 0,087 s |
| 03 muchos componentes | 10/8/6 | 10/8/6 | 24 | 0 | 0 | 0,119 s |
| 04 sin componentes | 0/0/0 | 0/0/0 | 0 | 0 | 0 | 0,019 s |
| 05 distractores | 2/2/2 | 2/2/2 | 6 | 0 | 0 | 0,043 s |

Total: 47 TP, 0 FP, 1 FN; precisión micro 100%, recall 97,9%, F1 98,9%. La omisión es la luminaria GT03 de `02_intermedio`, centrada en x=480, límite entre regiones de segmentos. Se conserva el caso para evidenciar esta limitación; no se cambió su posición ni el detector después de observar el resultado. No se afirma que el límite sea la única causa sin una investigación posterior.

Tiempo: una pasada por plano tras carga y calentamiento compartidos, CPU de cuatro hilos, PyTorch `2.15.0+cpu`, CUDA no disponible. Incluye lectura, inferencia y posprocesamiento; excluye anotación y métricas. La inicialización se registra por separado en `results/summary.json`. Son mediciones locales, no un SLA ni un benchmark estadístico.

## Referencias y evaluación

Cada JSON de referencia contiene `image`, SHA-256, tamaño, sistema de coordenadas, `symbols`, `expected_counts` y `expected_total`. Cada símbolo tiene `reference_id`, `type`, `x`, `y`, `bbox` y rotación. Las cajas y centros salen del dibujo procedural, nunca del modelo. `reference_id` es un identificador de prueba, no el ID persistente del backend.

Coordenadas: píxeles de la imagen almacenada, origen superior izquierdo; x hacia la derecha, y hacia abajo. `bbox=[x1,y1,x2,y2]`, x/y es su centro. No son metros ni coordenadas PDF/CAD. PNG lleva metadato 300 dpi, pero el detector usa píxeles y no reescala por ese metadato.

Una predicción es TP si tiene la misma categoría y IoU ≥0,30 con una referencia, usando correspondencia uno a uno de máxima cardinalidad. Duplicados y categorías equivocadas son FP; referencias sin correspondencia son FN. Se fijó este criterio antes de inferir. El umbral 0,30 admite cierta diferencia de borde en símbolos pequeños; no representa mAP ni equivale al antiguo criterio de centro usado en Casa C. No se combinan ambas evaluaciones en una sola métrica. Para casos sin referencias y sin predicciones, precisión/recall/F1 son `null`, no 100% ficticio.

Los PNG son composiciones nuevas, con símbolos genéricos dibujados por código y fondos procedurales. No reutilizan píxeles de entrenamiento. Se compararon dimensiones y bytes RGB decodificados de los cinco casos contra 720 archivos de entrenamiento (300 + 420), sin coincidencias. Sí comparten familias de símbolos y estilo sintético: sirven para integración y regresión, no para demostrar generalización a planos reales desconocidos.

## Ejecución y reproducción

Usar el entorno CPU y la instalación de P3-03 documentados en `docs/P3-03.md`. Desde la raíz del checkout:

```powershell
# Ejecutar un caso con el detector entregado.
python -m p3_detector_ml tests/fixtures/ml/01_sencillo.png --output detecciones.json

# Reproducir sin sobrescribir la evidencia entregada.
python tools/generate_ml_fixtures.py --output .runtime/p3-02-reproduccion
python tools/evaluate_ml_fixtures.py --output .runtime/p3-02-ejecucion
python -m unittest discover -s tests -p test_ml_fixtures.py -v
```

La generación no usa aleatoriedad ni recursos externos. Con Pillow 13.0.0, los PNG y JSON se reprodujeron byte a byte. Otra versión de Pillow podría cambiar la rasterización o codificación; conservar el conjunto versionado para pruebas de regresión exactas. El evaluador recibe el mismo modelo, no modifica pesos/configuración y verifica hashes de entrada.

## Uso por el backend: propuestas pendientes de ejecutar

1. Aceptar PNG en el servicio de carga. Los tickets originales todavía describen rechazo de PNG: Jon debe adaptar esa política antes de conectar estos casos.
2. Subir cada PNG mediante el endpoint de carga cuando exista. No subir su imagen anotada, `vista-conjunto.png` ni el JSON de referencia como si fueran planos.
3. Invocar el análisis y verificar que `symbols` use los tipos acordados. Los JSON `results/*.contract.json` son capturas reales de `detect()`, con `type/x/y`, sin IDs de base de datos. Los IDs debe generarlos el backend.
4. Verificar que las cantidades y total sean la suma de los símbolos detectados/persistidos. Para el intermedio la captura actual es 4/4/3, total 11; la verdad del dibujo sigue siendo 5/4/3, total 12. Una omisión ML conocida no debe confundirse con un fallo de suma o persistencia.
5. Analizar dos veces, consultar resultados y recargar: no deben duplicarse filas. El caso vacío debe dar lista vacía y las tres categorías con cero, no un error.
6. En comparaciones de regresión, no exigir IDs persistentes fijos ni igualdad binaria de flotantes entre plataformas. Comparar tipo, coordenadas con tolerancia y correspondencia de cajas; usar los snapshots para distinguir cambios de detector frente a errores de integración.

## Uso por frontend y exportación: propuestas pendientes de ejecutar

- Mostrar cantidades provenientes del backend, incluidas las categorías en cero. Para el caso vacío, mostrar el estado sin componentes.
- Superponer detecciones usando la misma escala que la imagen. Los casos 02 y 03 tienen varios segmentos y componentes en límites; sus coordenadas deben referirse al plano completo, no reiniciarse por segmento.
- Mantener visibles errores y estado de carga/análisis según el contrato. No presentar las referencias manuales como resultados de ML.
- Cuando se implemente exportación, comparar filas, categorías y sumas exportadas con la respuesta persistida del backend, no sustituirlas por las cantidades reales del dibujo. `metrics.csv` es un informe de calidad del detector, no una exportación de cubicación de la aplicación.
- Ningún endpoint, pantalla ni exportador fue implementado o probado en esta tarea. Estas instrucciones son casos para el trabajo posterior del equipo.

## Evidencia adicional de Casa Tipo C

Se reutilizan los resultados ya existentes del primer piso y la regresión CPU de P3-03. Referencia real: 9 luminarias, 9 enchufes y 5 interruptores. El modelo seleccionado obtuvo 9 TP/1 FP/0 FN en luminarias, 9/0/0 en enchufes y 1/0/4 en interruptores. Esta diferencia respecto a los casos sintéticos muestra que la limitación real de interruptores sigue vigente.

| Casa Tipo C P1 | Real | Detectado | TP | FP | FN | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Luminarias | 9 | 10 | 9 | 1 | 0 | 90% | 100% | 94,7% |
| Enchufes | 9 | 9 | 9 | 0 | 0 | 100% | 100% | 100% |
| Interruptores | 5 | 1 | 1 | 0 | 4 | 100% | 20% | 33,3% |
| Total real | 23 | 20 | 19 | 1 | 4 | 95% | 82,6% | 88,4% |

Son métricas existentes con el criterio histórico de proximidad del centro, distinto del IoU de estos fixtures. No se agregan a las métricas sintéticas ni se presentan como resultados nuevos.

No se añaden PDF originales, renders ni recortes reales al conjunto distribuible. Se entrega únicamente `casa-tipo-c-evidencia.json` con métricas, hashes y referencia a `docs/verificacion-cpu.json`. Para repetir la regresión real localmente, el propietario de los archivos puede ejecutar:

```powershell
python tools/verify_prototype.py --images RUTA_RENDERS_PRIVADOS --reference RUTA_REFERENCIA_PRIVADA --prototype RUTA_CANDIDATE_PISO1_JSON --output .runtime/casa-c-verificacion.json
```

No registrar esos insumos privados en Git hasta tener autorización. El primer piso fue usado para selección: esta evidencia es regresión funcional, no una evaluación independiente. No se reabre la etapa experimental ni se usa el segundo piso para ajustes.

## Cierre

P3-02 adaptado a ML queda terminado como conjunto local reproducible. Archivos en la rama local de respaldo P3-03; sin commits ni push. P3-03, pesos y configuración permanecen intactos. Pendientes del equipo: publicar la base de aplicación, habilitar carga PNG, conectar análisis/persistencia/contador y ejecutar los casos de UI/exportación cuando existan esos módulos.

Al retomar el trabajo se verificó que los cinco PNG, referencias y resultados ya estaban completos; no se regeneraron ni se repitió inferencia. La prueba de reproducción byte a byte ya había pasado antes de la interrupción. En el cierre se revalidan hashes, contenido y capturas guardadas, sin generar otra copia de los planos. El detalle del cierre queda en `cierre-verificacion.json` y `cierre-pruebas.txt`.

La consulta remota actualizada sigue mostrando solo `main` con README y ningún PR. Véase [dependencias para P3-04](dependencias-p3-04.md). P3-04 no se inició.
