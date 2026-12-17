# T18 · YOLO11n combinado en desarrollo

17 de diciembre de 2026 · Base e431737 · Solo laboratorio local de ML

**Pasar a evaluación independiente con dos candidatos congelados y un control.** Priorizar **Combinado · tomas 768** por requerir un solo archivo de pesos. Contrastar con **Especialistas L+I**, que lidera ambos F1 agregados. Mantener el publicado como control. La diferencia entre los dos candidatos es de un acierto y una falsa alarma. Con cuatro proyectos y solo ocho interruptores, la ventaja es demasiado pequeña para decidir una sustitución. Ninguno permite una cubicación sin revisión.

## Comparación de los siete planos

Las tres primeras columnas numéricas indican aciertos / falsas alarmas / omisiones. Las tasas usan los 85 centros. Arquitectura muestra FP incluidos en el grupo adicional. El control vacío sintético dio cero con los 13 perfiles. [Métricas por grupo, proyecto, plano y categoría](metricas.csv) · [Costes y repeticiones](coste.csv) · [Configuraciones por perfil](perfiles.json) · [Pasadas por categoría](../../../../tools/ml6/fusion.py).

| Perfil | Histórico 49 | Adicional 36 | Ambos 85 | Precisión | Recall | F1 micro | F1 macro | Arquitectura | CPU s | MiB |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| inicial | 26/7/23 | 5/35/31 | 31/42/54 | 0,425 | 0,365 | 0,392 | 0,461 | 14 | 0,62 | 400 |
| ajustado | 25/4/24 | 5/31/31 | 30/35/55 | 0,462 | 0,353 | 0,400 | 0,540 | 12 | 0,57 | 400 |
| pequenos | 23/17/26 | 15/48/21 | 38/65/47 | 0,369 | 0,447 | 0,404 | 0,466 | 25 | 0,99 | 401 |
| multiescala | 27/19/22 | 15/52/21 | 42/71/43 | 0,372 | 0,494 | 0,424 | 0,490 | 27 | 1,25 | 414 |
| publicado | 19/85/30 | 1/13/35 | 20/98/65 | 0,169 | 0,235 | 0,197 | 0,182 | 6 | 0,59 | 405 |
| anterior | 24/11/25 | 1/12/35 | 25/23/60 | 0,521 | 0,294 | 0,376 | 0,466 | 4 | 0,58 | 401 |
| contexto-A | 20/14/29 | 12/30/24 | 32/44/53 | 0,421 | 0,376 | 0,398 | 0,351 | 15 | 0,98 | 400 |
| contexto-B | 13/13/36 | 12/20/24 | 25/33/60 | 0,431 | 0,294 | 0,350 | 0,323 | 12 | 0,98 | 400 |
| especialistas | 23/8/26 | 11/19/25 | 34/27/51 | 0,557 | 0,400 | 0,466 | 0,535 | 9 | 1,56 | 437 |
| especialistas-I | 24/7/25 | 11/18/25 | 35/25/50 | 0,583 | 0,412 | 0,483 | 0,596 | 9 | 2,18 | 465 |
| especialistas-LI | 27/7/22 | 10/18/26 | 37/25/48 | 0,597 | 0,435 | 0,503 | 0,608 | 9 | 2,45 | 452 |
| por-clase | 28/6/21 | 12/36/24 | 40/42/45 | 0,488 | 0,471 | 0,479 | 0,595 | 15 | 1,80 | 414 |
| por-clase-768 | 26/5/23 | 10/21/26 | 36/26/49 | 0,581 | 0,424 | 0,490 | 0,592 | 9 | 2,30 | 413 |

Los cinco perfiles de referencia se volvieron a ejecutar. `anterior` es el candidato ajustado por categoría. A y B son los dos modelos de contexto con sus propios ajustes de inferencia. El perfil `inicial` utiliza el nuevo best.pt sin cambiar geometría ni cortes de la aplicación. Se calibró antes de probar las alternativas.

- **Interruptores.** A 640, elevar su umbral a 0,60 llevó 8/7/0 a 7/0/1 y dejó los demás cortes en 0,35. Cambiar únicamente los interruptores del perfil Especialistas por los del combinado dio `especialistas-I`. Mejoró el F1 micro de 0,466 a 0,483, con tres redes.
- **Luminarias.** A 512 (`pequenos`) hubo 18/9/36. Añadir una pasada a 1.280 dio 21/13/33, pero la multiescala para todas las clases produjo 54 falsos enchufes. Se restringió a luces. `especialistas-LI` usa el combinado para luminarias e interruptores y el anterior para enchufes a 768. El filtrado por procedencia precede a la supresión entre clases.
- **Una sola red.** `por-clase` usa el combinado para todo, con luces a 512 + 1.280 y tomas e interruptores a 640. Tras observar 28 falsos enchufes se hizo un último control a 768 y 0,50 para esa categoría. `por-clase-768` bajó a 12 falsos enchufes a costa de cuatro aciertos. Tanto este perfil como Especialistas L+I requieren cuatro pasadas y comparten cortes 0,35 / 0,50 / 0,60. La única diferencia es el peso para tomas.

| Categoría | Combinado · tomas 768 | Especialistas L+I |
|---|---|---|
| Luminarias | 21/14/33 | 21/14/33 |
| Enchufes | 8/12/15 | 9/11/14 |
| Interruptores | 7/0/1 | 7/0/1 |

Ambos aciertan 5 de 26 en Campo Lindo, 0 de 10 en Bodega, 9 de 12 en Sede y 1 de 14 en tomas. En Casa C logran 21 y 22 de 23 respectivamente. En la arquitectura vacía aparecen nueve detecciones espurias en ambos. Las dificultades con rectángulos, focos pixelados y tomas pequeñas persisten. El ajuste a 640 ya recuperaba los 23 de Casa C, pero solo 5 de las 36 referencias adicionales. La comparación definitiva debe mantener fijos los perfiles por proyecto y registrar falsas alarmas sobre fondos sin instalaciones. La reserva permanece sin evaluar.

## Entrenamiento

Se activó la parada temprana en la época 22 por cinco épocas sin mejora desde la 17. La ejecución duró 1.862,63 s, con pico de memoria CUDA asignada de 1.215 MiB y reservada de 1.584 MiB. Son estadísticas del asignador de PyTorch, independientes de los picos de proceso en CPU de la tabla. Se guardaron best.pt, last.pt y once checkpoints periódicos por separado. [Curva y pérdidas completas](curva.csv) · [Huellas y versiones](entrenamiento.json).

| Época | Caja train | Caja val | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|
| 1 | 0,848 | 0,911 | 0,860 | 0,637 |
| 10 | 0,462 | 0,708 | 0,935 | 0,759 |
| 17 | 0,406 | 0,706 | 0,939 | 0,767 |
| 22 | 0,387 | 0,730 | 0,940 | 0,762 |

La mejora inicial se aplana. La última caída de validación mientras sigue bajando la pérdida de entrenamiento es compatible con sobreajuste leve. Se evaluó best.pt. La última época queda disponible en el visor para inspección, fuera de la selección.

## Inventario y separación

Se mantuvieron los conjuntos de `proximo.yaml` preparados en e431737. El candidato anterior `last.pt` aportó la inicialización. El optimizador se creó de nuevo. Solo se utilizó la GTX 1650 para entrenar, con imágenes de 640 px, lote 4, AdamW, tasa inicial 0,0002, semilla 1650616, sin AMP, máximo 24 épocas y paciencia 5.

| Partición | Legado | Contexto | Total | Vacías incluidas | L / E / I |
|---|---:|---:|---:|---:|---:|
| Entrenamiento | 660 | 1.536 | 2.196 | 412 | 5.107 / 5.059 / 5.119 |
| Validación interna | 30 | 192 | 222 | 35 | 471 / 477 / 471 |

Se verificaron el manifiesto aprobado, los SHA-256 de RGB decodificado y las etiquetas. Las 2.418 escenas resultaron distintas. Se compararon los 487.512 pares entre particiones en gris a 96 × 96, con correlación normalizada sobre ocho giros y reflejos. La máxima fue 0,404. Una inspección visual de los 16 pares más cercanos mostró distribuciones y posiciones diferentes. Tampoco coincidieron las semillas de contexto y las 192 galerías quedaron en validación. Los 30 casos antiguos comparten generador con parte del entrenamiento. Los elementos gráficos y estilos se repiten. La comprobación detecta duplicados de escena y transformaciones simples, pero no descarta todo recorte, desplazamiento o semejanza local posible. Por eso la validación sintética sirve para elegir el checkpoint y no acredita generalización a obras nuevas.

## Escala y contraste

[Distribuciones por variante](escalas.csv). Se midieron las 15.285 cajas del entrenamiento antes del aumento de escala. Las referencias reales solo tienen centros y radios de emparejamiento. Las dimensiones reales son estimaciones típicas por forma sobre recortes con marcas cada 10 px, sin contar texto ni tendidos. Se mantienen fuera del detector. El radio de tolerancia no representa el tamaño del símbolo.

| Muestra | Tamaño aproximado en px | Hallazgo frente al entrenamiento |
|---|---|---|
| Campo Lindo, 2.280 × 1.065 | Fluorescente 25 × 135, interruptor 40 × 54 | El largo supera el p90 de paneles (77,5). Rótulos y líneas se cruzan con el contorno. Los interruptores son grandes y de trazo grueso. |
| Casa C, 1.639 × 1.585 y 1.639 × 1.615 | Cruz con o sin centro 36 × 36, enchufe 29 × 38, interruptor 25 × 36 | La cruz supera la mediana de 23,5 del centro sintético. Los enchufes están cerca del extremo alto y los interruptores de trazo fino se mezclan con muros y letras. |
| Bodega USM, 875 × 414 | Foco circular 25 × 25 | Escala cercana al aro con cruz (24). Rojo pixelado con poco detalle y contraste bajo. |
| Sede La Primavera, 459 × 722 | Rectangular 10 × 53 | Paneles más delgados que la mediana sintética de 15 × 59 y con líneas fragmentadas. |
| Tomas La Primavera, 1.072 × 884 | Enchufe adosado 16 × 16 | Inferior al p10 del lado largo de enchufes (17,5). Hay pares a ambos lados del muro. |

Las entradas se rasterizaron a 300 dpi. En Casa C el PNG declara 96 dpi, mientras el script original aplica una matriz de 300/72. Se respetaron los píxeles originales. El contraste local P95−P5 en gris es 136,5 en Bodega frente a 223 en luminarias de entrenamiento. La mediana de las longitudes de trazos oscuros horizontales y verticales es 5 px en Campo Lindo, 2 en Sede y 12 en Bodega frente a 2 en luminarias sintéticas. Es una medida aparente afectada por rellenos, muros y cables. El reescalado no reconstruye detalle perdido.

## Protocolo de desarrollo

Se conservaron las [referencias y el criterio de emparejamiento](../fusion/README.md). El grupo histórico contiene Casa C P1 y Campo Lindo (49). El adicional incluye Bodega, Sede, tomas y arquitectura vacía (36). Un acierto requiere la misma categoría y proximidad al centro con asignación uno a uno. Se suman TP, FP y FN antes de calcular precisión, recall y F1 micro. El macro promedia las categorías con referencias en el grupo. En el adicional faltan interruptores, cuyos FP sí penalizan el micro. Los denominadores nulos se dejan en blanco.

Primero se mide el mejor checkpoint sintético a 640 con cortes L/E/I de 0,35 / 0,35 / 0,25. Después, [36 combinaciones](calibracion.csv) reutilizan propuestas de 640. Se maximiza el promedio de los dos F1 macro de grupo. En empate se favorecen menos FP en arquitectura, más aciertos históricos y menor suma de umbrales, igual que en la comparación anterior. Con los cortes fijos se contrasta 512 solo con 512 + 1.280. El efecto sobre la escala de entrada es ×1,25 y ×0,5. Se aplica región exclusiva por pasada y supresión global entre categorías con IoU 0,45 tras reunir cajas en píxeles originales. El solape es 128. Cajas muy desplazadas o de tamaños dispares aún pueden duplicarse.

Cada perfil corre en un proceso CPU independiente con cuatro hilos, calentamiento en el sintético sencillo y tres recorridos idénticos de los siete PNG. Se verifica igualdad de predicciones. El tiempo mediano incluye lectura, segmentación, inferencia y filtrado, excluye carga de pesos, anotación y cálculo de métricas. El pico de memoria es el máximo del proceso Windows observado al terminar los recorridos. Se controla por separado el sintético vacío. Los mismos 85 centros sirven para ajustar y comparar, por lo que los resultados son exploratorios.

## Revisión local y reproducción

1. Abrir `.runtime/inferencia/Abrir_comparador.cmd`. Elegir un plano y el perfil **Combinado · tomas 768** o **Especialistas L+I**. El selector de segmento de estos perfiles controla la primera pasada de luminarias. Las demás pasadas quedan fijas. Mover los umbrales cambia únicamente la vista.
2. Abrir `.runtime/fusion/combinado/runs/index.html` para contrastar los perfiles sobre el mismo plano y revisar las curvas. Bajo `runs/evaluacion/<perfil>` se conservan las 91 anotaciones PNG y sus JSON. Los archivos de terceros, recortes, pesos y rutas de ejecución permanecen fuera de Git.
3. Para reproducir las mediciones en otra copia con los insumos privados de desarrollo, usar Python 3.12, PyTorch CPU 2.15.0, Ultralytics 8.4.222 y los entornos anteriores. Definir `ML_POC` apuntando al prototipo, `PYTHONPATH` en la raíz del repositorio, `OMP_NUM_THREADS` y `MKL_NUM_THREADS` en 4. Se requieren las mismas huellas de pesos y datos y una carpeta de evaluación nueva.

```powershell
python -m tools.ml6.combined_eval
python -m tools.ml6.combined_eval --alternativas
python -m tools.ml6.combined_report
python -m tools.ml6.compare
python -m pytest tests -q -rs
```

La auditoría sin entrenamiento se ejecuta con `python -m tools.ml6.train_combined`. Para reconstruir el inventario en un destino vacío se usa `tools.ml6.prepare_combined` antes de la auditoría. El entrenamiento realizado utilizó `tools.ml6.train_combined --train` con PyTorch 2.7.1+cu126 en el entorno CUDA, con el directorio de paquetes del entorno CPU al final de la búsqueda para resolver PyYAML. El lanzador rechaza una carpeta de corrida existente. La medición de escalas se genera con `python -m tools.ml6.scale_study` en un destino sin escalas.csv.

**Verificación local.** Pasaron 74 pruebas y 52 subpruebas en el entorno de CPU con los adaptadores instalados. Dos pruebas requieren los resultados privados para ejecutarse. Se cotejaron las cajas y confianzas del visor con las predicciones archivadas de Campo Lindo para los 13 perfiles, se cargó la última época y se probaron los selectores de planos y perfiles del HTML en Edge. Se verificaron las siete huellas de pesos. La aplicación conserva su detector publicado.
