# Backend · API Cubicación de planos

API REST en FastAPI (componente ApiRest del LAB4).

## Ejecutar

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env                           # DATABASE_URL, MAX_UPLOAD_MB, UPLOAD_DIR, CORS_ORIGINS
uvicorn app.main:app --reload --port 8000           # http://localhost:8000/docs
```

## Pruebas

```bash
cd backend
pytest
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
| `app/dependencies.py` | Inyección del repositorio y de los servicios | P1-04 |
| `tests/test_carga.py` | Particiones, límites y API de carga | P1-06 |

## Integración pendiente con P2-01

`POST /api/projects` recibe el repositorio por la dependencia `obtener_repositorio()`
de `app/dependencies.py`. Mientras `RepositorioCubicaciones` no esté en `lab5`, esa función
responde 503. Al integrarlo, basta con que devuelva el repositorio real, que debe tener
`crear_plano(nombre, archivo_original, ruta_temporal) -> int` (crea el plano y su cubicación
en `PENDIENTE_ANALISIS` y devuelve el id del plano, que es el `project_id` de la API).
