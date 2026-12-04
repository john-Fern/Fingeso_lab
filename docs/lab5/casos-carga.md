# Casos de prueba · Funcionalidad Cargar (Persona 1)

Casos de P1-02, P1-05 y P1-06 con las columnas de la plantilla del plan de pruebas (P2-02), para copiarlos en `docs/lab5/plan-pruebas.md`. Prefijos: **PP** particiones y límites del archivo, **PA** API `POST /api/projects`, **PI** interfaz (Pantalla 01). L = `MAX_UPLOAD_MB` (10 MiB); en las pruebas automáticas de la API se reduce a 64 KiB.

Las pruebas PP y PA están automatizadas en `backend/tests/test_carga.py` (`cd backend && pytest`). Las PI se ejecutaron en Chromium con la API y el frontend locales. Resultados anotados el 03-12-2026.

## Particiones y límites del archivo

| Entrada | Partición | Resultado esperado |
| --- | --- | --- |
| 0 bytes | Tamaño inválido | `ArchivoVacio` (422) |
| 1 byte | Tamaño válido, límite inferior | Pasa el control de tamaño |
| L bytes | Tamaño válido, límite superior | Pasa el control de tamaño |
| L+1 bytes | Tamaño inválido | `ArchivoDemasiadoGrande` (413) |
| `plano_conocido.dxf` | Formato admitido y legible | Aceptado |
| `imagen.png` | Formato no admitido | `FormatoNoSoportado` (422) |
| `plano_corrupto.dxf` | Admitido pero ilegible | `ArchivoIlegible` (422) |

## Casos

| ID | RF original | Módulo o ruta | Elemento del LAB4 | Precondición | Entrada | Pasos | Resultado esperado | Resultado real | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PP-01 | RF-02 | `validar_tamano` | ServicioPlanos | — | 0 bytes | Validar tamaño con L | `ArchivoVacio` | `ArchivoVacio` | Aprobado |
| PP-02 | RF-02 | `validar_tamano` | ServicioPlanos | — | 1 byte | Validar tamaño con L | Pasa | Pasa | Aprobado |
| PP-03 | RF-02 | `validar_tamano` | ServicioPlanos | — | L bytes | Validar tamaño con L | Pasa | Pasa | Aprobado |
| PP-04 | RF-02 | `validar_tamano` | ServicioPlanos | — | L+1 bytes | Validar tamaño con L | `ArchivoDemasiadoGrande` | `ArchivoDemasiadoGrande` | Aprobado |
| PP-05 | RF-01, RF-02 | `recibir_plano` | ServicioPlanos, Plano | Carpeta temporal vacía | `plano_conocido.dxf` | Recibir plano | Copia con nombre UUID en `UPLOAD_DIR`; el original no cambia | Copia `<uuid>.dxf` creada | Aprobado |
| PP-06 | RF-02 | `recibir_plano` | ServicioPlanos | — | `imagen.png` | Recibir plano | `FormatoNoSoportado` | `FormatoNoSoportado` | Aprobado |
| PP-07 | RF-02 | `recibir_plano` | ServicioPlanos | Carpeta temporal vacía | `plano_corrupto.dxf` | Recibir plano | `ArchivoIlegible` y la copia se borra | `ArchivoIlegible`, carpeta vacía | Aprobado |
| PP-08 | RF-02 | `recibir_plano` | ServicioPlanos | — | `imagen.png` de 0 bytes | Recibir plano | `ArchivoVacio` (el vacío se revisa antes que la extensión) | `ArchivoVacio` | Aprobado |
| PP-09 | RF-02 | `recibir_plano` | ServicioPlanos | — | `PLANO.DXF` válido | Recibir plano | Aceptado (extensión sin distinguir mayúsculas) | Aceptado | Aprobado |
| PA-01 | RF-01 | `POST /api/projects` | ApiRest → ServicioPlanos | API activa | `name=Casa Lote 12`, `plano_conocido.dxf` | Enviar multipart | 201 `{"project_id": 1, "status": "uploaded"}`; cubicación en `PENDIENTE_ANALISIS` | 201 con el JSON esperado | Aprobado |
| PA-02 | RF-02 | `POST /api/projects` | ApiRest | API activa | `imagen.png` | Enviar multipart | 422 con `detail` | 422 "Formato no soportado…" | Aprobado |
| PA-03 | RF-02 | `POST /api/projects` | ApiRest | API activa | `vacio.dxf` | Enviar multipart | 422 `{"detail": "El archivo está vacío."}` | 422 con ese `detail` | Aprobado |
| PA-04 | RF-02 | `POST /api/projects` | ApiRest | L = 64 KiB | L+1 bytes `.dxf` | Enviar multipart | 413 con `detail`; no se registra nada | 413, sin registro | Aprobado |
| PA-05 | RF-02 | `POST /api/projects` | ApiRest | L = 64 KiB | L bytes `.dxf` no legible | Enviar multipart | No es 413 (pasa el tamaño); 422 por legibilidad | 422 | Aprobado |
| PA-06 | RF-02 | `POST /api/projects` | ApiRest, RNF-02 | API activa | `plano_corrupto.dxf` | Enviar multipart | 422; sin registro ni archivo temporal | 422, sin registro ni archivo | Aprobado |
| PA-07 | RF-01 | `POST /api/projects` | ApiRest | API activa | `name` solo con espacios | Enviar multipart | 422 "Ingresa un nombre para el proyecto." | 422 con ese `detail` | Aprobado |
| PI-01 | RF-01 | `/` y `/cargar` | Frontend, Pantalla 01 | Frontend activo | — | Abrir `/` | Redirige a `/cargar` y muestra "Nueva cubicación" | Redirige a `/cargar` | Aprobado |
| PI-02 | RF-01 | `/cargar` | Pantalla 01 | — | Sin nombre ni archivo | Presionar Subir | Avisos junto a cada campo, sin llamar a la API | "Ingresa un nombre…" y "Selecciona un plano DXF." | Aprobado |
| PI-03 | RF-02 | `/cargar` | Pantalla 01 | API activa | `imagen.png` | Seleccionar y subir | Aviso previo en el navegador y luego el `detail` del 422 junto al campo | Aviso amarillo y "Formato no soportado…" | Aprobado |
| PI-04 | RF-02 | `/cargar` | Pantalla 01 | API activa | `plano_corrupto.dxf` | Seleccionar y subir | `detail` del 422 junto al campo | "No se pudo leer el plano…" | Aprobado |
| PI-05 | RF-01 | `/cargar` | Pantalla 01 | API lenta (1,5 s) | `plano_conocido.dxf` | Subir | Botón desactivado con "Subiendo plano…" | Desactivado con ese texto | Aprobado |
| PI-06 | RF-01, RF-03 | `/cargar` → `/proyectos/:id` | Pantalla 01 → 02 | API activa | `plano_conocido.dxf` | Subir | 201 y navegación a `/proyectos/<id>` | Navega a `/proyectos/1` | Aprobado |
