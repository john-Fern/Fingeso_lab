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
