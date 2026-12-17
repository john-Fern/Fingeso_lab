# Calibración y combinación de detectores

Experimento local sobre la base 4578192. Para revisión humana con simbologías diversas, probar **Especialistas**. El anterior ajustado sigue siendo la referencia de menor coste y produce menos falsas alarmas sobre arquitectura. La elección definitiva requiere una evaluación por proyecto con parámetros congelados.

## Auditoría de A y B

El [entrenador](../../../../tools/ml6/train_context.py) fijó los presupuestos de seis épocas para continuar un detector eléctrico y ocho para adaptar el YOLO11n COCO a tres clases. Son decisiones experimentales de duración. Los registros muestran exactamente seis y ocho filas y ninguna terminación anticipada. La paciencia era tres. A recuperó el checkpoint de la época cinco y B el de la siete por la validación interna. B también usó mayor tasa inicial y calentamiento. La comparación incluye esas diferencias.

Las dos corridas leyeron el mismo manifiesto de contexto y sus logs de escaneo confirman 1.536 imágenes de entrenamiento, incluidas 268 negativas. Las otras 192 de las 1.728 quedaron en validación. Las 660 antiguas y sus 30 de validación pertenecen al dataset previo. A heredó sus efectos en los pesos iniciales. B inició desde COCO. El dataset antiguo quedó fuera de las dos listas de entrenamiento.

| Medida | A | B |
|---|---:|---:|
| Pérdida de caja en entrenamiento, primera → última | 0,954 → 0,496 | 1,009 → 0,428 |
| Pérdida de caja en validación, penúltima → última | 0,919 → 0,939 | 0,947 → 0,949 |
| mAP50–95, primera → mejor → última | 0,575 → 0,643 → 0,633 | 0,527 → 0,682 → 0,676 |

La divergencia final es leve y dura una época. Sugiere vigilar el sobreajuste. Ambas curvas mejoraban poco antes del límite y permiten probar una ventana más larga con paciencia. Estos datos por sí solos no distinguen entre entrenamiento insuficiente y falta de representatividad de los sintéticos. La caída de B a dos aciertos sobre seis en el control sencillo también aconseja reintroducir ejemplos antiguos. [Curva A](../metricas-contexto/A-curva.csv) · [Curva B](../metricas-contexto/B-curva.csv).

La evaluación original de A y B utilizó segmentos de 640 y umbrales 0,35 / 0,35 / 0,25. Solo el candidato anterior había recibido el barrido anterior de umbrales, geometrías y duplicados. En aquel experimento, los perfiles por clase y uniforme se seleccionaron sobre los 49 centros históricos.

## Método y perfiles

Siete imágenes de desarrollo. Tres históricas, con 49 centros, y cuatro adicionales, con 36 centros, incluida la planta arquitectónica vacía. Se verifican las huellas de las entradas y referencias. Cada predicción se empareja una sola vez con un centro manual de la misma clase dentro de su radio. Las 36 referencias adicionales comprenden 22 luminarias y 14 enchufes. Para cada grupo se calcula F1 micro con todos los conteos y F1 macro promediando las clases presentes en la referencia. Un interruptor espurio en ese segundo grupo cuenta en el micro. Una celda vacía indica denominador cero.

Se ensayaron ocho umbrales por clase, de 0,25 a 0,70, y las siete geometrías del prototipo. Son 3.584 configuraciones por candidato. Se eligió la mayor media de los dos F1 macro de grupo, dando el mismo peso a ambos conjuntos. En caso de empate se prefirieron menos FP arquitectónicos, más aciertos históricos y menor suma de cortes. Se conservan la región exclusiva y NMS global a IoU 0,45. Todos reciben los mismos PNG, las mismas referencias y red de entrada 640 en CPU. También se evaluaron los cinco perfiles con tamaño 768 común para aislar el efecto de la geometría. Los proyectos finales siguen reservados. Estos números miden ajuste sobre desarrollo y pueden ser optimistas.

| Perfil del comparador | Pesos y decisión antes de NMS | Cortes L/E/I | Segmento |
|---|---|---|---|
| Por categoría | Candidato anterior completo | 0,60 / 0,50 / 0,35 | 768 |
| A optimizado | Contexto A completo | 0,45 / 0,60 / 0,60 | 512 |
| B optimizado | Contexto B completo | 0,30 / 0,60 / 0,60 | 512 |
| Especialistas | Luminarias de A, enchufes e interruptores del anterior | 0,45 / 0,50 / 0,35 | A 512, anterior 768 |
| Base + luminarias A | Todas las detecciones del anterior conservan prioridad. Se agregan luminarias de A sin solapamiento redundante | Base 0,60 / 0,50 / 0,35. A luminarias 0,45 | A 512, anterior 768 |

Solape de 128 para los finalistas. El perfil por especialistas filtra la procedencia por categoría antes de la supresión global. El complementario conserva primero las cajas de la base y suprime cualquier adición con IoU superior a 0,45 respecto de una caja conservada. Las coordenadas de la caja elegida y su centro permanecen en píxeles originales. Las decisiones de inferencia dependen de los modelos y de las propuestas. Las etiquetas de proyecto se usan para agrupar resultados. Dos cajas desplazadas con poca intersección todavía pueden representar el mismo símbolo.

## Resultados de desarrollo

| Perfil | Histórico TP/FP/FN | Histórico F1 micro / macro | Adicional TP/FP/FN | Adicional F1 micro / macro | FP arquitectura | CPU histórico / adicional, s | Pico del proceso, MiB |
|---|---|---:|---|---:|---:|---|---:|
| Anterior ajustado | 24/11/25 | 0,571 / 0,694 | 1/12/35 | 0,041 / 0,040 | 4 | 0,473 / 0,195 | 401 |
| A optimizado | 20/14/29 | 0,482 / 0,511 | 12/30/24 | 0,308 / 0,301 | 15 | 0,863 / 0,326 | 400 |
| B optimizado | 13/13/36 | 0,347 / 0,443 | 12/20/24 | 0,353 / 0,325 | 12 | 0,802 / 0,292 | 400 |
| Especialistas | 23/8/26 | 0,575 / 0,691 | 11/19/25 | 0,333 / 0,290 | 9 | 1,316 / 0,503 | 439 |
| Base + luminarias A | 24/17/25 | 0,533 / 0,680 | 10/20/26 | 0,303 / 0,271 | 9 | 1,296 / 0,516 | 438 |

- **Luminarias.** Especialistas reconoce 2 de 10 circulares de la bodega y 8 de 12 rectangulares de la sede. El anterior reconoce 0 y 0. B llega a 9 rectangulares y solo 1 circular. La cobertura de focos circulares requiere más evidencia real.
- **Mandos y enchufes.** Especialistas y el complementario conservan exactamente los conteos históricos del anterior en ambos grupos de componentes, con 6/1/2 en interruptores y 8/1/1 en enchufes. A individual cae a 2/6/6 en interruptores y B a 1/1/7. En la lámina adicional de tomas, especialistas acierta solo 1 de 14. B obtiene 2 con 7 FP.
- **Arquitectura.** Todos dan cero en el control sintético vacío. La planta real con cotas y sanitarios produce entre 4 y 15 falsas alarmas. El anterior conserva ventaja en ese caso. La combinación complementaria añade FP históricos sin ganar aciertos históricos.
- **Sensibilidad.** Con 768 común el perfil por especialistas obtuvo 29/15/20 en histórico pero solo 1/15/35 en adicional. Elegir una geometría usando solo Casa C y Campo Lindo habría ocultado el efecto en las dos fuentes nuevas.

[Precisión, recall, F1 y conteos por grupo, proyecto, plano y clase](metricas.csv) · [Resultados del control común a 768](geometria_comun_768.csv) · [Ejecuciones CPU y memoria](coste.csv) · [Fondos](fondos.csv). El tiempo es la mediana de tres pasadas calientes, incluyendo lectura, inferencia y filtros. Cada perfil se mide en un proceso Windows nuevo, cuatro hilos configurados, con iguales entradas y orden. El pico es el máximo conjunto de trabajo residente del proceso hasta terminar las mediciones, incluidos librerías y carga inicial. Se repite en cada fila del mismo perfil. No equivale al tamaño de los pesos ni a memoria incremental por imagen.

## Uso y reproducción

Abrir `.runtime/inferencia/Abrir_comparador.cmd` y elegir uno de los cinco perfiles. Para revisar las diferencias usar `bodega`, `sede`, `iluminacion-p1` y `arquitectura`. En los combinados el selector de geometría controla A y el anterior conserva 768. En el complementario el control de luminarias modifica el corte de A mientras la base mantiene 0,60 para luminarias.

El barrido completo, los cortes elegidos y las 35 imágenes anotadas están en `.runtime/fusion-geometrias/`. En una copia de experimentación nueva, definir `ML_POC` como en el lanzador, OMP_NUM_THREADS y MKL_NUM_THREADS a 4, y ejecutar `python -m tools.ml6.fusion_eval` desde la raíz en el entorno de inferencia CPU. Para reconstruir el control a 768, añadir la opción --comun-768. Requiere los activos privados, psutil y el conjunto de desarrollo previo. La suite de ML aprobó 65 pruebas. Los cinco perfiles del visor reprodujeron los conteos del evaluador en tres planos cada uno.

## Próximo entrenamiento preparado

Conviene ensayar continuidad desde el candidato anterior con datos combinados, evaluando si las nuevas luminarias se aprenden sin perder los mandos de LAB 5. Se propone un máximo de 24 épocas, paciencia 5, checkpoints cada dos épocas, AdamW a 0,0002, lote 4, semilla 1650616 y los mismos tamaños de imagen y aumentos acotados. Es una hipótesis para una corrida posterior. El criterio de aceptación debe incluir falsas alarmas reales, el control sencillo y recall de mandos y enchufes además de mAP sintético.

La [receta](../../../../tools/ml6/proximo.yaml) y el [preparador](../../../../tools/ml6/prepare_combined.py) dejan una copia privada lista en `.runtime/fusion/combinado`. Hay 2.196 imágenes de entrenamiento (660 + 1.536) y 222 de validación (30 + 192). Se conservaron las particiones y se verificaron los pares PNG/etiqueta y la ausencia de duplicados exactos RGB. Las 30 antiguas comparten generador con escenas antiguas de entrenamiento. Conviene mirar ambos orígenes por separado y la validación real para vigilar ese sesgo. Para reconstruir solo la configuración y el dataset ejecutar `python -m tools.ml6.prepare_combined` en una copia nueva. La huella SHA-256 del manifiesto de nombres, particiones, píxeles y etiquetas es `90ea26f9b287e2c937ee9f53b47829be9151e6c33273332f26a8e4319ffbcc6e`. El archivo privado `train.yaml` contiene las rutas resueltas para el equipo. En esta etapa solo se preparó la corrida.
