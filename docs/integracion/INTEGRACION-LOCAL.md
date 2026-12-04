# Integración local ML — P3-04 / P3-05

Fecha: 03-12-2026. Informe de la integración local previa a publicación. Para la revisión y distribución posteriores, ver [PUBLICACION.md](PUBLICACION.md). No hubo entrenamiento ni cambios en las ramas originales.

## Git y ubicación

El traslado fuera de OneDrive dejó enlaces obsoletos en el worktree. Se repararon con `git worktree repair`, sin cambiar historial ni contenido.

- Respaldo de Bryan: rama local de respaldo P3-03, commit `f312b24` (`feat(ml): preserve CPU detector and reproducible P3-02 fixtures`). Su árbol de trabajo quedó limpio.
- Base elegida tras `git fetch origin`: `origin/feature/lab5-carga`, `1ae4b1f`.
- `origin/base/esqueletos`: `7e279ba`, incorporado en la rama de carga.
- `origin/main` y `origin/lab5`: `99a7ac8`. No se modificaron.
- Nueva rama sin upstream: `feature/lab5-integracion-ml`, worktree hermano `Fingeso_lab-integracion`.
- Se aplicó el respaldo con cherry-pick **sin commit**. Conflicto add/add únicamente en `.gitignore`, resuelto conservando ambas listas de exclusiones. No queda operación Git pendiente ni conflicto sin resolver.
- Al cerrar la integración inicial, los cambios quedaron locales sin commit. La revisión posterior para publicación se documenta en PUBLICACION.md.
- `.runtime/`, entornos, node_modules, dist, cachés, uploads y metadatos de empaquetado están ignorados. Los únicos pesos entregables son los seleccionados; no se copiaron los experimentos ni PDF originales.

## Implementación

| Archivo | Cambio |
|---|---|
| `backend/app/routers/analisis.py` | P3-04 real: consulta proyecto, invoca `detect()`, reemplaza resultados dentro de la transacción del repositorio y responde con el contrato existente. Ruta síncrona en pool de FastAPI. |
| `backend/app/local_demo.py` | Adaptador temporal en memoria, IDs, conteo y respuesta, y GET de resultados exclusivamente para la demo. No es PostgreSQL ni la implementación definitiva de P2. |
| `backend/app/dependencies.py` | Selecciona memoria y validación raster solamente con `LAB5_LOCAL_ML=1`. Sin esa variable permanece el 503 pendiente de persistencia. |
| `backend/app/main.py` | Registra la consulta temporal de resultados solo en modo local. El router de resultados de Boris queda intacto. |
| `backend/app/services/servicio_planos.py` | Parámetro opcional `raster` para extensión, contenido y decodificación PNG/JPEG; conserva validación de vacío, tamaño, UUID y limpieza. El camino DXF original se mantiene para no romper su implementación/pruebas; no se usa en la demo ni detecta símbolos. |
| `frontend/src/pages/PaginaAnalisis.tsx` y CSS | Botón Analizar, estado ocupado, bloqueo de doble envío, errores/reintento, consulta al recargar y resumen mínimo de cantidades/componentes. No implementa edición, confirmación o exportación P2. |
| `frontend/src/constants/archivo.ts`, `utils/archivo.ts`, `pages/PaginaCarga.tsx` | Selector, validación previa y textos PNG/JPG/JPEG. Se conserva el flujo de carga de Jon. |
| `frontend/src/services/api.ts` | Solo se adapta el mensaje de formato del modo simulado existente; la demo usa el conector HTTP sin modificar su contrato. |
| `p3_detector_ml/detector.py` | Conserva una referencia al lector original de Pillow antes de cargar YOLO. Corrige imágenes corruptas después de la primera inferencia sin instalar soporte HEIF. |
| `.gitattributes`, `tools/generate_ml_fixtures.py` | JSON con LF en Git y en el generador para reproducción exacta después del checkout Windows. No cambia posiciones, símbolos, PNG ni etiquetas. |
| `backend/tests/test_analisis_ml.py` | 17 casos de integración, incluidos cinco planos y JPEG con YOLO real, reanálisis concurrente, errores y activación explícita de demo. |
| `tools/run_local_backend.ps1`, `run_local_frontend.ps1` | Arranque local, un worker, loopback y modo simulado del frontend desactivado. |
| `tools/test_local_flow.py` | Navegador Chromium contra los servidores reales; carga, botón, cantidades, recarga, reanálisis y errores. |
| `docs/integracion/` | Este informe, capturas, respuestas y verificación técnica. |

El puerto provisional `RepositorioAnalisis` requiere `transaccion`, `buscar_cubicacion`, `reemplazar_detecciones`, `marcar_fallida` y `armar_respuesta`. Debe adaptarse a las firmas definitivas de Boris; no se declara resuelta la integración PostgreSQL.

## Contrato y errores

Se mantienen `POST /api/projects`, `POST /api/projects/{id}/analyze` y, solo en la demo, `GET /api/projects/{id}/results`.

La respuesta de análisis contiene exactamente `project_id`, `status`, `symbols`, `counts`, `total`. Cada símbolo contiene `id/type/x/y`; siempre aparecen las tres categorías, incluso en cero. Los IDs los asigna el repositorio temporal; las coordenadas son píxeles del raster original. Las cajas/confianzas siguen disponibles en la API independiente del detector, sin ampliar el contrato REST del equipo.

- Proyecto ausente: 404.
- Entrada corrupta o formato incorrecto: 422.
- Tamaño superior al límite de carga: 413.
- Archivo ilegible al analizar: estado FALLIDA, motivo interno y 422; no se muestran resultados anteriores como vigentes.
- Pesos/runtime ausentes: FALLIDA y 503; no se culpa al archivo del usuario.
- Error de inferencia: FALLIDA y 500.
- Reanálisis: reemplaza detecciones, no acumula filas.
- Los errores se propagan después de salir del contexto de transacción para que el estado FALLIDA pueda persistirse en el futuro adaptador SQL.

## Modelo y dependencias

Pesos del mismo modelo, con metadatos locales saneados para distribución: `yolo11n-electrico-cl-v1.pt`, SHA-256
`48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe`.

Configuración intacta: CPU; confianza L/E/I 0,35/0,35/0,25; segmentos 640; solapamiento 128; región exclusiva; NMS global entre categorías IoU 0,45. Se reutiliza la instancia compartida del detector. No se entrenó ni se descargó otro modelo.

Se reutilizó el entorno ML existente para Python y se instalaron las dependencias del `backend/requirements.txt` publicado por Jon. El detector se instaló editable con `--no-deps`; PyTorch, Ultralytics y Pillow se conservaron. Node se instaló mediante `npm ci`, sin cambiar package.json ni package-lock.

Para un entorno nuevo, desde la raíz del worktree:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
npm --prefix frontend ci
```

La licencia y procedencia permanecen en `p3_detector_ml/models/`. Se eliminaron seis rutas locales de una copia de distribución, preservando el original fuera de esta rama. Los tensores y las predicciones son idénticos; evidencia en `modelo-distribucion.json`.

## Ejecutar localmente

Desde la raíz de **Fingeso_lab-integracion**, en dos terminales:

```powershell
# Terminal 1: entorno ML existente, expresado como ruta relativa.
.\tools\run_local_backend.ps1 -Python '..\lab5-p3-01-ml-poc\yoloe-visual\.venv\Scripts\python.exe'

# O, si se creó el entorno nuevo:
# .\tools\run_local_backend.ps1 -Python '.\.venv\Scripts\python.exe'

# Terminal 2:
.\tools\run_local_frontend.ps1
```

Abrir [frontend](http://127.0.0.1:5173/cargar) y [OpenAPI](http://127.0.0.1:8000/docs).
Los scripts fijan `LAB5_LOCAL_ML=1`, `VITE_USE_MOCK=false`, uploads en `.runtime/uploads` y CORS local. Un solo worker, sin reload: **la memoria no persiste al reiniciar y no se comparte entre procesos**. Los PNG subidos sí quedan en la carpeta temporal ignorada. Es un modo de prueba que no debe desplegarse como persistencia definitiva. Para detener cada servicio, Ctrl+C en su terminal.

Subir `tests/fixtures/ml/01_sencillo.png`, pulsar Analizar y esperar: se muestran 2 luminarias, 2 enchufes y 2 interruptores. No subir imágenes anotadas ni la vista conjunta.

## Pruebas y evidencias

- Antes de integrar: 16 pruebas P3 y 18 pruebas originales del backend aprobadas.
- Después de integrar: **35 pruebas del backend** (18 originales + 17 de integración) y **16 del detector/fixtures** aprobadas.
- Cinco PNG: coincidencia de categorías y coordenadas con las predicciones guardadas (tolerancia de 0,001 píxel); cantidades 6, 11, 24, 0 y 6. Se conserva la omisión conocida del plano intermedio.
- JPEG: carga y análisis reales, comparados con `detect()` directo. No se presupone que la compresión conserve exactamente las detecciones del PNG.
- Reanálisis concurrente: reemplazo sin duplicados y misma instancia del modelo.
- `npm run build`: TypeScript y Vite correctos.
- Navegador real con API real: carga 201, análisis 200, resumen/listado, recarga y reanálisis. Plano vacío con tres ceros, PNG corrupto 422 y proyecto ausente 404. Sin errores JavaScript de página.
- [Resultados HTTP del navegador](navegador.json), [captura de análisis](01_sencillo-navegador.png), [caso vacío](04_sin_componentes-navegador.png), [captura móvil](carga-movil.png), [verificación técnica](verificacion.json).

Para repetir sin sobrescribir la evidencia:

```powershell
# Con el Python del entorno instalado:
python -m pytest -c backend/pytest.ini backend/tests -q
python -m unittest discover -s tests -v
npm --prefix frontend run build

# Opcional: Playwright solo para desarrollo; no es dependencia del backend.
# Se utilizó la instalación de Playwright/Chromium ya disponible.
# En otro equipo: python -m pip install playwright; python -m playwright install chromium
python tools/test_local_flow.py --output .runtime/browser-check
```

No se usaron detecciones simuladas en las pruebas de integración/API/navegador. Las pruebas unitarias históricas del motor conservan su predictor de prueba para geometría/errores; son distintas de la prueba de YOLO real.

## Incidencias y pendientes

1. **Boris:** faltan PostgreSQL, repositorio transaccional, contador/respuesta y GET definitivo. Retirar el adaptador temporal al conectar P2 y acordar las firmas del puerto.
2. **Resultados:** el resumen añadido permite comprobar P3-05; tabla/listado definitivos, edición/confirmación, exportación y otras funcionalidades P2 no se implementaron.
3. **Jon:** coordinar aceptación definitiva PNG/JPEG y la política de PDF/rasterización. La ruta original DXF se conserva, pero el flujo de prueba rechaza DXF.
4. **Visual móvil:** a 390 px se observó desbordamiento horizontal en la pantalla de carga. Se documenta sin ampliar esta integración al diseño responsive de Jon.
5. **Modelo:** persiste la baja sensibilidad a interruptores en planos reales. Los buenos casos sintéticos no demuestran generalización.
6. **Runtime de pruebas:** Starlette emite una advertencia de deprecación sobre su cliente HTTP de pruebas. No afecta las 35 pruebas ni se cambiaron dependencias del compañero para silenciarla.
7. **Git:** revisar esta integración antes de autorizar un commit de integración/publicación. El respaldo está protegido; `main`, `lab5` y las ramas del compañero siguen intactas.
