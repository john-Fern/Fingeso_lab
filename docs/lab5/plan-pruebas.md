# Plan de pruebas · LAB5

Plantilla común del equipo (P2-02). Cada integrante agrega sus casos en la sección de su
funcionalidad, con las mismas columnas y prefijos, para que el plan se pueda revisar y
entregar como un solo documento.

## Cómo llenar la tabla

| Columna | Qué va |
| --- | --- |
| ID de prueba | Prefijo + número de dos dígitos, sin repetir (ver prefijos). |
| RF original | Identificador de la ERS del LAB2 (`RF-04`, `RNF-02`…). Varios separados por coma. |
| Módulo o ruta | Archivo, función o ruta de la API que se prueba (`POST /api/projects`, `count_components`). |
| Elemento del LAB4 | Clase o componente del diseño (ServicioPlanos, RepositorioCubicaciones, Pantalla 02…). |
| Precondición | Estado necesario antes de empezar. `—` si no hay. |
| Entrada | Datos o archivo usados. |
| Pasos | Acciones, en orden y en pocas palabras. |
| Resultado esperado | Lo que debe pasar, con códigos HTTP y valores concretos. |
| Resultado real | Lo que pasó al ejecutarla. Vacío si no se ha ejecutado. |
| Estado | `Pendiente`, `Aprobado`, `Rechazado` o `Bloqueado` (no se pudo ejecutar). |

**Prefijos del ID**

| Prefijo | Tipo de prueba |
| --- | --- |
| PF | Frontend: pantallas y componentes de React |
| PA | API y backend: rutas, servicios y repositorio |
| PD | Detección y conteo de símbolos |
| PP | Particiones y casos límite de una entrada |

Las pruebas automáticas llevan el ID en el nombre de la función (`test_pa11_…`) para
encontrarlas desde la tabla. Las pruebas manuales indican en Resultado real la fecha y el
navegador o comando usado.

**Fila de ejemplo (copiar y completar)**

| ID | RF original | Módulo o ruta | Elemento del LAB4 | Precondición | Entrada | Pasos | Resultado esperado | Resultado real | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PA-00 | RF-00 | `ruta o función` | Clase del LAB4 | — | Datos de entrada | 1. … 2. … | Código y valores esperados | | Pendiente |

## Funcionalidad Cargar (Persona 1)

Casos PP-01 a PP-09, PA-01 a PA-07 y PI-01 a PI-06 en [casos-carga.md](casos-carga.md),
con estas mismas columnas.

## Funcionalidad Revisar (Persona 1, LAB 6)

T05 a T11 · RF-08 a RF-11 · CU-03. Casos RV-U01 a RV-U10 (componentes), RV-I01 a RV-I16
(integración en SQLite y PostgreSQL) y RV-S01 a RV-S07 (sistema en el navegador y por HTTP),
priorizados por riesgo y con su ciclo de defectos en
[docs/lab6/revision/PLAN-PRUEBAS.md](../lab6/revision/PLAN-PRUEBAS.md).

## Funcionalidad Exportar, historial y catálogo (Persona 2, LAB 6)

T12 a T15 · RF-12, RF-13, «Consultar historial» y «Reexportar cubicación» del informe de cambios.
Casos EX-U01 a EX-U14 (componentes, pytest y Node), EX-I01 a EX-I12 (integración en SQLite y
PostgreSQL) y EX-S01 a EX-S08 (sistema por HTTP, en Excel y en el navegador), priorizados por
riesgo y con su ciclo de defectos en
[docs/lab6/exportacion/PLAN-PRUEBAS.md](../lab6/exportacion/PLAN-PRUEBAS.md). El plan de todo el
equipo para el LAB6 está en [docs/lab6/PLAN-PRUEBAS.md](../lab6/PLAN-PRUEBAS.md).

## Funcionalidad Analizar (Persona 3)

T01 · Regresión de análisis en LAB 6. [Ejecución y evidencias T00–T04](../lab6/incremento-1/README.md). Todas las entradas son imágenes excepto los rechazos explícitos.

| Caso | Requisitos | Nivel, entrada y pasos | Resultado esperado | Ejecución |
|---|---|---|---|---|
| CP-01/05/06 | RF-01/04/05 | Integración, test_analisis_ml.py, cargar cinco PNG y JPEG con YOLO CPU y repositorio de memoria | 200 y categorías/centros según contrato | Consultar registro del incremento |
| CP-02/03 | RF-02 | Integración, test_analisis_ml.py, vacío, corrupto, extensión falsa, tamaño | 422 o 413 sin archivo ni alta | Registro del incremento |
| CP-07/08 | RF-06/07 | Unitarias PD-11–13 y sistema en Chromium, sencillo y vacío | 2/2/2 y 0/0/0 | Registro del incremento |
| CP-11/12/16 | RF-04–07, RNF-02 | Sistema, test_sistema_ml.py, API real en dos procesos sucesivos, misma base de pruebas, dos POST concurrentes | JSON idéntico tras reinicio, 6 filas y hash intacto | Registro del incremento |
| CP-14 | RF-04 | Integración aislada, simular ausencia de pesos o copia dañada | 503 o 422, estado fallido | Registro del incremento |
| CP-15 | RNF-01 | Sistema, PNG 1920 × 1080, tres POST con modelo caliente | Cada uno ≤120 s en el entorno local | Registro del incremento |

PA-26–32 usan detecciones guardadas. Los casos heredados de carga DXF se ejecutan con su configuración propia y no acreditan soporte del formato en ML.

## Funcionalidad Resultados y persistencia (Persona 2)

Pruebas automáticas en `backend/tests/test_repositorio.py`, `test_respuesta.py` y
`test_resultados.py`. Se ejecutaron
el 03-12-2026 en SQLite y en PostgreSQL 16 real (`TEST_DATABASE_URL`). Los casos PD y PA-26 a
PA-32 usan las predicciones reales del modelo guardadas en `docs/p3-02/results/` en lugar de
cargar YOLO; el análisis con el modelo en vivo lo cubren las pruebas de Persona 3.

| ID | RF original | Módulo o ruta | Elemento del LAB4 | Precondición | Entrada | Pasos | Resultado esperado | Resultado real | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PA-11 | RF-05 | `app/models` | Plano, Cubicacion, Deteccion | Base vacía | — | Crear las tablas y leer sus columnas | `plano`, `cubicacion` y `deteccion` con las columnas acordadas en T00 | Columnas iguales | Aprobado |
| PA-12 | RF-01 | `crear_plano` | RepositorioCubicaciones | Base vacía | Nombre, archivo y ruta temporal | Crear el plano; leerlo desde otra sesión | Plano guardado con su cubicación en `PENDIENTE_ANALISIS` y sin motivo | Guardado y confirmado | Aprobado |
| PA-13 | RF-07 | `buscar_cubicacion`, `listar_detecciones` | RepositorioCubicaciones | Base vacía | `project_id` 999 | Buscar, listar y reemplazar | `None` al buscar; `ProyectoNoEncontrado` al listar y reemplazar | Como se esperaba | Aprobado |
| PA-14 | RF-05 | `reemplazar_detecciones`, `listar_detecciones` | RepositorioCubicaciones, Deteccion | Plano creado | 3 detecciones (L, E, I) | Reemplazar; listar desde otra sesión | 3 símbolos con IDs crecientes, mismos tipos y coordenadas; estado `PENDIENTE_REVISION` | Como se esperaba | Aprobado |
| PA-15 | RF-04, RF-05 | `reemplazar_detecciones` | RepositorioCubicaciones | Plano con 3 detecciones | 2 detecciones | Reanalizar | Quedan 2 filas en `deteccion`; no se acumulan | 2 filas | Aprobado |
| PA-16 | RF-04 | `marcar_fallida` | RepositorioCubicaciones, Cubicacion | Plano con 3 detecciones | Motivo de error | Marcar fallida; luego reanalizar | `FALLIDA`, motivo guardado y sin detecciones; un análisis exitoso borra el motivo | Como se esperaba | Aprobado |
| PA-17 | RF-05 | `reemplazar_detecciones` | RepositorioCubicaciones | Plano con 3 detecciones | Lista con tipo `mueble` | Reemplazar | `ValueError`; siguen las 3 detecciones anteriores | Como se esperaba | Aprobado |
| PA-18 | RF-05 | `reemplazar_detecciones` | Deteccion | Plano creado | Detección con `x` e `y` nulas | Reemplazar y listar | Se guarda con `x` e `y` nulas | Nulas | Aprobado |
| PA-19 | RNF-04 | `transaccion` | RepositorioCubicaciones | Plano creado | 3 detecciones | Reemplazar dentro de una transacción que falla | Se revierte todo: estado `PENDIENTE_ANALISIS` y sin detecciones | Revertido | Aprobado |
| PA-20 | RF-07 | `RepositorioCubicaciones` | Repositorio central (PostgreSQL) | Plano analizado | — | Cerrar todas las conexiones, como al reiniciar el backend, y consultar de nuevo | Estado y 3 detecciones siguen guardados (CP-11 del informe) | Persisten | Aprobado |
| PA-21 | RF-04, RNF-04 | `transaccion`, `buscar_cubicacion` | RepositorioCubicaciones | PostgreSQL, plano creado | 2 análisis a la vez | Dos hilos reemplazan las detecciones del mismo plano | 3 filas, no 6: el segundo análisis espera al primero | 3 filas (sin el bloqueo quedan 6) | Aprobado |
| PA-22 | RF-07 | `ESTADO_API` | Cubicacion | — | Los tres estados | Comparar con el contrato | `uploaded`, `analyzed`, `failed` | Iguales | Aprobado |
| PA-23 | RF-01 | `POST /api/projects` | ApiRest → RepositorioCubicaciones | API con repositorio real | `plano_conocido.dxf` | Enviar multipart; leer la base | 201 y plano guardado en `PENDIENTE_ANALISIS` | 201 y fila guardada | Aprobado |
| PD-11 | RF-06 | `count_components` | Cubicacion (cálculo de totales) | — | Lista vacía | Contar | `{luminaria: 0, enchufe: 0, interruptor: 0}` | Las tres claves en 0 | Aprobado |
| PD-12 | RF-06 | `count_components` | Cubicacion (cálculo de totales) | — | Predicciones de `01_sencillo`; 8 luminarias solas | Contar | 2, 2 y 2; con solo luminarias, 8, 0 y 0 | Como se esperaba | Aprobado |
| PD-13 | RF-06 | `count_components` | Cubicacion | — | Tipo `mueble` | Contar | `ValueError` | `ValueError` | Aprobado |
| PA-24 | RF-07, RNF-04 | `armar_respuesta` | Cubicacion, contrato REST | — | Cubicación analizada con 6 símbolos; cubicación sin análisis | Armar la respuesta | Solo las claves `project_id`, `status`, `symbols`, `counts`, `total`; total 6 = suma de counts; sin símbolos, todo en 0 | Como se esperaba | Aprobado |
| PA-25 | RF-07, RNF-04 | `RepositorioCubicaciones.armar_respuesta` | RepositorioCubicaciones | Plano con las 6 detecciones guardadas | `project_id` | Armar la respuesta desde otra sesión | Mismos tipos y coordenadas que lo guardado; total 6 | Como se esperaba | Aprobado |
| PA-26 | RF-07 | `GET /api/projects/{id}/results` | ApiRest → RepositorioCubicaciones | API con repositorio real | `id` 999 | Consultar | 404 `{"detail": "El proyecto no existe."}` | 404 con ese `detail` | Aprobado |
| PA-27 | RF-07 | `GET /api/projects/{id}/results` | ApiRest | Plano cargado sin analizar | `plano_conocido.dxf` | Cargar; consultar | 409; `detail` indica que falta analizar | 409 "El plano aún no se ha analizado…" | Aprobado |
| PA-28 | RF-04 a RF-07, RNF-04 | `POST /analyze`, `GET /results` | ApiRest, RepositorioCubicaciones | Plano cargado | Predicciones de `01_sencillo` | Analizar; consultar | 200 y la consulta es idéntica al análisis: 2, 2 y 2; total 6; 6 IDs distintos | Idénticas | Aprobado |
| PA-29 | RF-06, RF-07 | `GET /api/projects/{id}/results` | ApiRest | Plano cargado | Predicciones de `04_sin_componentes` (vacías) | Analizar; consultar | 200, `symbols: []`, cantidades en 0 y `total: 0` | Como se esperaba | Aprobado |
| PA-30 | RF-04, RF-07 | `GET /api/projects/{id}/results` | ApiRest, Cubicacion | Plano analizado con éxito | El detector falla con `PlanoIlegibleError` | Reanalizar; consultar | Análisis 422; consulta 409 con el motivo en `detail`; estado `FALLIDA` y sin detecciones viejas | Como se esperaba | Aprobado |
| PA-31 | RF-04, RF-05 | `POST /analyze`, `GET /results` | RepositorioCubicaciones | Plano cargado | Predicciones de `01_sencillo` | Analizar dos veces; consultar | La consulta es igual al segundo análisis; 6 símbolos, sin duplicar | 6 símbolos | Aprobado |
| PA-32 | RF-07 | `GET /api/projects/{id}/results` | Repositorio central (PostgreSQL) | Plano analizado | — | Cerrar todas las conexiones; consultar | 200 con la misma respuesta del análisis (CP-11 del informe) | Igual | Aprobado |

### Pantalla 02 · Tabla de resultados y símbolos (P2-05)

Pruebas manuales del 03-12-2026 en Google Chrome (automatizadas con Playwright), con la API y
PostgreSQL reales. En el equipo de prueba no había PyTorch, así que `detect()` devolvió las
predicciones reales guardadas del modelo para cada plano sintético; el resto del flujo es el de la demo.

| ID | RF original | Módulo o ruta | Elemento del LAB4 | Precondición | Entrada | Pasos | Resultado esperado | Resultado real | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PF-01 | RF-04, RF-06, RF-07 | `/proyectos/:id` (`PaginaAnalisis`, `TablaResultados`, `ListaSimbolos`) | Pantalla 02 | API, PostgreSQL y frontend activos | `01_sencillo.png` | Cargar; Analizar plano; recargar la página | Estado «Pendiente de análisis» y luego «Pendiente de revisión»; Luminaria 2, Enchufe 2, Interruptor 2, Total 6; 6 símbolos con ID; lo mismo tras recargar | Como se esperaba | Aprobado |
| PF-02 | RF-06, RF-07 | `TablaResultados`, `ListaSimbolos` | Pantalla 02 | Frontend activo | `04_sin_componentes.png` | Cargar; analizar | Aviso «Sin símbolos»; las tres categorías en 0 y Total 0; lista sin símbolos | Como se esperaba | Aprobado |
| PF-03 | RF-05 | `ListaSimbolos` | Pantalla 02, Deteccion | Plano de PF-01 analizado | `x` e `y` nulas en un símbolo (cambiadas en la base) | Recargar la página | La fila muestra «—» en X e Y | `#1 Luminaria — —` | Aprobado |
| PF-04 | RF-04 | `PaginaAnalisis` | Pantalla 02 | Frontend activo | PNG en blanco que el detector no reconoce | Cargar; analizar; recargar | Estado «Fallida» con el motivo y la opción de reintentar; tras recargar sigue «Fallida» (409) | Como se esperaba | Aprobado |
| PF-05 | RF-07 | `PaginaAnalisis` | Pantalla 02 | Frontend activo | `/proyectos/999` | Abrir la ruta | «El proyecto no existe.» y botón Analizar desactivado | Como se esperaba | Aprobado |
| PF-06 | RNF-03 | `/proyectos/:id` | Pantalla 02 | Plano de PF-01 analizado | Pantalla de 375 px | Abrir la página | Sin desplazamiento horizontal de la página | Las tablas se desplazan dentro de su tarjeta, pero la página se desborda 122 px por el menú del encabezado (`Encabezado`, compartido con la Pantalla 01) | Rechazado |
