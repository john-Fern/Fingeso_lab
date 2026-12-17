"""LAB6 · Exportación, historial y catálogo (Boris) · Pruebas de INTEGRACIÓN.

API REST + ServicioCubicacion/ServicioCatalogo + RepositorioCubicaciones + base de datos real.
Cada prueba corre en SQLite y, con TEST_DATABASE_URL, también en PostgreSQL 16 (fixture motor_bd).
La carga usa los PNG reales de tests/fixtures/ml. El detector se reemplaza por las predicciones
reales guardadas en docs/p3-02/results (stub), como en PA-26 a 32 y RV-I: así se integra lo que es
de esta funcionalidad sin cargar YOLO. El modelo en vivo lo cubren las pruebas del sistema.

La planilla se lee con openpyxl y se compara con GET /results, que es lo que el proyectista vio.

IDs EX-I01 a EX-I12 en docs/lab6/exportacion/PLAN-PRUEBAS.md.
"""

from io import BytesIO
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.config import Config, obtener_config
from app.database.repositorio import RepositorioCubicaciones
from app.dependencies import obtener_repositorio
from app.main import app

RAIZ = Path(__file__).resolve().parents[2]
FIXTURES = RAIZ / "tests/fixtures/ml"
PREDICCIONES = RAIZ / "docs/p3-02/results"
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def predicciones(caso: str) -> list[dict]:
    return json.loads((PREDICCIONES / f"{caso}.contract.json").read_text(encoding="utf-8"))


@pytest.fixture
def detector(monkeypatch):
    estado = {"caso": "01_sencillo"}
    monkeypatch.setattr("app.routers.analisis.detect", lambda _ruta: predicciones(estado["caso"]))
    return estado


@pytest.fixture
def cliente(carpeta_planos, motor_bd, monkeypatch, detector):
    """API con el repositorio real (una sesión por petición) y carga de imágenes PNG/JPEG."""
    monkeypatch.setenv("LAB5_LOCAL_ML", "1")
    config = Config(database_url="no-se-usa", max_upload_mb=10, upload_dir=carpeta_planos,
                    cors_origins=["http://localhost:5173"])

    def repositorio_por_peticion():
        with Session(motor_bd, expire_on_commit=False) as sesion:
            yield RepositorioCubicaciones(sesion)

    app.dependency_overrides[obtener_config] = lambda: config
    app.dependency_overrides[obtener_repositorio] = repositorio_por_peticion
    yield TestClient(app)
    app.dependency_overrides.clear()


def cargar(cliente, caso="01_sencillo", nombre=None) -> int:
    datos = (FIXTURES / f"{caso}.png").read_bytes()
    r = cliente.post("/api/projects", data={"name": nombre or f"Casa {caso}"},
                     files={"file": (f"{caso}.png", datos, "image/png")})
    assert r.status_code == 201, r.text
    return r.json()["project_id"]


def analizar(cliente, pid) -> dict:
    r = cliente.post(f"/api/projects/{pid}/analyze")
    assert r.status_code == 200, r.text
    return r.json()


def confirmar(cliente, pid) -> dict:
    version = cliente.get(f"/api/projects/{pid}/results").json()["version"]
    r = cliente.post(f"/api/projects/{pid}/confirm", json={"version": version})
    assert r.status_code == 200, r.text
    return r.json()


def revisada(cliente, caso="01_sencillo", nombre=None) -> dict:
    pid = cargar(cliente, caso, nombre)
    analizar(cliente, pid)
    return confirmar(cliente, pid)


def libro(respuesta):
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.headers["content-type"] == TIPO_XLSX
    return load_workbook(BytesIO(respuesta.content))


def cantidades(wb) -> dict:
    """Partidas de la hoja Cubicación: {categoría: cantidad} y el total."""
    hoja = wb["Cubicación"]
    nombres = {"Luminaria": "luminaria", "Enchufe": "enchufe", "Interruptor": "interruptor"}
    datos = {nombres[hoja.cell(row=f, column=2).value]: hoja.cell(row=f, column=4).value for f in range(10, 13)}
    datos["total"] = hoja.cell(row=13, column=4).value
    return datos


def celdas(wb) -> list:
    """Todas las celdas de ambas hojas, salvo la fecha de generación (cambia en cada descarga)."""
    valores = []
    for hoja in wb.worksheets:
        for fila in hoja.iter_rows():
            for c in fila:
                if not (hoja.title == "Cubicación" and c.coordinate == "B7"):
                    valores.append((hoja.title, c.coordinate, c.value))
    return valores


def igual_a_resultados(wb, resultados: dict) -> None:
    """RNF-04: la planilla dice lo mismo que la pantalla (GET /results)."""
    assert cantidades(wb) == {**resultados["counts"], "total": resultados["total"]}
    detalle = [[c.value for c in fila] for fila in wb["Detalle"].iter_rows(min_row=2)]
    assert [f[0] for f in detalle] == [s["id"] for s in resultados["symbols"]]
    assert [f[5] == "Excluida" for f in detalle] == [s["excluded"] for s in resultados["symbols"]]


# ---------- EX-I01 a EX-I03 · exportar lo mismo que se ve (RF-12, RNF-04, RNF-06) ----------

def test_ex_i01_exporta_la_cubicacion_revisada(cliente):
    confirmada = revisada(cliente, nombre="Casa Sencilla")
    pid = confirmada["project_id"]
    r = cliente.get(f"/api/projects/{pid}/export")
    wb = libro(r)
    assert r.headers["content-disposition"] == f'attachment; filename="cubicacion-{pid}-casa-sencilla.xlsx"'
    assert r.headers["cache-control"] == "private, no-store"
    assert cantidades(wb) == {"luminaria": 2, "enchufe": 2, "interruptor": 2, "total": 6}
    igual_a_resultados(wb, cliente.get(f"/api/projects/{pid}/results").json())
    assert wb["Cubicación"]["B3"].value == "Casa Sencilla" and wb["Cubicación"]["B4"].value == pid


def test_ex_i02_exporta_las_correcciones(cliente):
    """Escenario S03 del plan: reclasificar, excluir y agregar antes de confirmar → 1/2/3."""
    pid = cargar(cliente)
    r = analizar(cliente, pid)
    ruta = f"/api/projects/{pid}"
    luminaria = next(s for s in r["symbols"] if s["type"] == "luminaria")
    enchufe = next(s for s in r["symbols"] if s["type"] == "enchufe")
    v = cliente.patch(f"{ruta}/symbols/{luminaria['id']}", json={"type": "enchufe", "version": r["version"]}).json()["version"]
    v = cliente.patch(f"{ruta}/symbols/{enchufe['id']}", json={"excluded": True, "version": v}).json()["version"]
    v = cliente.post(f"{ruta}/symbols", json={"type": "interruptor", "x": 320, "y": 420, "version": v}).json()["version"]
    confirmada = cliente.post(f"{ruta}/confirm", json={"version": v}).json()
    wb = libro(cliente.get(f"{ruta}/export"))
    assert cantidades(wb) == {"luminaria": 1, "enchufe": 2, "interruptor": 3, "total": 6}
    igual_a_resultados(wb, confirmada)
    detalle = [[c.value for c in fila] for fila in wb["Detalle"].iter_rows(min_row=2)]
    assert len(detalle) == 7
    assert sum(1 for f in detalle if f[5] == "Excluida") == 1
    assert sum(1 for f in detalle if f[4] == "Manual") == 1


def test_ex_i03_exporta_un_plano_sin_componentes(cliente, detector):
    detector["caso"] = "04_sin_componentes"
    pid = revisada(cliente, "04_sin_componentes")["project_id"]
    wb = libro(cliente.get(f"/api/projects/{pid}/export"))
    assert cantidades(wb) == {"luminaria": 0, "enchufe": 0, "interruptor": 0, "total": 0}
    assert wb["Detalle"].max_row == 1  # solo los encabezados


# ---------- EX-I04 · bloqueo antes de revisar (RF-12, modelo de estados) ----------

def test_ex_i04_no_exporta_si_no_esta_revisada(cliente, monkeypatch):
    from p3_detector_ml import PlanoIlegibleError

    assert cliente.get("/api/projects/999/export").status_code == 404
    for invalido in ("0", "-1", "2147483648", "abc"):                  # fuera del entero de PostgreSQL o no numérico
        assert cliente.get(f"/api/projects/{invalido}/export").status_code == 422, invalido

    cargado = cargar(cliente)
    analizado = cargar(cliente)
    analizar(cliente, analizado)

    def falla(_ruta):
        raise PlanoIlegibleError("El plano no se pudo leer.")

    fallido = cargar(cliente)
    monkeypatch.setattr("app.routers.analisis.detect", falla)
    assert cliente.post(f"/api/projects/{fallido}/analyze").status_code == 422
    monkeypatch.setattr("app.routers.analisis.detect", lambda _ruta: predicciones("01_sencillo"))
    cancelado = cargar(cliente)
    analizar(cliente, cancelado)
    version = cliente.get(f"/api/projects/{cancelado}/results").json()["version"]
    assert cliente.post(f"/api/projects/{cancelado}/cancel", json={"version": version}).status_code == 200

    esperados = {cargado: "Analiza el plano", analizado: "Confirma la revisión",
                 fallido: "análisis falló", cancelado: "cancelada"}
    for pid, mensaje in esperados.items():
        antes = cliente.get(f"/api/projects/{pid}/results")
        r = cliente.get(f"/api/projects/{pid}/export")
        assert r.status_code == 409 and mensaje in r.json()["detail"], (pid, r.text)
        assert cliente.get(f"/api/projects/{pid}/results").json() == antes.json()  # sin efectos


# ---------- EX-I05 y EX-I06 · reexportar sin plano y sin efectos (RNF-02, RNF-04) ----------

def test_ex_i05_reexporta_sin_el_plano(cliente, carpeta_planos, motor_bd):
    pid = revisada(cliente)["project_id"]
    assert list(carpeta_planos.glob("*.png")) == []                    # T11: copia retirada
    assert cliente.get(f"/api/projects/{pid}/image").status_code == 404
    primera = celdas(libro(cliente.get(f"/api/projects/{pid}/export")))
    motor_bd.dispose()                                                  # como reiniciar el backend
    segunda = celdas(libro(cliente.get(f"/api/projects/{pid}/export")))
    assert primera == segunda


def test_ex_i06_exportar_no_cambia_la_cubicacion(cliente):
    pid = revisada(cliente)["project_id"]
    antes = cliente.get(f"/api/projects/{pid}/results").json()
    for _ in range(3):
        libro(cliente.get(f"/api/projects/{pid}/export"))
    assert cliente.get(f"/api/projects/{pid}/results").json() == antes


# ---------- EX-I07 y EX-I08 · historial (informe de cambios, T14) ----------

def test_ex_i07_historial_solo_confirmadas_y_recientes_primero(cliente):
    pendiente = cargar(cliente, nombre="Pendiente")
    analizar(cliente, pendiente)
    primera = revisada(cliente, nombre="Casa A")
    segunda = revisada(cliente, nombre="Casa B")
    cancelada = cargar(cliente, nombre="Cancelada")
    analizar(cliente, cancelada)
    version = cliente.get(f"/api/projects/{cancelada}/results").json()["version"]
    cliente.post(f"/api/projects/{cancelada}/cancel", json={"version": version})

    items = cliente.get("/api/history").json()["items"]
    assert [i["project_id"] for i in items] == [segunda["project_id"], primera["project_id"]]
    fila = items[1]
    assert fila == {
        "project_id": primera["project_id"], "name": "Casa A", "file_name": "01_sencillo.png",
        "reviewed_at": primera["reviewed_at"], "counts": primera["counts"], "total": primera["total"],
        "corrections": 0,
    }


def test_ex_i08_filtro_y_limites_del_historial(cliente):
    for nombre in ("Casa Sencilla", "EDIFICIO central", "Local 100%", "Local_2"):
        revisada(cliente, nombre=nombre)

    def nombres(**params):
        r = cliente.get("/api/history", params=params)
        assert r.status_code == 200, r.text
        return sorted(i["name"] for i in r.json()["items"])

    assert nombres(q="casa") == ["Casa Sencilla"]                  # sin distinguir mayúsculas
    assert nombres(q="Edificio") == ["EDIFICIO central"]
    assert nombres(q="100%") == ["Local 100%"]                      # % no es comodín
    assert nombres(q="o_a") == []                                    # _ no es comodín («oca» no coincide)
    assert nombres(q="_") == ["Local_2"]
    assert nombres(q="no existe") == []
    assert len(nombres(q="   ")) == 4                                # solo espacios = sin filtro
    assert len(nombres(limit=1)) == 1 and len(nombres(limit=500)) == 4
    for params in ({"limit": 0}, {"limit": 501}, {"q": "x" * 101}):
        assert cliente.get("/api/history", params=params).status_code == 422


# ---------- EX-I09 a EX-I11 · catálogo (RF-13) ----------

def test_ex_i09_catalogo_por_defecto_y_cambios_validos(cliente):
    inicial = cliente.get("/api/catalog").json()
    assert inicial["enabled"] == ["luminaria", "enchufe", "interruptor"]
    assert [c["name"] for c in inicial["categories"]] == ["Luminaria", "Enchufe", "Interruptor"]
    r = cliente.put("/api/catalog", json={"enabled": ["interruptor", "luminaria"]})
    assert r.status_code == 200 and r.json()["enabled"] == ["luminaria", "interruptor"]
    assert cliente.get("/api/catalog").json() == r.json()           # quedó guardado (otra sesión)


@pytest.mark.parametrize("cuerpo", [
    {"enabled": []}, {"enabled": ["mueble"]}, {"enabled": ["Luminaria"]}, {"enabled": [1]},
    {"enabled": "luminaria"}, {"enabled": [None]}, {}, {"enabled": ["enchufe"], "extra": True},
])
def test_ex_i09_catalogo_rechaza_selecciones_invalidas(cliente, cuerpo):
    cliente.put("/api/catalog", json={"enabled": ["enchufe"]})
    r = cliente.put("/api/catalog", json=cuerpo)
    assert r.status_code == 422, r.text
    assert cliente.get("/api/catalog").json()["enabled"] == ["enchufe"]   # no cambió


def test_ex_i10_el_analisis_respeta_el_catalogo(cliente):
    cliente.put("/api/catalog", json={"enabled": ["luminaria", "enchufe"]})
    pid = cargar(cliente)
    r = analizar(cliente, pid)
    assert r["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 0}
    assert {s["type"] for s in r["symbols"]} == {"luminaria", "enchufe"}
    cliente.put("/api/catalog", json={"enabled": ["luminaria", "enchufe", "interruptor"]})
    r = analizar(cliente, pid)
    assert r["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}


def test_ex_i11_el_catalogo_no_cambia_lo_confirmado(cliente):
    confirmada = revisada(cliente, nombre="Antes del cambio")
    pid = confirmada["project_id"]
    antes = celdas(libro(cliente.get(f"/api/projects/{pid}/export")))
    cliente.put("/api/catalog", json={"enabled": ["enchufe"]})
    assert cliente.get(f"/api/projects/{pid}/results").json() == confirmada
    assert cliente.get("/api/history").json()["items"][0]["counts"] == confirmada["counts"]
    assert celdas(libro(cliente.get(f"/api/projects/{pid}/export"))) == antes
    nuevo = cargar(cliente)
    assert analizar(cliente, nuevo)["counts"] == {"luminaria": 0, "enchufe": 2, "interruptor": 0}


# ---------- EX-I12 · nombres peligrosos de punta a punta (RNF-06) ----------

def test_ex_i12_nombre_peligroso_queda_como_texto(cliente):
    nombre = '=HYPERLINK("http://ejemplo.cl";"Ñuñoa")'
    pid = revisada(cliente, nombre=nombre)["project_id"]
    r = cliente.get(f"/api/projects/{pid}/export")
    celda = libro(r)["Cubicación"]["B3"]
    assert celda.data_type == "s" and celda.value == nombre
    assert r.headers["content-disposition"] == (
        f'attachment; filename="cubicacion-{pid}-hyperlink-http-ejemplo-cl-nunoa.xlsx"')
    assert cliente.get("/api/history", params={"q": "ñuñoa"}).status_code == 200
