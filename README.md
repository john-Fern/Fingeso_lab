# CubicaPlanos · LAB 6

Python 3.12, Node 24, Docker Desktop con Compose y PowerShell. Desde la raíz del clon, con Docker activo:

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install -e . -r backend/requirements.txt
npm --prefix frontend ci
& $py tools/lab6.py db
& $py tools/lab6.py test
node --test frontend/tests/visor.test.mjs frontend/tests/revision.test.mjs frontend/tests/exportacion.test.mjs
.\tools\run_local_backend.ps1 -Python $py
```

En otra terminal de la misma carpeta, ejecutar `.\tools\run_local_frontend.ps1`. Abrir [Nueva cubicación](http://127.0.0.1:5176/cargar) y cargar `tests/fixtures/ml/01_sencillo.png`. Debe haber 2 luminarias, 2 enchufes y 2 interruptores al analizar. [FastAPI](http://127.0.0.1:8006/docs) usa YOLO11n en CPU con los [pesos distribuidos](p3_detector_ml/models/model.json). Compilar con `npm --prefix frontend run build`.

El comando db prepara una contraseña aleatoria en `.runtime/postgres.env` y arranca PostgreSQL 16 en 127.0.0.1:55436. Si existe el contenedor de la etapa 0 lo reutiliza. Conservar ese archivo junto con el volumen fingeso_lab6_data y las copias de .runtime/uploads. Esperar a que PostgreSQL esté listo tras reiniciar Docker. Para reiniciar únicamente la API, Ctrl+C en su terminal y repetir el comando de backend. No eliminar los volúmenes.

El lanzador local fija PostgreSQL, PNG/JPEG, 10 MiB y los puertos de LAB 6. La aplicación usa lab6_local. El comando test crea lab6_pytest si falta y recrea sus tablas. El modo heredado de carga se activa solo en pruebas específicas. Para desarrollo manual consultar .env.example. El simulador de Pages no verifica la integración.

Después de analizar se puede revisar la cubicación (LAB6 · T05 a T11): cambiar el tipo de un símbolo en la lista, excluirlo o restaurarlo, agregar uno que falte con «Agregar faltante» y un clic en el plano, y confirmar. Al confirmar queda de solo lectura y se borra la copia temporal. La primera vez que la API inicia con esta versión aplica la migración M001 a la base existente, sin borrar datos. [Revisión: qué se hizo y pruebas](docs/lab6/revision/README.md).

Tras subir la imagen, usa + y − para cambiar el zoom y arrastra el plano ampliado. Selecciona un ID después de analizar para centrar su marcador. Ajustar recupera la vista completa. Al recargar se conserva el análisis mientras exista el proyecto y se recupera el plano si su copia sigue disponible.

Una cubicación confirmada se descarga con «Descargar planilla (XLSX)» (LAB6 · T12 y T13). Historial lista las confirmadas, permite buscarlas por nombre, abrirlas en solo lectura y volver a descargar la planilla sin el plano (T14). Catálogo de componentes elige qué categorías registran los próximos análisis; tiene que quedar al menos una y lo ya confirmado no cambia (T15). [Exportación, historial y catálogo: qué se hizo y pruebas](docs/lab6/exportacion/README.md).

**Detector de la entrega.** La aplicación emplea el YOLO11n publicado. Verifica las propuestas sobre el plano antes de confirmar. Los candidatos y recortes privados quedan fuera del clon. [Evaluación independiente y límites](docs/lab6/ml/final/README.md) · [Adaptadores opcionales de PDF y DXF](docs/lab6/ml/adaptadores.md). El formulario acepta PNG y JPEG.

Para incluir los ensayos de rasterización instala `& $py -m pip install -r tools/ml6/requirements-inputs.txt`. Las pruebas de navegador requieren un Python con Playwright y Chromium instalado, indicado en `LAB6_BROWSER_PYTHON`. Consulta el [plan de ejecución](docs/lab6/PLAN-PRUEBAS.md) para los casos opcionales. Tres verificaciones de ML usan material privado y se omiten en una copia limpia.

**[Documento técnico final del LAB6](docs/lab6/DOCUMENTO-FINAL.md)** · [Plan de pruebas consolidado](docs/lab6/PLAN-PRUEBAS.md) · [Exportación, historial y catálogo](docs/lab6/exportacion/README.md) · [Revisión y confirmación](docs/lab6/revision/README.md) · [Visor, pruebas unitarias y recorrido opcional con Chromium](docs/lab6/incremento-1/README.md) · [Diagnóstico y pruebas](docs/lab6/README.md) · [Requisitos](docs/lab6/REQUISITOS.md) · [Plan](docs/lab6/PLAN.md).
