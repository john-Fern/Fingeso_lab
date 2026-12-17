# T18 · Entrenamiento con contexto arquitectónico

16 de diciembre de 2026 · RF-04, RF-05, RNF-01/02 · Punto de partida 7f443b9.

## Protocolo de comparación

Se conservan los tres archivos de pesos de la etapa anterior y sus verificaciones SHA-256. Este ensayo usa exactamente las categorías luminaria, enchufe e interruptor. Los nuevos pesos quedan en `.runtime/contexto/`. El servicio mantiene su modelo y sus parámetros.

1. Entrenar A desde el último candidato anterior y B desde YOLO11n COCO. Elegir el `best.pt` de cada corrida mediante la validación sintética de Ultralytics. Conservar también el último y los checkpoints intermedios. No utilizar la evaluación real durante el ajuste de pesos.
2. Comparar publicado, candidato anterior, A y B con escala 1, red y segmentos de 640 px, solape 128, cortes 0,35 / 0,35 / 0,25, región exclusiva y NMS global a IoU 0,45. Incluir por separado la alternativa anterior con 768 px y 0,60 / 0,50 / 0,35. Sin calibración adicional. Mismo lector y misma CPU, tiempos en caliente sin escritura de imágenes ni carga de pesos.
3. Mantener como comparación principal el desarrollo histórico de 49 símbolos en Casa C P1 y Campo Lindo, según el [protocolo anterior](inferencia.md). Elegir para **revisión** por F1 macro en ese desarrollo, desempatar por menos FP y luego por F1 micro. Revisar regresiones por categoría, falsos positivos arquitectónicos y comportamiento en las fuentes nuevas antes de recomendar cambios. No decidir un reemplazo automático.
4. Informar aparte cuatro recortes adicionales de desarrollo, con 36 centros manuales y una planta sin componentes. Las leyendas de estas fuentes ya se estudiaron. Tampoco constituyen una prueba externa. No mezclar los resultados reales con los sintéticos.
5. Excluir Casa C P2, Paine, Peralillo, Araucanía, Casa E, Isabel la Católica y Fernando Durán. No usar los 60 falsos positivos recortados como píxeles de entrenamiento. Sus motivos inspiran negativos de generación propia.

## Leyendas contrastadas y uso

El generador dibuja formas propias a partir de convenciones observadas. No incrusta las láminas, sus recortes ni texto extraído. Los nombres de variante indican familias visuales, sin clasificar circuitos, potencias, cantidades de módulos ni asignar subtipos al usuario. No generalizar el significado de un símbolo de un proyectista a otro.

| Fuente revisada | Uso y decisión |
|---|---|
| [SEC, RIC 18, anexo 18.3, pp. 13–14](https://www.sec.cl/sitio-web/wp-content/uploads/2021/01/RIC-N18-Presentacion-de-Proyectos.pdf#page=13) | Figuras 3.13–3.18 para tomas y fuerza, 3.22–3.25 para uno a tres efectos y combinación, 3.39, 3.43, 3.44 y 3.47 para puntos de luz y aplique. Se excluyen mandos mixtos, cajas y timbres. |
| [Sede vecinal La Primavera, Pudahuel, MINVU, p. 22](https://documentos.minvu.cl/regionXIII/seremi/oficios/Documentos/5624%2016%2011%202015.pdf#page=22) | Leyenda de luminarias rectangulares segmentadas, plafonier, círculos, tomas dobles abiertas y rellenas de fuerza y dos mandos. Fuente de estilos de entrenamiento. Solo los recortes de planta se usan como desarrollo real. |
| [Bodega y oficinas, USM, pp. 50–51, fig. 3-5](https://repositorio.usm.cl/server/api/core/bitstreams/fd20d8ad-ee6c-4a5a-bcaf-12ff05e7a004/content#page=51) | Estilo reservado a validación sintética. Focos circulares de aro, cruz o radios, tomas con uno a tres trazos y mandos inclinados. La toma triple se valida sin haberla incorporado como plantilla de entrenamiento. Se excluyen extractor, caja de distribución y número de circuito. |
| [Casa C, leyenda histórica](https://demoinmobiliaria.cl/storage/2025/03/ELEC-PL-03-AS-BUILT-IL-EN-C.C-Y-E.U-CASA-TIPO-C.pdf) | Centro con punto, aplique mural, semicírculos próximos a círculos y mandos. Referencia residencial conocida. No se utilizaron otras viviendas del proyecto. |
| [MINVU Biobío, p. 35](https://documentos.minvu.cl/regionVIII/seremi/circulares/Documentos/RES%20EXE%20127%2022.09.2016.pdf#page=35) y [MOP 117495](https://aph.mop.gob.cl/wp-content/plugins/planimetria/inc/pdf/117495.pdf) | La primera leyenda es insuficientemente legible y la segunda lámina se centra en alimentadores. Excluidas. No se obtuvo una nueva leyenda escolar legible independiente de las reservas. El contexto de aulas se simula. |

Consultas del 16/12/2026. No se comprobó una autorización de redistribución de terceros. Archivos y referencias manuales solo en local. En `.runtime/contexto/fuentes` se registran URL y huellas. No subir salidas privadas, archivos con rutas, pesos nuevos ni documentos de terceros. Para cualquier distribución futura revisar permisos de las fuentes, el modelo base y Ultralytics.

## Referencias adicionales

Regiones en puntos desde la esquina superior izquierda de la página mostrada, 300 dpi. Se cotejó cada centro antes de inferencia. Los radios toleran la imprecisión de la digitalización. El emparejamiento por categoría es uno a uno. Los textos, cajas de conexión y flechas quedan sin etiquetar.

| Recorte | Documento y región | Referencias |
|---|---|---|
| bodega | USM p. 50, 210,304,420,403 | Dos filas de cinco focos. Radio 18 px. Por la pixelación solo se evalúa la familia circular, sin distinguir potencia. |
| sede | MINVU p. 22, 217,430,327,603 | Doce luminarias rectangulares de la sala. Radio 24 px. |
| tomas | MINVU p. 22, 83,175,340,387 | Catorce tomas por símbolo, incluidas dos rellenas. Radio 14 px. |
| arquitectura | MINVU p. 22, 78,635,344,875 | Planta de arquitectura con baños, cotas, muros y vanos. Cero componentes eléctricos. |

El manifiesto local de los cuatro recortes y sus PNG se verifica antes de usarlos. En el desarrollo histórico se revisaron visualmente los ocho mandos con líneas y muros cercanos. Para aislar el efecto de símbolos adosados se informa también el resultado en los accesos sintéticos.

## Conjunto generado

[Generador](../../../tools/ml6/context.py) · [Auditoría](../../../tools/ml6/context_audit.py) · [Pruebas](../../../tests/test_ml6_contexto.py)

| Grupo | PNG | Sin componentes | Escaneo simulado | Luminarias | Enchufes | Interruptores |
|---|---:|---:|---:|---:|---:|---:|
| Entrenamiento | 1.536 | 268 | 618 | 3.349 | 3.295 | 3.349 |
| Validación | 192 | 32 | 77 | 390 | 396 | 390 |
| Total | 1.728 | 300 | 695 | 3.739 | 3.691 | 3.739 |

Se dibuja a doble tamaño y se reduce a 640 px. Los trazos limpios simulan planos vectoriales. El segundo acabado introduce desenfoque, ruido y compresión JPEG antes de guardar como PNG. Muros simples, dobles o achurados, arcos de puertas, ventanas, mobiliario y sanitarios proporcionan contexto. Los centros ocupan zonas interiores, las tomas se acercan al muro y los mandos se sitúan junto a los accesos. Las canalizaciones, letras, cotas y alturas pueden cruzar la tinta. Cada imagen se gira junto con sus cajas. No se emplean píxeles de los planos reales.

- **Separación.** Entrenamiento con dos recintos, planta de cuatro recintos, planta en L o con divisorias desplazadas. Validación con tres recintos y galería, otra semilla y símbolos derivados de la leyenda USM. Hay 19 nombres de variante en entrenamiento y 9 en validación. Dos nombres de toma doble y fuerza doble producen la misma máscara básica según la leyenda, por lo que existen 27 máscaras diferentes a grosor fijo. El generador y algunas primitivas son comunes. Una galería sintética no sustituye una escuela real.
- **Negativos.** Incluyen puertas, ventanas, flechas, círculos con números, intersecciones, textos, tramas y cotas. La auditoría reconstruyó 286 fondos bloqueando toda llamada al dibujante de símbolos eléctricos. Para los 14 restantes contrastó sus píxeles con los fondos procedurales que habían generado errores en la etapa anterior. Son 1.714 escenas de nueva composición más esos 14 controles incorporados solo en entrenamiento.
- **Integridad.** Se comprobaron clase, caja normalizada, tinta en la caja y correspondencia con los metadatos de los 11.169 objetos. Sin duplicados por SHA-256. Distancia mínima entre grupos de 49 bits en una huella horizontal de 256 bits. Es una detección de similitud aproximada y no descarta todo parecido. La revisión visual es muestral. El visor local permite recorrer todas las imágenes con las cajas activadas o desactivadas.
- **Limitaciones de dominio.** Los puntos de instalación siguen una distribución más regular que en proyectos reales. Las imágenes de color se han evaluado sin convertirlas a gris para imitar la entrada de la aplicación. Las etiquetas sintéticas no incluyen cajas eléctricas, circuitos ni nuevas clases. La validación del detector se hace a IoU 0,30 y clase para el conjunto sintético en CPU, con el mismo emparejador de los controles del LAB 5. Las métricas internas del entrenamiento emplean los criterios estándar de Ultralytics.

## Entrenamiento y reproducción

[Entrenador](../../../tools/ml6/train_context.py) · [Evaluador](../../../tools/ml6/context_eval.py) · [Informe](../../../tools/ml6/context_report.py)

Se usó Windows con Python 3.12.10, GTX 1650 de 4 GiB, PyTorch 2.7.1+cu126, Ultralytics 8.4.222, NumPy 2.5.4 y Pillow 13.0.0. Las dependencias de GPU son privadas y no forman parte de la aplicación. Se configuró AdamW con peso de regularización 0,0005, tasa final relativa 0,2 y semilla 1650616. Resolución 640, lote 4, sin AMP, sin caché de imágenes, sin mosaico y sin procesos auxiliares de lectura. Se permiten pequeños cambios de escala, traslación y brillo. Se guardan best, last y checkpoints cada dos épocas según el índice de Ultralytics. Parada temprana tras tres épocas sin progreso. En caso de falta de memoria se conserva el intento y se reintenta con lote 2 y luego 1. No se reintentan otros errores.

- Piloto desde el candidato, una época con 96 escenas y 24 de validación. Duró 10,44 s y alcanzó un máximo de 1.087.767.040 bytes asignados por PyTorch. El piloto no se usó como punto de partida de A ni B.
- A continúa desde el candidato verificado anterior con tasa inicial 0,00025 y hasta seis épocas. B parte del YOLO11n estándar COCO disponible localmente, con tasa 0,0007, calentamiento de media época y hasta ocho épocas. Los calendarios distintos evalúan dos estrategias prácticas. No puede atribuirse toda diferencia exclusivamente a los pesos iniciales.
- La medición final reutiliza el entorno CPU de la etapa anterior. Los tiempos incluyen lectura, segmentación, red y filtrado. Se excluyen carga de pesos, escritura y puntuación. Se comprueba estabilidad entre tres pasadas de cada grupo real. La validación sintética CPU se mide en una pasada por perfil.

### Repetición controlada

Los resultados existentes se revisan sin iniciar entrenamiento. Para reproducir en otra copia con directorios de salida vacíos se requieren los insumos privados y el entorno adecuado. Definir `ML_POC` como la carpeta original de la prueba, mantener el candidato anterior en `.runtime/ml6/candidato/weights` y las fuentes en sus carpetas privadas. El modelo COCO se lee de `yolo-transfer/model/yolo11n.pt` bajo `ML_POC`. La auditoría espera los fondos previos en `.runtime/inferencia/negativos-sinteticos`.

```powershell
# Solo en una copia de experimentación nueva, con el entorno CUDA activo
$env:OMP_NUM_THREADS = "4"
$env:MKL_NUM_THREADS = "4"
python -m tools.ml6.context
python -m tools.ml6.context_audit
python -m tools.ml6.train_context pilot
python -m tools.ml6.train_context A
python -m tools.ml6.train_context B
```

Cambiar al entorno CPU para evaluar. Se necesitan `.runtime/ml6/cases.json` y `.runtime/contexto/desarrollo/casos.json` con sus PNG originales. El detector experimental acepta únicamente checkpoints locales con huellas explícitas. Un nuevo entrenamiento puede producir un archivo diferente incluso con la misma semilla. Comprobar y registrar los nuevos SHA-256 en `CONTEXT_WEIGHTS` antes de evaluar otra corrida. No desactivar la verificación. Las referencias y documentos privados no se incluyen en el clon.

```powershell
python -m tools.ml6.context_eval "$env:ML_POC"
python -m tools.ml6.context_report
python -m pytest tests -q -rs
python -m tools.ml6.compare
```


## Resultados y decisión

El candidato anterior ajustado conserva el mayor F1 macro en las 49 referencias de desarrollo histórico. A es el candidato nuevo que merece revisión manual. Recupera cuatro de diez focos circulares de la bodega y dos de doce luminarias rectangulares de la sede. B recupera cuatro de esas doce luminarias y omite los diez focos circulares. Ambos producen más falsas alarmas en la planta de arquitectura que el perfil anterior ajustado.

| Perfil | Aciertos de 49 | FP | Omisiones | Precisión | Recall | F1 micro | F1 macro | CPU, tres PNG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Publicado | 19 | 85 | 30 | 0,183 | 0,388 | 0,248 | 0,220 | 0,491 s |
| Anterior | 30 | 49 | 19 | 0,380 | 0,612 | 0,469 | 0,525 | 0,496 s |
| Anterior ajustado | 24 | 11 | 25 | 0,686 | 0,490 | 0,571 | 0,694 | 0,461 s |
| A | 23 | 34 | 26 | 0,404 | 0,469 | 0,434 | 0,466 | 0,477 s |
| B | 14 | 18 | 35 | 0,438 | 0,286 | 0,346 | 0,314 | 0,473 s |

En las cuatro imágenes adicionales, A obtuvo 7 aciertos, 24 FP y 29 omisiones. B obtuvo 4, 16 y 32 respectivamente. El anterior ajustado obtuvo 1, 12 y 35. En arquitectura sola registraron 9, 7 y 4 FP respectivamente. Entre los errores de A se ven cotas de nivel, flechas, sanitarios y marcas de ejes. En las ocho referencias reales de interruptores, el anterior ajustado acertó seis con un FP, A acertó tres con 15 FP y B omitió las ocho con siete FP. A y B acertaron respectivamente 380 y 375 de los 390 mandos de la validación sintética. Esta diferencia entre escenas generadas y planos reales condiciona la decisión de mantener los nuevos candidatos en revisión.

A completó seis épocas en 374,31 s. B completó ocho en 496,49 s. Para el comparador se eligieron los mejores checkpoints de validación, de las épocas cinco y siete respectivamente. En CPU sobre las 192 escenas sintéticas, A obtuvo F1 micro 0,814 y B 0,809. En el control sencillo del LAB 5, A acertó los seis símbolos y B acertó dos con dos FP. Ambos devolvieron cero en el control vacío.

La ejecución final de la suite de ML registró **62 pruebas aprobadas**. El comparador también ejecutó A y B en CPU sobre planos de desarrollo y controles. Las fuentes adicionales tienen leyendas conocidas, el muestreo real de interruptores es pequeño y los cuatro recortes nuevos carecen de mandos anotados. La evaluación final por proyecto permanece reservada.

## Revisión manual

Desde la raíz, abrir `.runtime/inferencia/Abrir_comparador.cmd`. Alternar **Por categoría**, **Contexto A** y **Contexto B**. Empezar por **bodega** para los focos circulares, **iluminacion-p1** para los mandos y **arquitectura** para las falsas alarmas. El informe interactivo se abre en `.runtime/contexto/index.html` y la galería en `.runtime/contexto/dataset.html`. Ambos se pueden consultar sin ejecutar inferencia.

[Métricas por categoría y grupo](metricas-contexto/metrics.csv) · [Resultados por plano](metricas-contexto/individual.csv) · [Variantes sintéticas](metricas-contexto/variants.csv) · [Tiempos](metricas-contexto/times.csv) · [Controles LAB 5](metricas-contexto/fixtures.csv) · [Curva A](metricas-contexto/A-curva.csv) · [Curva B](metricas-contexto/B-curva.csv) · [Distribución](metricas-contexto/distribucion.json).
