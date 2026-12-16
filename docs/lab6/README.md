# LAB 6 · Estado de la aplicación

**T00–T04 completadas en la rama local.** [Primer incremento, pruebas y capturas](incremento-1/README.md) · [Ejecución vigente](../../README.md) · [Plan](PLAN.md) · [Requisitos](REQUISITOS.md)

El visor recupera el plano por ID, muestra los centros de YOLO y permite localizar cada detección desde la lista. La revisión sigue siendo informativa. El diagnóstico siguiente corresponde al punto de partida y conserva las incidencias originales.

## Diagnóstico de partida

16 de diciembre de 2026 · Etapa 0 · [Repositorio](https://github.com/john-Fern/Fingeso_lab) · [Plan de trabajo](PLAN.md) · [Matriz de requisitos](REQUISITOS.md)

**La versión entregada ejecuta el flujo de análisis inicial.** Una cubicación pendiente de revisión se puede recuperar por ID. Aún no existe una cubicación confirmada que se pueda consultar desde un historial o exportar. Esta distinción importa porque la revisión humana es el control principal ante omisiones del detector.

## Versión recuperada

La portada del informe dentro de `LAB5 Alcarruz-Fernandez-Troncoso.zip` y la copia de grabación coinciden con [d2ce661461b495c73db929bdc11387072e2a71aa](https://github.com/john-Fern/Fingeso_lab/commit/d2ce661461b495c73db929bdc11387072e2a71aa), PR #29 de lab5. No hay etiqueta de entrega ni rama lab6. No encontré cambios de producto posteriores en las ramas publicadas. La publicación de Pages referencia ese commit y no acredita una API en producción.

| Rama remota | Punta | Alcance |
|---|---|---|
| main | 99a7ac8 | Inicio |
| base/esqueletos | 7e279ba | Estructura base y Pages |
| feature/lab5-carga | 1ae4b1f | Carga y validación |
| feature/lab5-integracion-ml | 42a499c | Detector, fixtures, API y React |
| feature/lab5-resultados | 24614d1 | PostgreSQL, contador, GET y tabla |
| lab5 | d2ce661 | Integración final, mismo árbol que 24614d1 |
| gh-pages | 13a8039 | Despliegue estático |

Cuatro PR integrados, ninguno abierto. [#26](https://github.com/john-Fern/Fingeso_lab/pull/26) incorporó las bases, [#27](https://github.com/john-Fern/Fingeso_lab/pull/27) la carga, [#28](https://github.com/john-Fern/Fingeso_lab/pull/28) el repositorio y plan, [#29](https://github.com/john-Fern/Fingeso_lab/pull/29) los resultados. Consulté por separado los issues cerrados. Hay 25 abiertos y 0 cerrados. Los de Bryan son #6, #9, #10, #13, #16, #20, #21 y #24. Los textos sobre bloques de #6 y #10 están desactualizados. #24 es una propuesta de corrección que aún no existe. No usar el estado abierto como medida de avance. [Inventario y responsables](evidencia/github.csv) · [Historial](evidencia/historial.txt).

## Copias anteriores

Las copias anteriores se mantienen separadas del clon de LAB 6.

| Carpeta | Estado observado |
|---|---|
| Fingeso_lab | main, limpia. No sirve como base de producto |
| Fingeso_lab-grabacion | HEAD separado en d2ce661, limpia. Última versión publicada |
| Fingeso_lab-integracion | 42a499c, limpia, coincide con la rama ML publicada |
| Fingeso_lab-p3-03 | f312b24, limpia, commit local del detector de respaldo. No trasladar sus pesos al repositorio de entrega |
| Fingeso_lab-final | 24614d1 más cambios sin publicar. Es la que tiene más elementos de soporte locales |
| lab5-p3-01-ml-poc | Experimentos, originales de Casa C, pesos de entrenamiento y entorno Python reutilizado. Externo al clon |

En la copia final siguen modificados `.env.example`, `README.md`, `compose.yaml` y un comentario del contrato de `backend/app/routers/analisis.py`. Siguen sin seguimiento `docs/final/` y seis herramientas, prepare_final_env, run_final_backend, run_final_frontend, run_final_tests, verify_final_api y verify_final_browser. Conservarlas como referencia y revisar su configuración antes de reutilizarlas. Ninguna fue fusionada. No se eliminaron avances ni se cambiaron ramas anteriores.

El SHA-256 observado del checkpoint original es `7016d11c691c8c85cd45407cc1967e130a6f0a1d7bbe0549f417b8e3af736411`. La copia distribuida es `48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe`. La diferencia concuerda con el [saneamiento histórico de metadatos](../integracion/modelo-distribucion.json). No se reentrenó ni cambió el archivo. [Procedencia, licencia y configuración](../../p3_detector_ml/models/model.json).

## Ejecución histórica de etapa 0

Clon independiente del repositorio, rama local `feature/lab6-bryan`, sin seguimiento remoto. El código se mantiene en backend/app, frontend/src y p3_detector_ml. Los tests siguen en backend/tests y tests. Solo se añadieron estos documentos y soporte local ignorado en .runtime. Se reutilizó el entorno Python existente, se priorizó el clon en PYTHONPATH y se instaló el frontend desde su lockfile con npm ci. pip check no encontró dependencias rotas. El Python del proyecto ML y el Python con Playwright son distintos.

- [Nueva cubicación](http://127.0.0.1:5176/cargar) · [API](http://127.0.0.1:8006/docs) · [Proyecto recuperado](http://127.0.0.1:5176/proyectos/1).
- Contenedor Docker `fingeso-lab6-db`, imagen postgres:16, puerto local 55436, volumen `fingeso_lab6_data`. Aplicación y ensayos manuales en `lab6_local`. Tablas descartables de pytest exclusivamente en `lab6_pytest`. PostgreSQL 16.16, esquema SQLAlchemy creado al iniciar. Se preservó la base de demostración anterior.
- Un solo proceso de inferencia. REPOSITORIO=postgres, LAB5_LOCAL_ML=1, VITE_USE_MOCK=false. Vite apunta al puerto 8006. No se necesita CUDA. Se usaron cuatro hilos de cálculo.
- La etapa 0 utilizó un lanzador privado y un entorno Python local. Para ejecutar la versión de equipo, consultar el [README de la raíz](../../README.md). Las pruebas recrean tablas exclusivamente en lab6_pytest.

Para instalar desde cero, el equipo deberá documentar y unificar los lanzadores. El archivo de ejemplo publicado inicia con ML desactivado, la validación heredada admite DXF y la interfaz ofrece imágenes. El comando de backend local activa ML pero fija CORS en 5173. Instalar solo backend/requirements.txt omite las dependencias del detector en pyproject.toml y los paquetes CPU. El estado de salud HTTP no consulta ni la base ni el modelo. En este diagnóstico se contrastó la respuesta con filas SQL y con las predicciones reales.

## Resultados de etapa 0 del 16 de diciembre

| Evidencia | Resultado actual | Interpretación |
|---|---|---|
| [Casos automatizados individuales](evidencia/pruebas.csv) | Backend 79 aprobados, 1 omitido, 26,74 s. Detector 16 aprobados, 0,38 s | 20 casos PostgreSQL incluidos en los 79. PA-21 pasa en PostgreSQL. SQLite no admite el bloqueo FOR UPDATE. Advertencia de deprecación Starlette/httpx |
| Compilación | tsc -b y Vite 8.4.1 correctos, 40 módulos | El proyecto no define suite npm test. La compilación no prueba la interfaz |
| [Sistema HTTP y SQL](evidencia/sistema.json) | PNG y JPG, 201. Antes de analizar 409. Tras analizar 200, GET idéntico y filas coincidentes. ID ausente 404 en GET y POST | YOLO11n en CPU, PyTorch 2.15.0+cpu. API real con pesos del repositorio |
| CP-02 y CP-03 | Vacío, 1 byte, corrupto, PDF, DXF y PNG disfrazado de JPG rechazados con 422. L−1 y L aceptados con 201. L+1 rechazado con 413 | L = 10.485.760 bytes. PNG con relleno para aislar el límite |
| CP-11 y CP-12 | Proyecto 1, PID de arranque 33888 → 19140, mismo inicio de PostgreSQL. GET completo idéntico, incluidos IDs. 6 filas al reanalizar | SHA-256 de ocho entradas y copias sin cambios tras el análisis. La exportación aún no se puede verificar |
| [CP-16 concurrente](evidencia/concurrente.json) | Dos POST reales al proyecto 12, ambos 200. GET y SQL conservan 6 símbolos | Complementa el bloqueo unitario de repositorio. Tras un reanálisis se pueden asignar nuevos IDs |
| [React en Chromium](evidencia/navegador.json) | Cargar, analizar, recargar y reanalizar en dos proyectos. Recuperación del proyecto 1. Sin excepciones JS | [Sencillo 2/2/2](evidencia/01_sencillo.png) y [vacío 0/0/0](evidencia/04_sin_componentes.png). [PF-06 falló](evidencia/PF-06.png) |
| CP-15, medición local | 0,1481 / 0,1466 / 0,1471 s en tres POST con el mismo PNG 1920 × 1080 | Modelo caliente. Plano sencillo sobre fondo blanco, CPU Ryzen 7 9800X3D, 8 núcleos y unos 23 GiB disponibles al sistema. Cumple la meta local de 120 s. Sin extrapolar al equipo mínimo de la ERS |

Las pruebas automatizadas incluyen validadores DXF heredados y dobles de repositorio. Los casos adicionales de sistema usaron servicios reales. La comparación con LAB 5 no muestra regresiones en lo ejecutado. Los 52 controles HTTP y 10 del navegador citados en el informe anterior son históricos. En esta etapa se hicieron las comprobaciones descritas arriba.

| Plano | Referencia manual o generada L/E/I | Salida actual L/E/I |
|---|---|---|
| Sencillo | 2/2/2 | 2/2/2 |
| Intermedio | 5/4/3 | 4/4/3 |
| Muchos componentes | 10/8/6 | 10/8/6 |
| Sin componentes | 0/0/0 | 0/0/0 |
| Distractores | 2/2/2 | 2/2/2 |
| Casa C, iluminación P1 | 8/0/4 | 8/0/0 |
| Casa C, enchufes P1 | 1/9/1 | 2/9/1 |

L/E/I corresponde a luminarias, enchufes e interruptores. Los cinco sintéticos mantienen categoría y coordenadas con tolerancia de 0,001 px respecto a los contratos guardados. La precisión histórica de 47 aciertos sobre 48 sintéticos y 19 sobre 23 reales proviene de [P3-02](../p3-02/README.md). En Casa C se observaron de nuevo los mismos conteos por planta, sin repetir el emparejamiento manual. Hubo 20 predicciones, una falsa positiva y cuatro omisiones en la evaluación histórica. El piso se usó para elegir el modelo. No es una validación externa.
