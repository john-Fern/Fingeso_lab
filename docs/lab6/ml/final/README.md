# T18 · Evaluación independiente y decisión de entrega

17-12-2026. Se integró origin/main ec0564b en e272f75. El [protocolo cerrado](protocolo.md) quedó en 6dc323e antes de la primera inferencia. Se usaron cuatro recortes con centros revisados visualmente, sin cambio de pesos ni selección de parámetros tras la apertura. La reserva ha quedado consumida. Para una nueva decisión de generalización habrá que separar otros proyectos.

**Recomendación técnica.** Especialistas L+I es el candidato para una futura integración supervisada. En los dos colegios reduce las falsas alarmas de 244 a 55 frente al publicado, con dos aciertos adicionales. Su recall de 24,8 % implica que omitió 118 de 157 símbolos. No conviene confiarle por sí solo una cubicación. **La entrega ejecutable mantiene el publicado**, con la revisión y confirmación del proyectista antes de exportar. Los pesos de la alternativa son privados y su distribución y activación requieren aprobación.

## Resultados

Las tasas van de 0 a 1. El guion largo indica denominador cero. El F1 macro promedia clases con referencias, por lo que puede superar el micro en un proyecto con muchos FP de clases ausentes. Los segundos corresponden al proyecto completo sobre CPU local. Se procesan las clases juntas. [CSV sin redondear las tasas](resultados.csv).

| Perfil | Grupo | TP | FP | FN | Precisión | Recall | F1 micro | F1 macro | CPU s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Publicado | Colegios | 37 | 244 | 120 | 0,132 | 0,236 | 0,169 | 0,098 | 1,125 |
| Combinado 768 | Colegios | 20 | 26 | 137 | 0,435 | 0,127 | 0,197 | 0,112 | 3,763 |
| Especialistas L+I | Colegios | 39 | 55 | 118 | 0,415 | 0,248 | 0,311 | 0,231 | 3,770 |
| Publicado | Isabel | 0 | 213 | 113 | 0,000 | 0,000 | 0,000 | 0,000 | 0,895 |
| Combinado 768 | Isabel | 18 | 6 | 95 | 0,750 | 0,159 | 0,263 | 0,144 | 3,090 |
| Especialistas L+I | Isabel | 18 | 33 | 95 | 0,353 | 0,159 | 0,220 | 0,144 | 3,104 |
| Publicado | Durán | 37 | 31 | 7 | 0,544 | 0,841 | 0,661 | 0,679 | 0,233 |
| Combinado 768 | Durán | 2 | 20 | 42 | 0,091 | 0,045 | 0,061 | 0,087 | 0,673 |
| Especialistas L+I | Durán | 21 | 22 | 23 | 0,488 | 0,477 | 0,483 | 0,618 | 0,666 |

**Transferencia a Casa Tipo E.** La vivienda comparte convenciones con Casa C, origen de las once referencias iniciales. Se presenta fuera del resultado escolar. El combinado recupera 28 de 29. Su rendimiento baja a dos de 44 enchufes en Durán, incluso con precisión 1,0 en esa clase. Esta diferencia impide generalizar la cifra residencial a otras obras.

| Perfil | Proyecto | TP | FP | FN | Precisión | Recall | F1 micro | F1 macro | CPU s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Publicado | Casa E | 22 | 8 | 7 | 0,733 | 0,759 | 0,746 | 0,659 | 0,818 |
| Combinado 768 | Casa E | 28 | 3 | 1 | 0,903 | 0,966 | 0,933 | 0,940 | 3,309 |
| Especialistas L+I | Casa E | 22 | 6 | 7 | 0,786 | 0,759 | 0,772 | 0,813 | 3,273 |

### Colegio Isabel la Católica · escaneo, ala norte

| Perfil | Clase | TP | FP | FN | Precisión | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Publicado | luminaria | 0 | 64 | 101 | 0,000 | 0,000 | 0,000 |
| Publicado | enchufe | 0 | 143 | 0 | 0,000 | — | 0,000 |
| Publicado | interruptor | 0 | 6 | 12 | 0,000 | 0,000 | 0,000 |
| Combinado 768 | luminaria | 18 | 6 | 83 | 0,750 | 0,178 | 0,288 |
| Combinado 768 | enchufe | 0 | 0 | 0 | — | — | — |
| Combinado 768 | interruptor | 0 | 0 | 12 | — | 0,000 | 0,000 |
| Especialistas L+I | luminaria | 18 | 6 | 83 | 0,750 | 0,178 | 0,288 |
| Especialistas L+I | enchufe | 0 | 27 | 0 | 0,000 | — | 0,000 |
| Especialistas L+I | interruptor | 0 | 0 | 12 | — | 0,000 | 0,000 |

### Colegio Fernando Durán · enchufes del bloque A

| Perfil | Clase | TP | FP | FN | Precisión | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Publicado | luminaria | 0 | 2 | 0 | 0,000 | — | 0,000 |
| Publicado | enchufe | 37 | 28 | 7 | 0,569 | 0,841 | 0,679 |
| Publicado | interruptor | 0 | 1 | 0 | 0,000 | — | 0,000 |
| Combinado 768 | luminaria | 0 | 19 | 0 | 0,000 | — | 0,000 |
| Combinado 768 | enchufe | 2 | 0 | 42 | 1,000 | 0,045 | 0,087 |
| Combinado 768 | interruptor | 0 | 1 | 0 | 0,000 | — | 0,000 |
| Especialistas L+I | luminaria | 0 | 18 | 0 | 0,000 | — | 0,000 |
| Especialistas L+I | enchufe | 21 | 3 | 23 | 0,875 | 0,477 | 0,618 |
| Especialistas L+I | interruptor | 0 | 1 | 0 | 0,000 | — | 0,000 |

### Casa Tipo E · control de transferencia

| Perfil | Clase | TP | FP | FN | Precisión | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Publicado | luminaria | 9 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| Publicado | enchufe | 12 | 7 | 2 | 0,632 | 0,857 | 0,727 |
| Publicado | interruptor | 1 | 1 | 5 | 0,500 | 0,167 | 0,250 |
| Combinado 768 | luminaria | 9 | 3 | 0 | 0,750 | 1,000 | 0,857 |
| Combinado 768 | enchufe | 13 | 0 | 1 | 1,000 | 0,929 | 0,963 |
| Combinado 768 | interruptor | 6 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| Especialistas L+I | luminaria | 9 | 3 | 0 | 0,750 | 1,000 | 0,857 |
| Especialistas L+I | enchufe | 7 | 3 | 7 | 0,700 | 0,500 | 0,583 |
| Especialistas L+I | interruptor | 6 | 0 | 0 | 1,000 | 1,000 | 1,000 |

Ningún modelo encontró los doce interruptores del escaneo. En Durán el publicado recupera más tomas que los otros perfiles. La mejora de Especialistas L+I se concentra en reducir falsos positivos del conjunto. No hay evidencia para escoger un perfil automáticamente según la obra. Son dos recortes escolares con composiciones diferentes y una vivienda emparentada. Las referencias necesitan revisión externa antes de atribuirles valor de certificación.

## Integración preparada y reversión

- La ruta real de la API sigue importando `p3_detector_ml.detect`. El modelo y su licencia figuran en [model.json](../../../../p3_detector_ml/models/model.json). El cambio de perfil no se activa al colocar archivos en disco.
- Para comprobar el candidato en un proceso Python desde la raíz, importar `from tools.ml6.detector_entrega import detect` y ejecutar `detect("tests/fixtures/ml/01_sencillo.png")`. El [adaptador](../../../../tools/ml6/detector_entrega.py) verifica los dos SHA-256 al cargar, reutiliza las instancias bajo bloqueo y entrega únicamente type, x, y. Una ausencia o alteración de pesos da ModeloNoDisponibleError. No hay descarga ni cambio silencioso de modelo.
- Los pesos requeridos son `.runtime/fusion/combinado/runs/combinado/weights/best.pt` y `.runtime/ml6/candidato/weights/last.pt`. Se conservan fuera del control de versiones. Antes de compartirlos, revisar licencia, procedencia y metadatos en copias de distribución, verificar equivalencia y aprobar las huellas. No apuntar LAB5_MODEL_PATH a estos archivos.
- En una eventual activación autorizada, enlazar la función en el punto de importación de análisis y reiniciar la API. Para revertir, volver a importar detect desde p3_detector_ml y reiniciar. El catálogo, la persistencia, la revisión, el contador y el exportador no necesitan interpretar cajas ni confianzas.

## Evidencia y reproducción

El [evaluador](../../../../tools/ml6/final_eval.py) requiere el material privado del protocolo y una carpeta de salida nueva. El comando `python -m tools.ml6.final_eval` debe ejecutarse con el entorno CPU a cuatro hilos. No usar esta reserva para recalibrar. Se conservan localmente 12 PNG anotados y sus JSON en `.runtime/entrega6/final`. El primer intento se interrumpió al duplicar el campo macro en la exportación. Se corrigió la construcción de la fila y se repitieron las mediciones sin cambiar la configuración. En los cuatro recortes tanto el adaptador como la función publicada reprodujeron exactamente la proyección type/x/y de su respectiva evaluación.

La [comparación de desarrollo](../combinado/README.md) utilizó otros 85 centros y sirvió para escoger perfiles. Los resultados históricos de los [experimentos anteriores](../README.md) y la evaluación actual corresponden a muestras distintas. No se suman entre sí.
