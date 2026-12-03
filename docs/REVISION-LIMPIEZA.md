# Revisión y limpieza local del LAB 5

Revisión del 30-11-2026. Alcance: P3-03 y P3-02, antes de integrar. No se implementaron servicios, no se entrenó, no se cambiaron pesos ni parámetros y no se hicieron commits, push, merges ni reescrituras de historial.

## Git

- Rama de trabajo: la rama local de respaldo P3-03.
- Ramas locales: esa rama y `main`, ambas en `99a7ac8df7f60d46cd2c774e102449f0a9ef8763`. `main` está abierto en el checkout original.
- Referencias locales remotas: `origin/main` y `origin/HEAD -> origin/main`.
- Consulta de ramas al servidor con `git ls-remote --heads origin`: solo `main`, en el mismo SHA. No se hizo fetch, merge ni actualización de ramas en esta revisión.
- Historial completo: un commit, `99a7ac8`, autor John, 22-10-2026, mensaje `first commit`.
- Único archivo versionado: `README.md`, intacto. No hay diferencias en archivos versionados ni cambios preparados en el índice.
- Todo P3-02/P3-03, incluida esta revisión y `.gitignore`, sigue sin versionar. Por ello `git diff` vacío no significa que la implementación esté guardada en Git. Debe revisarse también `git status --untracked-files=all` antes de un futuro commit.

## Estructura para entregar

```text
Fingeso_lab-p3-03/
  README.md                    # original del equipo
  .gitignore
  pyproject.toml
  requirements-cpu.txt
  p3_detector_ml/
    __init__.py
    __main__.py
    classifier.py
    detector.py
    errors.py
    geometry.py
    models/
      yolo11n-electrico-cl-v1.pt
      model.json
      LICENSE-ultralytics.txt
  tests/
    test_detector.py
    test_ml_fixtures.py
    fixtures/ml/               # cinco PNG, cinco JSON, manifiesto y vista conjunta
  tools/
    generate_ml_fixtures.py
    evaluate_ml_fixtures.py
    report_ml_fixtures.py
    verify_prototype.py
  docs/
    P3-03.md
    estado-entrega.json
    verificacion-cpu.json
    verificacion-distribucion.json
    REVISION-LIMPIEZA.md
    revision-limpieza.json
    revision-pruebas.txt
    p3-02/                     # instrucciones, evidencia y resultados conservados
      results/
  build/                       # ignorado; copia de empaquetado conservada con pesos
  .runtime/                    # ignorado; artefactos locales históricos conservados
```

## Clasificación y función de los archivos

Los patrones agrupan únicamente archivos con la misma función. Un archivo generado puede ser evidencia necesaria y no ser desechable.

| Archivo o grupo | Clasificación | Función / decisión |
|---|---|---|
| `README.md` | Documentación | Archivo original del repositorio; no se modifica trabajo del equipo. |
| `.gitignore` | Configuración | Excluye cachés, entornos, secretos locales y salidas de empaquetado. No excluye pesos seleccionados, pruebas ni evidencia. |
| `pyproject.toml` | Ejecución | Define paquete, dependencias, CLI y recursos incluidos al distribuirlo. |
| `requirements-cpu.txt` | Ejecución | Fija PyTorch y torchvision CPU antes de instalar el paquete. |
| `p3_detector_ml/__init__.py` | Ejecución | Exporta la API pública y los errores. |
| `p3_detector_ml/__main__.py` | Ejecución | CLI PNG/JPEG con JSON, contrato opcional y errores en stderr. |
| `p3_detector_ml/detector.py` | Ejecución | Valida imagen y pesos, carga una vez, ejecuta inferencia CPU, restaura coordenadas y proyecta el contrato. |
| `p3_detector_ml/classifier.py` | Ejecución | Mapea las tres categorías y conserva los umbrales aprobados. |
| `p3_detector_ml/geometry.py` | Ejecución | Segmentos, región exclusiva, IoU y NMS global. |
| `p3_detector_ml/errors.py` | Ejecución | Errores de entrada, instalación y ejecución; sin acoplarlos a HTTP. |
| `models/yolo11n-electrico-cl-v1.pt` | Ejecución | Pesos seleccionados; inmutables y verificados por SHA-256. |
| `models/model.json` | Documentación del modelo | Procedencia, clases, configuración, hash y limitaciones; acompaña al paquete. |
| `models/LICENSE-ultralytics.txt` | Documentación del modelo | Licencia conservada junto a los pesos. |
| `tests/test_detector.py` | Pruebas | Contrato, umbrales, errores, carga única, concurrencia, coordenadas y duplicados usando un predictor simulado. |
| `tests/test_ml_fixtures.py` | Pruebas | Integridad y reproducción de planos, emparejamiento uno a uno y coherencia de resultados guardados. |
| `tests/fixtures/ml/01_sencillo.{png,json}` | Pruebas; generado conservado | Imagen y referencia de seis componentes. |
| `tests/fixtures/ml/02_intermedio.{png,json}` | Pruebas; generado conservado | Doce componentes y una omisión ML conocida. |
| `tests/fixtures/ml/03_muchos_componentes.{png,json}` | Pruebas; generado conservado | Veinticuatro componentes, varios segmentos y límites. |
| `tests/fixtures/ml/04_sin_componentes.{png,json}` | Pruebas; generado conservado | Entrada negativa y conteos en cero. |
| `tests/fixtures/ml/05_distractores.{png,json}` | Pruebas; generado conservado | Seis componentes con elementos arquitectónicos distractores. |
| `tests/fixtures/ml/manifest.json` | Pruebas | Índice, hashes y cantidades esperadas de los cinco casos. |
| `tests/fixtures/ml/vista-conjunto.png` | Documentación; generado conservado | Vista rápida enlazada desde el informe. |
| `tools/generate_ml_fixtures.py` | Pruebas | Generador determinista original, independiente del modelo y de recursos externos. |
| `tools/evaluate_ml_fixtures.py` | Pruebas | Ejecuta el detector, calcula TP/FP/FN y métricas, tiempos CPU, JSON y anotaciones. |
| `tools/report_ml_fixtures.py` | Documentación | Produce el HTML usando exclusivamente resultados guardados. |
| `tools/verify_prototype.py` | Pruebas | Regresión contra predicciones existentes de Casa Tipo C; recibe rutas externas por argumentos, sin importar código experimental. |
| `docs/P3-03.md` | Documentación | Instalación, API, contrato, configuración, errores, distribución y límites del detector. |
| `docs/estado-entrega.json` | Documentación; evidencia histórica | Estado del repositorio y entrega original de P3-03. |
| `docs/verificacion-cpu.json` | Pruebas; evidencia histórica | Concordancia real CPU con el prototipo de Casa Tipo C. |
| `docs/verificacion-distribucion.json` | Pruebas; evidencia histórica | Verificación de wheel, recursos incluidos y ejecución fuera del checkout. |
| `docs/p3-02/README.md` | Documentación | Uso de los cinco casos en pruebas posteriores de backend, frontend y exportación. |
| `docs/p3-02/dependencias-p3-04.md` | Documentación | Interfaces y entregas pendientes del equipo; no constituye integración. |
| `docs/p3-02/casa-tipo-c-evidencia.json` | Pruebas/documentación | Métricas reales históricas, diferenciadas de las sintéticas, sin PDF original. |
| `docs/p3-02/no-training-overlap.json` | Pruebas; evidencia histórica | Comprobación de separación entre los cinco planos y los datos de entrenamiento. |
| `docs/p3-02/integridad-entrega.json` | Documentación; evidencia histórica | Inventario y comprobaciones de la entrega inicial P3-02. |
| `docs/p3-02/cierre-verificacion.json` | Pruebas; evidencia histórica | Hashes y verificaciones al retomar P3-02. |
| `docs/p3-02/cierre-pruebas.txt` | Pruebas; evidencia histórica | Registro de las 15 pruebas del cierre anterior. |
| `docs/p3-02/informe.html` | Documentación; generado conservado | Informe navegable con resultados e imágenes. |
| `docs/p3-02/results/*.json` | Pruebas; generado conservado | Por caso: predicciones, métricas y correspondencias; `*.contract.json` captura `type/x/y`; `summary.json` resume los cinco. |
| `docs/p3-02/results/*.anotado.png` | Documentación; generado conservado | Cinco imágenes con aciertos, falsos positivos y omisiones. |
| `docs/p3-02/results/metrics.csv` | Documentación; generado conservado | Métricas por categoría para revisión; no es la exportación de cubicación de la aplicación. |
| `docs/REVISION-LIMPIEZA.md` | Documentación | Este inventario y las decisiones de limpieza. |
| `docs/revision-limpieza.json` | Pruebas/documentación | Inventario previo, hashes, eliminaciones, integridad y comparación CPU posterior. |
| `docs/revision-pruebas.txt` | Pruebas/documentación | Registro de las 16 pruebas ejecutadas después de limpiar. |
| `build/lib/p3_detector_ml/` | Generado, prescindible para ejecutar | Copia de empaquetado. Conservada porque contiene pesos; ignorada por Git. |
| `.runtime/dist/*.whl` | Generado, prescindible para ejecutar desde fuentes | Wheel de la comprobación de distribución; contiene pesos y se conserva. |
| `.runtime/package-check/` | Generado, prescindible para ejecutar desde fuentes | Instalación temporal para probar distribución, con copia de pesos. Conservada e ignorada. |
| `.runtime/p302-model-before.json` | Evidencia histórica local | Snapshot anterior de hashes; conservado e ignorado. |

## Hallazgos y simplificaciones

- No se encontró código de entrenamiento, CircuitNet, YOLOE ni integración de aplicación dentro del código entregable. Los experimentos originales externos permanecen intactos.
- Se retiraron imports `Counter` sin uso del generador y evaluador, `hashlib` sin uso del generador de HTML y la constante `COLORS` sin uso del generador de planos.
- El evaluador importa `CATEGORIES` del detector, evitando un segundo catálogo que podría divergir. El catálogo del generador se conserva a propósito: permite producir referencias independientes del modelo y usar el generador solo con Pillow.
- El evaluador importa PyTorch únicamente al ejecutar inferencia. Las pruebas de métricas y referencias ya no cargan ese runtime al importar el módulo.
- La creación de candidatos de emparejamiento calcula cada IoU una vez, con pasos explícitos. Se mantienen orden, criterio y algoritmo de correspondencia; las métricas y matches guardados coinciden exactamente.
- No se alteró ningún archivo de `p3_detector_ml/`. La clase abstracta pequeña conserva la interfaz acordada; la instancia compartida y el lock evitan recargas y uso concurrente inseguro del predictor. No se añadieron fábricas, capas de servicios ni configuración adicional.
- La correspondencia uno a uno y el NMS son necesarios para no contar duplicados. Para cinco casos pequeños no se justifica añadir SciPy, un framework de pruebas o nuevas abstracciones. Los scripts compactos siguen separados por tarea.
- Hay información deliberadamente repetida en JSON de métricas, captura de contrato, CSV y HTML: son salidas para consumidores distintos y evidencia de regresión. No se elimina ni se recalcula para esconder omisiones.

## Dependencias

No se detectaron dependencias directas prescindibles en el paquete. Ultralytics ejecuta YOLO, Pillow decodifica las imágenes, PyTorch/torchvision proporcionan el runtime CPU fijado y setuptools se usa para empaquetar. Las dependencias transitivas de Ultralytics no se retiran manualmente: hacerlo puede romper su instalación. La presencia de APIs de entrenamiento en ese paquete no significa que el proyecto las utilice.

Pruebas con `unittest` de la biblioteca estándar, sin pytest obligatorio. El generador requiere solo Pillow. No se añadieron FastAPI, SQLAlchemy, PostgreSQL, ezdxf, librerías de PDF ni dependencias de entrenamiento. Se reutilizó el entorno CPU existente sin instalar ni desinstalar paquetes externos.

## Rutas y portabilidad

No se encontraron rutas absolutas del computador en fuentes, configuración o documentación de la entrega. Los recursos del paquete se resuelven desde `__file__`; las imágenes se pasan por argumento y los pesos alternativos mediante `LAB5_MODEL_PATH` o `--weights`. Los scripts usan la raíz de su propio checkout. Las rutas relativas a experimentos en la documentación son referencias de procedencia, no requisitos de ejecución del detector.

Excepciones detectadas y conservadas:

- El `.pt` contiene seis cadenas con rutas absolutas dentro de sus metadatos serializados de entrenamiento (el conteo inicial de ocho también incluía dos URL, descartadas en la comprobación final). Se inspeccionó su estructura ZIP/pickle sin ejecutar ese contenido durante la auditoría estática. No son rutas que el detector consulte para inferir; la prueba CPU lo confirma. No se editó el checkpoint porque cambiaría los pesos/artefacto aprobado y su SHA. Si posteriormente se exige eliminar esos metadatos antes de distribuir, habrá que autorizar expresamente otra preparación del artefacto.
- La instalación ignorada `.runtime/package-check/` contiene metadatos locales de pip y un lanzador dependiente del entorno. No debe copiarse como código fuente ni publicarse; la distribución se hace desde el paquete o su wheel. El archivo `.git` del worktree también contiene un enlace local administrado por Git, ajeno al código distribuible.

## Limpieza realizada y límites

Se eliminaron 23 archivos reproducibles (97.468 bytes): cachés `.pyc` en `__pycache__/`, metadatos en `lab5_p3_detector_ml.egg-info/` y las configuraciones temporales `.runtime/Ultralytics/` y `.runtime/distribution-config/`. El detalle de archivos, tamaños y hashes está en `revision-limpieza.json`. No se borraron pesos, pruebas, PNG, referencias, resultados, licencias, documentación ni experimentos externos.

Se amplió `.gitignore` para cachés habituales, cobertura, entornos locales, archivos `.env.*` (permitiendo `.env.example`) y archivos del sistema. Se comprobó que los pesos aprobados y los fixtures siguen siendo visibles para Git.

La revisión automática rechazó la primera acción agrupada porque incluía el snapshot histórico `.runtime/p302-model-before.json`. Esa acción no se ejecutó. Se conservó el snapshot y se ejecutó una limpieza limitada a los temporales autorizados. No queda pendiente autorización para el trabajo completado; cualquier eliminación futura de evidencia o pesos requiere una decisión aparte.

Las copias de empaquetado que contienen pesos se mantienen completas e ignoradas. No son necesarias para el futuro commit, pero borrarlas contradice la restricción de no eliminar pesos. El código fuente ejecutable es exclusivamente `p3_detector_ml/`; no se usa la copia de `build/` ni la de `.runtime/`.

## Verificación posterior

- 16 pruebas automatizadas aprobadas: 12 del detector y 4 de fixtures. Incluyen reproducción byte a byte en un directorio temporal; las cinco entradas originales no se sobrescribieron.
- Nueva pasada CPU de los cinco casos en un directorio temporal: predicciones, cajas, confianzas, matches y métricas exactamente iguales a las evidencias guardadas. Se conserva el resultado conocido: 47 aciertos, 0 falsos positivos y 1 omisión sobre 48 componentes.
- Las tres categorías están presentes; el plano vacío devuelve cero detecciones. El modelo permanece en CPU y sin CUDA disponible en el runtime utilizado.
- El HTML reproducido con la herramienta simplificada coincide byte a byte con el informe existente.
- Hashes de fuentes del detector, pesos, referencias y resultados conservados. Los documentos históricos describen sus verificaciones originales; esta revisión se registra aparte.

## Pendientes

1. Revisión de Bryan antes de autorizar cualquier commit/publicación; toda la implementación sigue sin versionar.
2. Publicación de la base del equipo y acuerdo sobre ubicación/imports, carga PNG/JPEG y contratos de persistencia, contador y respuesta para P3-04.
3. Mantener documentada la baja detección de interruptores en planos reales; esta limpieza no cambia la precisión ni reabre experimentos.
4. Decidir separadamente, si se desea, el destino de las copias locales de empaquetado con pesos y de los metadatos internos del checkpoint. No bloquean la ejecución CPU actual.

P3-04, backend y frontend no se iniciaron.
