# LAB 6 · Detección de componentes eléctricos mediante ML

**Cierre del LAB 6.** [Evaluación independiente por proyecto y clase](final/README.md) · [Protocolo previo](final/protocolo.md) · [Resultados CSV](final/resultados.csv). La reserva se abrió una vez cerrado el protocolo. Las menciones a reserva pendiente en las etapas siguientes corresponden a su fecha histórica. La aplicación conserva el modelo de LAB 5.

17/12/2026 · [Entrenamiento combinado, escalas y finalistas de desarrollo](combinado/README.md)

16/12/2026 · Rama local feature/lab6-ml · [Protocolo, fuentes y umbrales previos](protocolo.md) · [Resultados por recorte](casos.csv) · [Tiempos CPU](cpu.csv)

**Se conserva el detector de la aplicación.** El candidato de ocho épocas cumple los mínimos relativos fijados en el protocolo para pasar a revisión. La decisión de adoptarlo queda abierta. En el conjunto externo sigue produciendo 83 falsas alarmas frente a 42 aciertos. El conteo requiere comprobación humana.

[Calibración individual, perfiles combinados y próximo entrenamiento](fusion/README.md).

## Entrenamiento con contexto arquitectónico

[Comparación de los candidatos A y B, resultados reales y guía de revisión](contexto.md#resultados-y-decisión).

## Revisión posterior sin entrenamiento

[Comparador, resultados y negativos difíciles](revision-inferencia.md) y [guía PDF y DXF](adaptadores.md). La evaluación independiente de esta página se conserva como referencia histórica.

## Diseño y trazabilidad

El problema de LAB 1 es el recuento repetitivo de componentes eléctricos. Se mantienen los identificadores de LAB 2 y la separación entre lectura del plano y detección del diseño de LAB 3–4. LAB 5 sustituyó la búsqueda por bloques por YOLO11n en CPU. RF-14 queda descartado. Los adaptadores de LAB 6 producen una imagen y una transformación reversible. El detector recibe únicamente la ruta al PNG.

| Tarea y requisitos | Alcance comprobado | Evidencia |
|---|---|---|
| T18 · RF-04/05, RNF-01/02 | Dos juegos de pesos, mismo procesamiento y nueve imágenes reales. Control de identidad, distancia límite, duplicados, error de categoría, métricas vacías y reasignación | [Evaluador](../../../tools/ml6/evaluate.py) y [4 pruebas](../../../tests/test_ml6_evaluacion.py) |
| Preparación ML · RF-04/05 | Generación determinista, controles de etiquetas y separación de imágenes | [Generador](../../../tools/ml6/dataset.py), [entrenamiento](../../../tools/ml6/train.py) y [2 pruebas](../../../tests/test_ml6_dataset.py) |
| T16/T17 · extensión RF-01–05, RNF-01/02 | Entradas PDF y DXF independientes, sin flujo web. Páginas, recortes, rotación, archivo protegido, límites, unidades, capas, referencias y contrato en CPU | [Adaptadores](../../../tools/ml6/raster.py) y [17 pruebas](../../../tests/test_ml6_raster.py) |
| Regresión LAB 5 · RF-04/05 | Clasificación, coordenadas, segmentos, supresión, pesos, errores y planos | [12 pruebas del detector](../../../tests/test_detector.py) y [4 de planos](../../../tests/test_ml_fixtures.py) |

Ejecución conjunta con Python 3.12.10 y pytest en Windows. **39 aprobadas en 4,34 s, sin omisiones**. Se usó el entorno de inferencia de YOLOE con PyTorch 2.15.0+cpu y los módulos PDF disponibles localmente. Se corrigió el aviso de Pillow sobre getdata en la comprobación de píxeles y se repitió la suite. El módulo PDF reprodujo exactamente los píxeles de las regiones externas de Paine y Araucanía. El caso DXF con geometría insertada verifica ubicación, no reconocimiento semántico de los bloques.

## Comparación independiente

Antes de inferir se guardaron las coordenadas en el manifiesto privado. El commit 19a07a0 fijó los criterios y la huella de ese manifiesto. Se inspeccionaron las leyendas y se marcaron manualmente los centros a 300 dpi, sin segunda revisión humana. Cuatro regiones de tres proyectos chilenos distintos, con 22 luminarias, 26 enchufes y 14 interruptores. Se evalúa la entrada completa del recorte, incluso si en él no hay ejemplos de alguna clase.

| Categoría | Versión | Aciertos | FP | Omisiones | Precisión | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Luminaria | Publicada | 6 | 39 | 16 | 13,3 % | 27,3 % | 17,9 % |
| Luminaria | Candidata | 14 | 38 | 8 | 26,9 % | 63,6 % | 37,8 % |
| Enchufe | Publicada | 21 | 71 | 5 | 22,8 % | 80,8 % | 35,6 % |
| Enchufe | Candidata | 22 | 30 | 4 | 42,3 % | 84,6 % | 56,4 % |
| Interruptor | Publicada | 0 | 29 | 14 | 0 % | 0 % | 0 % |
| Interruptor | Candidata | 6 | 15 | 8 | 28,6 % | 42,9 % | 34,3 % |

- **Interruptores.** En Paine se recuperan 5/10 y en la posta de Peralillo 1/4. Según la lectura de las leyendas, entre los dos recortes se recuperan 3/6 simples, 2/5 conmutados y 1/3 dobles. La clasificación fina de los trazos es orientativa por la calidad del escaneo. Los contactos con canalizaciones gruesas y letras dificultan distinguir el círculo y el trazo superior.
- **Distractores.** La oficina en color aporta 11/15 FP de interruptores. Se observan uniones y esquinas de sillas, mesas y muros. Hay confusiones en flechas, cruces y quiebres de canalización. La lámina de Paine no tiene tomas en el sector de iluminación, pero el candidato propone 18. No se aplicó un filtro basado en el nombre de la planta.
- **Luminarias y enchufes.** Las cruces del segundo piso de Paine se recuperan mejor, 14/15. No hubo aciertos en las siete luminarias de la posta, que incluyen plafones cuadrados y focos circulares. Las tomas de las oficinas pasan de 9 a 10 de 13. El número de predicciones por sí solo puede ocultar omisiones y falsos positivos que se compensan.

### Referencias ya conocidas

Los PNG originales de Casa C y el sector escolar se reutilizaron sin reconvertir. Las cifras son aciertos / falsos positivos / omisiones para las tres categorías juntas. Las métricas individuales están en casos.csv, con campos vacíos cuando el denominador es cero.

| Grupo | Publicada | Candidata | Lectura |
|---|---:|---:|---|
| Casa C piso 1 · desarrollo | 19 / 1 / 4 | 23 / 7 / 0 | Interruptores 1/5 → 5/5. El candidato añade tres FP de enchufes, uno de luminaria y dos de interruptores |
| Casa C piso 2 · histórico | 11 / 1 / 2 | 13 / 4 / 0 | Interruptores 2/4 → 4/4. Comparte proyecto con el piso usado para ajuste |
| Escuela Campo Lindo · histórico | 0 / 84 / 26 | 7 / 42 / 19 | Recupera siete luminarias. Sigue sin detectar los tres interruptores |

El candidato no se ajustó luego de ver estas predicciones. Una mejora posterior requiere otro conjunto reservado. El tamaño y la concentración por proyecto impiden extrapolar estas cifras a todos los planos chilenos.

## Experimento acotado

- Origen del trabajo privado en lab5-p3-01-ml-poc. Se localizaron las once referencias en yoloe-visual/prompts, los scripts y pesos en yolo-transfer y yolo-mejora, las anotaciones en validacion-vivienda y validacion-chile, y los PDF originales. Casa E no se encontró. Los ensayos anteriores de CircuitNet y YOLOE se conservaron sin repetirlos.
- Se reutilizaron únicamente las 420 escenas de entrenamiento de yolo-mejora. Se excluyeron sus 18 segmentos de validación de Casa C. Las nuevas formas se dibujaron por código con referencia al vocabulario de Casa C y del estudio histórico, sin calcar páginas externas. Se incluyeron cruces, centros, fluorescentes, tomas de distinto número de trazos, interruptores con uno o varios trazos, canalizaciones superpuestas, puertas, ventanas, cotas, textos, círculos, mobiliario y variantes con desenfoque. La tipografía de respaldo sustituye algunos caracteres acentuados en los distractores.
- Se añadieron 216 escenas positivas y 24 negativas. Total de entrenamiento 660 imágenes, 144 negativas, 1.758 luminarias, 1.764 enchufes y 1.770 interruptores. Validación sintética separada de 30 imágenes y 81 objetos por clase. Se revisaron visualmente muestras positivas y negativas, las cajas se verificaron contra los límites y se rechazaron duplicados exactos por SHA-256. Ambos conjuntos sintéticos comparten generador.
- Una sola continuación desde los pesos aprobados con Ultralytics 8.4.222, Python 3.12.10, Pillow 13.0.0, PyTorch 2.7.1+cu126, CUDA y GTX 1650 de 4 GiB. Ocho épocas, imágenes de 640 px, lote 4, workers 0, AdamW, lr inicial 0,0002, semilla 61216, AMP desactivado. Duración 213,46 s. Pico de memoria asignada por PyTorch 1.168.405.504 bytes, distinto del total reservado por el controlador.
- Se evaluó exclusivamente last.pt, SHA-256 bc09ad0f924ca3793fdee55f261634001d75dbabc4f4e02bb08b64e5d834c6f8. best.pt se conserva sin evaluar en los planos externos. La última época obtuvo mAP50 de 0,991 y mAP50–95 de 0,883 en sintéticos. La diferencia con los resultados reales muestra el riesgo de validar solo con el mismo generador. El modelo original COCO está disponible, sin un segundo entrenamiento comparativo.
- Inferencia común en CPU, umbrales 0,35 / 0,35 / 0,25, regiones exclusivas de segmentos 640 con solapamiento 128, NMS global 0,45. Pruebas con un modelo cargado por versión, cuatro hilos y tres pasadas alternadas por imagen. Se incluyen apertura y detección, se excluyen carga inicial de pesos, rasterización y escritura de evidencias. Mediana de medianas 149,25 → 151,98 ms, aumento de 1,8 %. Salidas estables en cada repetición. Los controles sencillo y vacío se mantienen en 2/2/2 y 0/0/0.
- Se cumple el umbral relativo en cada clase y en coste. El aumento de falsas alarmas en Casa C sigue siendo relevante para la demostración. Revisar antes de adoptar. Para cualquier distribución futura comprobar procedencia, metadatos, licencia y hashes. El candidato local conserva metadatos privados de entrenamiento. [Procedencia de la base y licencia](../../../p3_detector_ml/models/model.json).

## Contrato de entrada para integración posterior

Instalar [los dos módulos opcionales](../../../tools/ml6/requirements-inputs.txt) solo en el entorno de procesamiento. La aplicación actual sigue aceptando PNG/JPEG. Ejemplos desde la raíz con archivos autorizados y destinos nuevos.

```python
from tools.ml6.raster import render_pdf, render_dxf
from p3_detector_ml import detect

p = render_pdf("plano.pdf", "region.png", page=1, roi=(20, 30, 380, 500), dpi=300)
d = render_dxf("plano.dxf", "modelo.png", scale=50, roi=(0, 0, 5000, 3500),
               layers=["MUROS", "ELECTRICO"], mm_per_unit=1, dpi=300)
for raster in (p, d):
    for obj in detect(raster.path):
        print(obj["type"], raster.source(obj["x"], obj["y"]))
```

Cada adaptador devuelve Raster(path, width, height, dpi, sx, sy, tx, ty). pixel(x,y) convierte al PNG mediante (sx·x+tx, sy·y+ty). source realiza la inversa. Las detecciones siguen en píxeles del PNG, origen arriba a la izquierda. No inventar cajas ni descontar el origen de la región dos veces.

- PDF. Página numerada desde 1 y zona opcional x0,y0,x1,y1 en puntos de la página mostrada tras la rotación, Y hacia abajo. Por defecto, página completa. Respeta el origen de píxeles redondeado de MuPDF. No procesa documentos que exigen contraseña. Sin OCR ni exclusión automática de leyendas. Las anotaciones PDF superpuestas se omiten.
- DXF. Espacio modelo 2D, zona en unidades del dibujo con Y hacia arriba. Si se omite, ajustar a extensión visible con 2 % de margen. scale es el denominador de impresión. Si faltan unidades hay que especificar mm_per_unit. Lista de capas por nombre exacto sobre entidades de primer nivel visibles. Los INSERT se dibujan geométricamente. No hay clasificación por nombre. Salida en negro sobre blanco. No garantiza fidelidad de fuentes ausentes, entidades especiales o capas anidadas. En esta primera ejecución se usaron controles sintéticos. Ver el [ensayo posterior con DXF de terceros](adaptadores.md).
- Límites. Entrada de hasta 32 MiB, 72–600 dpi, máximo 10.000 px por lado y 16 millones de píxeles de salida, unos 48 MB para el RGB sin contar decodificación y copias. Se rechazan imágenes PDF internas mayores de 40 MP, DXF de más de 100.000 entidades registradas, matrices individuales de más de 10.000 inserciones y referencias ausentes o externas detectadas. Son límites preventivos, sin garantía de memoria máxima del proceso. Antes de admitir cargas arbitrarias aislar el conversor con límites de tiempo y memoria. Validaciones habituales producen ValueError. Tratar también errores de lectura, bibliotecas y archivos incompletos.
- Para el equipo. Backend deberá validar tipo, tamaño y acceso, elegir una ruta privada, controlar errores y conservar transformación, página y copia de trabajo. Frontend deberá escoger página, región y escala y mostrar exactamente el raster enviado a detect. La política de archivos, los endpoints y PostgreSQL quedan fuera de este ensayo.

## Revisión y reproducción

El informe independiente se abre en `.runtime/ml6/revision/index.html`. En ese directorio se conservan las imágenes anotadas, predicciones, asignaciones y latencias. Los PDF, el inventario de huellas manifest.json, las referencias cases.json, las etiquetas, data, training.json y candidato/weights están bajo .runtime/ml6, ignorado por Git. El material externo no se puede reconstruir solo con el clon. Los permisos de uso siguen pendientes para cualquier redistribución.

Usar la raíz del repositorio. POC apunta a la carpeta de experimentos existente. En un directorio nuevo, preparar los activos privados según el protocolo. El evaluador exige las huellas originales de cases.json y de sus nueve PNG. Para reproducir el entrenamiento usar el entorno CUDA descrito y para medir usar el de CPU. No volver a abrir los mismos casos para seleccionar otro entrenamiento.

```powershell
$env:PYTHONPATH = (Get-Location).Path
$env:OMP_NUM_THREADS = "4"
$env:MKL_NUM_THREADS = "4"
$env:YOLO_CONFIG_DIR = (Join-Path (Get-Location) ".runtime/ml6/config")
python -m pytest tests -q -rs
# Solo para reproducir en carpeta nueva y con el material autorizado
python tools/ml6/dataset.py $env:POC .runtime/nuevo/data
python tools/ml6/train.py .runtime/nuevo
# Requiere también los PNG externos y cases.json dentro de .runtime/nuevo
python tools/ml6/evaluate.py .runtime/nuevo $env:POC
```

El lanzador rechaza un directorio de candidato existente y el evaluador exige una carpeta de salida nueva. La ruta pública de inferencia sigue comprobando el SHA-256 del modelo aprobado. Para comparar se usa una instancia experimental aislada con el hash de entrenamiento verificado. No configurar el candidato en la aplicación.
