# Revisión manual de inferencia · 16/12/2026

T18 · RF-04/05, RNF-01/02 · [Protocolo fijado antes del barrido](inferencia.md) · [Adaptadores y fuentes](adaptadores.md)

**Decisión pendiente de revisión humana.** La geometría de 768 px y los cortes por clase reducen el ruido del candidato, especialmente en el escaneo. Recuperan 22 de 23 componentes en Casa C y solo 2 de 26 en el sector escolar. En el agregado se pierden seis aciertos frente al candidato sin ajustar. Ninguna configuración justifica todavía un conteo automático sin revisión.

## Cómo comparar mañana

1. En el explorador, desde la raíz del repositorio, abrir `.runtime/inferencia/index.html` para revisar 18 imágenes anotadas. En el informe, el verde indica aciertos, el magenta falsas alarmas y los círculos rojos omisiones. Las imágenes enlazan al PNG en resolución original.
2. Hacer doble clic en `.runtime/inferencia/Abrir_comparador.cmd`. El lanzador privado ya apunta al entorno de CPU. Para iniciarlo en otro equipo se necesita Python 3.12 con Tk, el entorno del detector y los activos privados. Establecer `ML_POC` en la carpeta de experimentos y ejecutar `python -m tools.ml6.compare` desde la raíz. No requiere servicios.
3. Elegir `iluminacion-p1` y alternar **Base publicada**, **Candidato sin ajuste**, **Uniforme** y **Por categoría**. En este último se esperan 12/12 y cero FP. El campo de configuración rápida queda vacío al personalizar. Los colores de las cajas corresponden a las tres categorías de la barra lateral. Cruz violeta para FP y anillo rojo para omisiones.
4. Revisar `enchufes-p1`. Con el perfil por clase, 11 cajas para 11 referencias esconden una flecha confundida con interruptor y un enchufe omitido. Usar rueda y arrastre. Cambiar entre best y last mantiene las cajas. Revisar `sector` antes de decidir. El perfil por categoría deja 24 omisiones.
5. Mover cada umbral entre 0,25 y 0,95 o vincularlos. Umbrales y supresión se aplican sobre propuestas ya calculadas. El tiempo de la vista corresponde a la carga del PNG y generación de propuestas, sin carga de pesos. Cambiar geometría o pesos vuelve a procesar el archivo. **Ejecutar de nuevo** permite repetir. Los perfiles no modifican la aplicación.
6. Revisar también los cinco controles sintéticos. En archivos PNG/JPG ajenos al catálogo se muestran cantidades sin inventar aciertos. Los casos retenidos conocidos se bloquean por SHA-256 y la carpeta de reserva por ruta. No abrir otras copias, recomprimirlas ni usar nuevos proyectos para decidir los cortes.

## Comparación

Validación de desarrollo a 300 dpi. 49 referencias manuales en tres imágenes de dos proyectos. Se conservaron fuera del barrido Casa C P2, Paine, Peralillo y Araucanía. Los resultados externos anteriores permanecen en el [informe histórico](README.md). Los nuevos recortes no se usaron para inferencia. Casa C P1 tiene afinidad con los símbolos de entrenamiento. Los 15.360 perfiles sobre tan pocos ejemplos favorecen el sobreajuste a validación.

| Pesos y perfil | TP | FP | FN | Precisión | Recall | F1 micro | F1 macro | CPU total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Publicado, original | 19 | 85 | 30 | 0,183 | 0,388 | 0,248 | 0,220 | 0,479 |
| Publicado, uniforme a 0,70 y escala 125 % | 18 | 17 | 31 | 0,514 | 0,367 | 0,429 | 0,427 | 0,960 |
| Publicado, 512 y 0,70 / 0,70 / 0,45 | 20 | 23 | 29 | 0,465 | 0,408 | 0,435 | 0,445 | 0,826 |
| last / best, original | 30 | 49 | 19 | 0,380 | 0,612 | 0,469 | 0,525 | 0,488 / 0,472 |
| last / best, 768 y uniforme a 0,50 | 24 | 13 | 25 | 0,649 | 0,490 | 0,558 | 0,689 | 0,481 / 0,466 |
| last / best, 768 y 0,60 / 0,50 / 0,35 | 24 | 11 | 25 | 0,686 | 0,490 | 0,571 | 0,694 | 0,476 / 0,478 |

Los cortes siguen el orden luminarias, enchufes, interruptores. Original significa segmentos de 640, solape 128 y 0,35 / 0,35 / 0,25. Todos los finalistas usan región exclusiva, NMS entre clases a IoU 0,45 y solape 128. La red recibe 640. Las escalas cambian el raster con Lanczos y las cajas vuelven a coordenadas originales. Se preservan los pesos. La huella de tensores por nombre y bytes contiguos de ambos candidatos es `f96385b1a59f44578f0f75ad224d120232ae1d382142d9f337c2eb9e721de43f`. Coincidieron todas las propuestas de las siete geometrías y las métricas de sus 5.120 pares de configuraciones. Los hashes de archivo se verifican por separado en [inference.py](../../../tools/ml6/inference.py).

### Candidato por categoría

| Clase | TP | FP | FN | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Luminaria | 10 | 9 | 22 | 0,526 | 0,313 | 0,392 |
| Enchufe | 8 | 1 | 1 | 0,889 | 0,889 | 0,889 |
| Interruptor | 6 | 1 | 2 | 0,857 | 0,750 | 0,800 |

Todas las omisiones de luminarias son del sector escolar. La referencia de enchufes se concentra en una sola lámina. El salto de 49 a 11 FP combina geometría y cortes. Frente a 0,50 uniforme en 768, el beneficio de usar tres umbrales se limita a dos FP menos, sin cambio en el total de aciertos. Si importa más el F1 micro, la escala 2/3 con segmentos 640 y cortes 0,60 / 0,35 / 0,35 consigue 24 TP, 10 FP y 25 FN, micro 0,578 y macro 0,683. Si importa la cobertura, conservar el candidato original como contraste.

### Efectos aislados con last

| Variante con los cortes originales | TP | FP | FN | F1 micro | CPU reconstruida (s) |
|---|---:|---:|---:|---:|---:|
| Original | 30 | 49 | 19 | 0,469 | 0,460 |
| Escala 2/3 | 25 | 25 | 24 | 0,505 | 0,328 |
| Escala 1,25 | 31 | 57 | 18 | 0,453 | 0,964 |
| Segmentos 512 | 30 | 58 | 19 | 0,438 | 0,820 |
| Segmentos 768 | 27 | 30 | 22 | 0,509 | 0,449 |
| Solape nominal 0 | 29 | 50 | 20 | 0,453 | 0,436 |
| Solape 256 | 29 | 49 | 20 | 0,457 | 0,828 |
| Solo NMS | 29 | 72 | 20 | 0,387 | 0,461 |
| Solo región exclusiva | 30 | 49 | 19 | 0,469 | 0,459 |
| Sin región ni NMS global | 30 | 114 | 19 | 0,311 | 0,459 |

Incluso con solape nominal cero, el último segmento puede superponerse para cubrir el borde. El mayor efecto sobre duplicados vino de asignar a cada centro un único segmento. NMS global dejó los mismos totales que región sola en el control. Se mantiene para la revisión. La supresión interna de YOLO siempre permanece activa.

## Evidencia y reproducción

- [54 contrastes](inferencia/contrastes.csv) con los ocho cortes uniformes en geometría original y diez controles por modelo. [Finalistas y métricas por clase](inferencia/winners.csv), [desglose por imagen](inferencia/validation.csv), [tiempos directos](inferencia/timings.csv) y [conteos sintéticos](inferencia/controls.csv). Las celdas vacías indican denominador cero. F1 micro se calcula después de sumar TP, FP y FN. F1 macro promedia las tres clases. Las referencias reales usan asignación uno a uno por clase y radio manual. Los sintéticos del visor conservan IoU ≥ 0,30 del LAB 5.
- `.runtime/inferencia/results/grid.csv` conserva cada combinación de 8³ umbrales por 10 condiciones y 3 modelos. Siete geometrías con ambas supresiones y tres variantes adicionales de filtrado en geometría original. No se probaron todas las interacciones de geometría. La columna `seconds` suma la generación de propuestas de los tres PNG una vez por modelo y geometría y el tiempo de filtrar cada combinación. No equivale a 15.360 ejecuciones independientes de la red.
- Para cada uno de los nueve finalistas se midieron tres pasadas completas de los tres PNG con modelo caliente, cuatro hilos configurados, sin incluir puntuación, carga de pesos, PDF ni escritura de imágenes. Se comprobó igualdad entre repeticiones y totales frente a la caché. El perfil publicado original reprodujo el contrato de `detect` en las tres imágenes.
- Los perfiles por clase de ambos candidatos dan 2/2/2 en el control sencillo y cero en el vacío. En `03_muchos_componentes` producen 10/8/5 y en `05_distractores` 2/0/2. El candidato sin ajuste da 10/8/6 y 2/2/2. Los conteos no prueban por sí solos correspondencia espacial.
- En una copia nueva con las mismas fuentes privadas, huellas, entorno y rutas relativas, ejecutar en orden los comandos siguientes. Los directorios de salida deben ser nuevos. Para revisar los archivos ya producidos basta con el visor.

```powershell
$env:OMP_NUM_THREADS = "4"
$env:MKL_NUM_THREADS = "4"
python -m tools.ml6.sweep collect "$env:ML_POC"
python -m tools.ml6.sweep sweep
python -m tools.ml6.review "$env:ML_POC"
python -m tools.ml6.backgrounds
python -m pytest tests -q -rs
```

## Falsas alarmas y negativos difíciles

Clasificación visual aproximada según el centro señalado. Una coincidencia visual no demuestra la causa de la predicción. Las dos filas pueden repetir lugares. No sumarlas como errores únicos.

| last | Fondo tenue o escaneo | Trazos, encuentros y detalles | Texto y cotas | Flechas |
|---|---:|---:|---:|---:|
| Original | 18 | 15 | 12 | 4 |
| Por clase | 8 | 2 | 0 | 1 |

En `.runtime/inferencia/review/` se conservan `contacto.png`, `motivos.csv` y 60 recortes con posición y confianza. Hay 29 recortes con referencias en el entorno. Todos quedan en cuarentena, sin etiquetas de entrenamiento, para evitar fuga de validación. En la planta residencial se repite una flecha de circuito. En el escaneo predominan las detecciones de luminaria en zonas de poco contraste.

[Generador separado](../../../tools/ml6/backgrounds.py) de 30 fondos propios sin símbolos eléctricos. Cada motivo tiene seis variantes. Tras congelar los resultados, 14 imágenes generaron FP con el candidato en ambos perfiles. Con los cortes por clase se observaron 42 FP sobre muros achurados, 19 en flechas y 4 en cotas. Los textos aislados y el fondo simple no reprodujeron los errores del escaneo. Se verificó igualdad de píxeles de los 30 ejemplos regenerados. Conservar las 14 imágenes difíciles de `.runtime/inferencia/negativos-sinteticos/control.csv` como propuestas para un ciclo futuro. No se incorporó ninguna imagen al entrenamiento.

## Verificación

50 pruebas de ML aprobadas sin omisiones, incluidas 8 de inferencia y 3 del comparador. Una prueba nueva pasó una referencia como predicción sin confianza y falló. Se corrigió el dato de prueba y se repitió la suite completa. El visor se probó en una ventana oculta con inferencia real, cambios de perfil, tres pesos, umbrales vinculados, zoom, controles sencillo y vacío, planos de desarrollo y rechazo de reserva. Falta la revisión visual del usuario y su elección. No hay cambios de servicio ni de modelo.
