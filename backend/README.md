# Backend · API Cubicación de planos

API REST en FastAPI (componente ApiRest del LAB4).

## Ejecutar

```bash
docker compose up -d db                             # desde la raíz: PostgreSQL 16 en el puerto 5432
cd backend
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env                           # DATABASE_URL, MAX_UPLOAD_MB, UPLOAD_DIR, CORS_ORIGINS
uvicorn app.main:app --reload --port 8000           # http://localhost:8000/docs
```

Las tablas se crean solas al iniciar la API. Si PostgreSQL no está arriba, la API parte igual
y las rutas que usan el repositorio responden 503 hasta que la base responda.

## Pruebas

```bash
cd backend
pytest
```

Las pruebas del repositorio corren en SQLite. Para repetirlas en PostgreSQL real, usa una
base de prueba (sus tablas se borran en cada prueba):

```bash
TEST_DATABASE_URL=postgresql+psycopg://fiso:fiso@localhost:5432/fiso_test pytest
```

## Estructura

| Archivo | Contenido | Ticket |
| --- | --- | --- |
| `app/main.py` | Crea la app, CORS, `GET /api/health` y registra un router por funcionalidad | P1-01 |
| `app/config.py` | Variables de entorno | P1-01 |
| `app/routers/carga.py` | `POST /api/projects` | P1-04 |
| `app/routers/analisis.py` | `POST /api/projects/{id}/analyze` | P3-04 |
| `app/routers/resultados.py` | `GET /api/projects/{id}/results` | P2-04 |
| `app/services/servicio_planos.py` | ServicioPlanos: valida y guarda la copia temporal | P1-03 |
| `app/dependencies.py` | Inyección del repositorio y de los servicios | P1-04, P2-01 |
| `app/database/conexion.py` | Motor de SQLAlchemy, sesiones y `create_all` | P2-01 |
| `app/database/repositorio.py` | `RepositorioCubicaciones`: único componente que escribe SQL | P2-01 |
| `app/models/` | Tablas `plano`, `cubicacion` y `deteccion`; estados y su nombre en la API | P2-01 |
| `../compose.yaml` | PostgreSQL 16 en el puerto 5432 con volumen | P2-01 |
| `tests/test_carga.py` | Particiones, límites y API de carga | P1-06 |
| `app/detection/counter.py` | `count_components`: cantidad por categoría, siempre con las tres claves | P2-03 |
| `app/services/respuesta.py` | `armar_respuesta`: JSON de resultados desde las detecciones guardadas | P2-03 |
| `tests/test_repositorio.py` | Repositorio, persistencia y concurrencia (PA-11 a PA-23) | P2-01 |
| `tests/test_respuesta.py` | Conteo y armado de la respuesta (PD-11 a PD-13, PA-24, PA-25) | P2-03 |
| `tests/test_resultados.py` | `GET /results`: 404, 409 y 200, flujo completo con PostgreSQL (PA-26 a PA-32) | P2-04 |
| `app/routers/revision.py` | Reclasificar, excluir, agregar faltante, confirmar y cancelar | LAB6 T06–T11 |
| `app/services/servicio_cubicacion.py` | ServicioCubicacion: reglas y modelo de estados de la revisión | LAB6 T05–T11 |
| `app/database/migraciones.py` | Migraciones versionadas (M001) sobre bases con datos | LAB6 T05 |
| `tests/test_revision_unidad.py`, `test_revision_api.py`, `test_sistema_revision.py` | Pruebas RV-U, RV-I y RV-S de la revisión | LAB6 |

## Base de datos (P2-01)

| Tabla | Columnas | Modelo LAB4 |
| --- | --- | --- |
| `plano` | `id` (es el `project_id` de la API), `nombre`, `archivo_original`, `ruta_temporal` | Plano |
| `cubicacion` | `id`, `plano_id`, `estado`, `motivo_error`, `version`, `fecha_revision` | Cubicacion |
| `deteccion` | `id` (ID del símbolo), `cubicacion_id`, `tipo`, `x`, `y`, `origen`, `tipo_original`, `excluida` | Deteccion |
| `item_cubicacion` | `id`, `cubicacion_id`, `categoria`, `cantidad` (totales confirmados) | ItemCubicacion |
| `esquema_version` | `id` de cada migración aplicada | — |

Estados de la cubicación y su nombre en la API: `PENDIENTE_ANALISIS` → `uploaded`,
`PENDIENTE_REVISION` → `analyzed`, `FALLIDA` → `failed`, `REVISADA` → `reviewed` y
`CANCELADA` → `cancelled`. Las columnas de LAB6 se agregan con la migración M001 al iniciar
la API, sin borrar filas ([detalle](../docs/lab6/revision/README.md)).

`RepositorioCubicaciones` ofrece `crear_plano`, `buscar_cubicacion`, `reemplazar_detecciones`
y `listar_detecciones` (más `transaccion` y `marcar_fallida` para el análisis). Dentro de
`transaccion()`, `buscar_cubicacion` bloquea la fila (`SELECT ... FOR UPDATE`): dos análisis
del mismo plano se atienden uno después del otro y no duplican detecciones.

`GET /api/projects/{id}/results` responde 404 si el proyecto no existe, 409 si aún no se
analiza o si el último análisis falló (con el motivo en `detail`) y 200 con la misma
respuesta de `POST /analyze` en los demás casos.

La demo con el modelo (`tools/run_local_backend.ps1`, `LAB5_LOCAL_ML=1`) ahora guarda en
PostgreSQL: levanta antes `docker compose up -d db`.

Para probar sin base de datos, `REPOSITORIO=memoria` usa el repositorio temporal de la demo
(los datos se pierden al reiniciar y requiere un solo worker).

**Fuera por tiempo:** las tablas se crean con `create_all` y no hay migraciones (Alembic).
`create_all` no modifica tablas existentes: si cambia un modelo, borra el volumen con
`docker compose down -v` o ajusta la tabla a mano.
