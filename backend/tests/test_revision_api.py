"""LAB6 · Revisión (Jon) · Pruebas de INTEGRACIÓN.

API REST + ServicioCubicacion + RepositorioCubicaciones + base de datos real. Cada prueba
corre en SQLite y, con TEST_DATABASE_URL, también en PostgreSQL 16 (fixture motor_bd).
La carga usa PNG reales de tests/fixtures/ml. El detector se reemplaza por las predicciones
reales guardadas en docs/p3-02/results (stub), igual que PA-26 a PA-32: así se integra lo que
es de esta funcionalidad sin cargar YOLO, y el análisis real lo cubren las pruebas del sistema.

IDs RV-I01 a RV-I16 en docs/lab6/revision/PLAN-PRUEBAS.md.
"""

import json
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import Config, obtener_config
from app.database.repositorio import RepositorioCubicaciones
from app.dependencies import obtener_repositorio
from app.main import app
from app.models import Deteccion, ItemCubicacion
from app.services.servicio_cubicacion import ServicioCubicacion
from app.services.servicio_planos import ServicioPlanos

RAIZ = Path(__file__).resolve().parents[2]
FIXTURES = RAIZ / "tests/fixtures/ml"
PREDICCIONES = RAIZ / "docs/p3-02/results"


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


def analizado(cliente, caso="01_sencillo") -> dict:
    """Carga el PNG del caso y lo analiza. Devuelve la respuesta del análisis."""
    datos = (FIXTURES / f"{caso}.png").read_bytes()
    carga = cliente.post("/api/projects", data={"name": f"Revisión {caso}"},
                         files={"file": (f"{caso}.png", datos, "image/png")})
    assert carga.status_code == 201, carga.text
    respuesta = cliente.post(f"/api/projects/{carga.json()['project_id']}/analyze")
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def ruta(r: dict) -> str:
    return f"/api/projects/{r['project_id']}"


def del_tipo(r: dict, tipo: str) -> list[dict]:
    return [s for s in r["symbols"] if s["type"] == tipo and not s["excluded"]]


# ---------- RV-I01 / RV-I02 · migración del esquema sobre una base poblada (T05) ----------

ESQUEMA_LAB5 = (
    "CREATE TABLE plano (id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, archivo_original VARCHAR NOT NULL, ruta_temporal VARCHAR)",
    "CREATE TABLE cubicacion (id INTEGER PRIMARY KEY, plano_id INTEGER NOT NULL UNIQUE REFERENCES plano(id) ON DELETE CASCADE, estado {estado} NOT NULL, motivo_error TEXT)",
    "CREATE TABLE deteccion (id INTEGER PRIMARY KEY, cubicacion_id INTEGER NOT NULL REFERENCES cubicacion(id) ON DELETE CASCADE, tipo VARCHAR(20) NOT NULL, x FLOAT, y FLOAT)",
    "INSERT INTO plano VALUES (1, 'Casa LAB5', 'casa.png', '/tmp/casa.png')",
    "INSERT INTO cubicacion VALUES (1, 1, 'PENDIENTE_REVISION', NULL)",
    "INSERT INTO deteccion VALUES (1, 1, 'luminaria', 10.5, 20), (2, 1, 'enchufe', 30, 40.25)",
)


def crear_esquema_lab5(motor):
    from app.database import Base

    Base.metadata.drop_all(motor)
    with motor.begin() as conexion:
        conexion.execute(text("DROP TABLE IF EXISTS esquema_version"))
        if motor.dialect.name == "postgresql":
            conexion.execute(text("DROP TYPE IF EXISTS estado_cubicacion"))
            conexion.execute(text(
                "CREATE TYPE estado_cubicacion AS ENUM ('PENDIENTE_ANALISIS', 'PENDIENTE_REVISION', 'FALLIDA')"))
        tipo_estado = "estado_cubicacion" if motor.dialect.name == "postgresql" else "VARCHAR(18)"
        for sentencia in ESQUEMA_LAB5:
            conexion.execute(text(sentencia.format(estado=tipo_estado)))


def test_rv_i01_migracion_conserva_datos_y_es_idempotente(motor_bd, nuevo_repositorio):
    from app.database import Base
    from app.database.migraciones import actualizar_esquema

    crear_esquema_lab5(motor_bd)
    Base.metadata.create_all(motor_bd)  # crea item_cubicacion; no toca las tablas existentes
    assert actualizar_esquema(motor_bd) == ["M001_revision"]
    assert actualizar_esquema(motor_bd) == []  # la segunda vez no hace nada

    respuesta = nuevo_repositorio().armar_respuesta(1)
    assert respuesta["version"] == 1 and respuesta["corrections"] == 0
    assert [(s["id"], s["type"], s["x"], s["y"], s["origin"], s["excluded"], s["original_type"])
            for s in respuesta["symbols"]] == [
        (1, "luminaria", 10.5, 20.0, "auto", False, "luminaria"),
        (2, "enchufe", 30.0, 40.25, "auto", False, "enchufe"),
    ]
    # Los estados nuevos ya se pueden usar sobre la base migrada.
    repo = nuevo_repositorio()
    repo.cancelar(1)
    assert nuevo_repositorio().buscar_cubicacion(1)["estado"] == "CANCELADA"


def test_rv_i02_migracion_fallida_se_revierte(motor_bd, monkeypatch):
    if motor_bd.dialect.name != "postgresql":
        pytest.skip("El DDL transaccional se comprueba en PostgreSQL, la base del proyecto.")
    from sqlalchemy import inspect

    from app.database import migraciones

    crear_esquema_lab5(motor_bd)

    def migracion_rota(conexion):
        conexion.execute(text("ALTER TABLE deteccion ADD COLUMN origen VARCHAR(10)"))
        raise RuntimeError("falla a mitad de la migración")

    monkeypatch.setattr(migraciones, "MIGRACIONES", (("M001_revision", migracion_rota),))
    with pytest.raises(RuntimeError):
        migraciones.actualizar_esquema(motor_bd)
    assert "origen" not in {c["name"] for c in inspect(motor_bd).get_columns("deteccion")}
    with motor_bd.connect() as conexion:
        assert conexion.scalar(text("SELECT count(*) FROM deteccion")) == 2
        assert not inspect(conexion).has_table("esquema_version")


# ---------- RV-I03 · reclasificar (RF-08, RF-06) ----------

def test_rv_i03_reclasificar_persiste(cliente):
    r = analizado(cliente)
    luminaria = del_tipo(r, "luminaria")[0]
    cambio = cliente.patch(f"{ruta(r)}/symbols/{luminaria['id']}", json={"type": "enchufe", "version": r["version"]})
    assert cambio.status_code == 200, cambio.text
    datos = cambio.json()
    assert datos["counts"] == {"luminaria": 1, "enchufe": 3, "interruptor": 2} and datos["total"] == 6
    simbolo = next(s for s in datos["symbols"] if s["id"] == luminaria["id"])
    assert (simbolo["x"], simbolo["y"]) == (luminaria["x"], luminaria["y"])
    assert simbolo["original_type"] == "luminaria" and datos["corrections"] == 1
    assert cliente.get(f"{ruta(r)}/results").json() == datos  # RNF-04: mismo JSON al consultar


# ---------- RV-I04 · particiones del cuerpo y de los identificadores ----------

@pytest.mark.parametrize("cuerpo, codigo", [
    ({"type": "enchufe", "excluded": True}, 422),   # ambos campos
    ({}, 422),                                      # ninguno (falta versión)
    ({"version": 2}, 422),                          # ninguno de los dos cambios
    ({"type": "mueble"}, 422),                      # tipo fuera del catálogo
    ({"type": "ENCHUFE"}, 422),                     # mayúsculas: otra partición
    ({"excluded": "si"}, 422),                      # booleano como texto
    ({"excluded": 1}, 422),                         # booleano como número
    ({"type": "enchufe", "version": 0}, 422),       # versión bajo el mínimo
    ({"type": "enchufe", "version": "2"}, 422),     # versión como texto
    ({"type": "enchufe", "extra": 1}, 422),         # campo no previsto
])
def test_rv_i04_cuerpos_invalidos(cliente, cuerpo, codigo):
    r = analizado(cliente)
    cuerpo = {"version": r["version"], **cuerpo}
    respuesta = cliente.patch(f"{ruta(r)}/symbols/{r['symbols'][0]['id']}", json=cuerpo)
    assert respuesta.status_code == codigo, respuesta.text
    assert cliente.get(f"{ruta(r)}/results").json() == r  # nada cambió


def test_rv_i04_identificadores(cliente):
    r = analizado(cliente)
    otro = analizado(cliente)
    cuerpo = {"type": "enchufe", "version": r["version"]}
    assert cliente.patch(f"/api/projects/999999/symbols/1", json=cuerpo).status_code == 404
    ajeno = cliente.patch(f"{ruta(r)}/symbols/{otro['symbols'][0]['id']}", json=cuerpo)
    assert ajeno.status_code == 404  # un símbolo de otro proyecto no se puede editar desde este
    assert cliente.patch(f"{ruta(r)}/symbols/0", json=cuerpo).status_code == 422
    assert cliente.patch(f"{ruta(r)}/symbols/2147483648", json=cuerpo).status_code == 422
    assert cliente.patch(f"/api/projects/0/symbols/1", json=cuerpo).status_code == 422


# ---------- RV-I05 · excluir y restaurar (RF-09) ----------

def test_rv_i05_excluir_restaurar(cliente):
    r = analizado(cliente)
    simbolo = del_tipo(r, "enchufe")[0]["id"]
    url = f"{ruta(r)}/symbols/{simbolo}"
    excluido = cliente.patch(url, json={"excluded": True, "version": r["version"]}).json()
    assert excluido["counts"]["enchufe"] == 1 and excluido["total"] == 5
    assert len(excluido["symbols"]) == 6  # sigue visible en la lista
    assert next(s for s in excluido["symbols"] if s["id"] == simbolo)["excluded"] is True
    repetido = cliente.patch(url, json={"excluded": True, "version": excluido["version"]}).json()
    assert repetido["total"] == 5 and repetido["version"] == excluido["version"]
    restaurado = cliente.patch(url, json={"excluded": False, "version": repetido["version"]}).json()
    assert restaurado["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}


def test_rv_i05_excluir_todo_deja_ceros(cliente):
    r = analizado(cliente)
    version = r["version"]
    for simbolo in r["symbols"]:
        datos = cliente.patch(f"{ruta(r)}/symbols/{simbolo['id']}",
                              json={"excluded": True, "version": version}).json()
        version = datos["version"]
    assert datos["counts"] == {"luminaria": 0, "enchufe": 0, "interruptor": 0} and datos["total"] == 0
    confirmado = cliente.post(f"{ruta(r)}/confirm", json={"version": version})
    assert confirmado.status_code == 200 and confirmado.json()["total"] == 0


# ---------- RV-I06 · agregar faltante (RF-10) con valores límite reales del PNG ----------

def test_rv_i06_agregar_en_plano_sin_detecciones(cliente, detector):
    detector["caso"] = "04_sin_componentes"
    r = analizado(cliente, "04_sin_componentes")
    assert r["total"] == 0
    ancho, alto = 640, 480
    from PIL import Image
    with Image.open(FIXTURES / "04_sin_componentes.png") as imagen:
        ancho, alto = imagen.size
    url = f"{ruta(r)}/symbols"
    for x, y in [(-0.5, 10), (ancho + 0.5, 10), (10, alto + 1)]:
        respuesta = cliente.post(url, json={"type": "interruptor", "x": x, "y": y, "version": r["version"]})
        assert respuesta.status_code == 422, (x, y)
    # JSON admite Infinity en Python: también se rechaza.
    infinito = cliente.post(url, content=f'{{"type": "interruptor", "x": Infinity, "y": 1, "version": {r["version"]}}}',
                            headers={"Content-Type": "application/json"})
    assert infinito.status_code == 422
    creado = cliente.post(url, json={"type": "interruptor", "x": ancho, "y": alto, "version": r["version"]})
    assert creado.status_code == 201, creado.text
    datos = creado.json()
    assert datos["counts"] == {"luminaria": 0, "enchufe": 0, "interruptor": 1}
    nuevo = next(s for s in datos["symbols"] if s["id"] == datos["created_id"])
    assert nuevo["origin"] == "manual" and nuevo["original_type"] is None
    assert (nuevo["x"], nuevo["y"]) == (ancho, alto)


# ---------- RV-I07 · doble envío y RV-I08 versión desactualizada ----------

def test_rv_i07_doble_envio_no_duplica(cliente, motor_bd):
    r = analizado(cliente)
    cuerpo = {"type": "interruptor", "x": 15, "y": 15, "version": r["version"]}
    primero = cliente.post(f"{ruta(r)}/symbols", json=cuerpo)
    segundo = cliente.post(f"{ruta(r)}/symbols", json=cuerpo)
    assert (primero.status_code, segundo.status_code) == (201, 409)
    with Session(motor_bd) as sesion:
        assert sesion.scalar(select(func.count()).select_from(Deteccion).where(Deteccion.origen == "MANUAL")) == 1


def test_rv_i08_version_desactualizada_no_pisa(cliente):
    r = analizado(cliente)
    simbolo = r["symbols"][0]["id"]
    otra_pestana = cliente.patch(f"{ruta(r)}/symbols/{simbolo}", json={"type": "enchufe", "version": r["version"]})
    assert otra_pestana.status_code == 200
    vieja = cliente.patch(f"{ruta(r)}/symbols/{simbolo}", json={"type": "interruptor", "version": r["version"]})
    assert vieja.status_code == 409 and "Recarga" in vieja.json()["detail"]
    assert next(s for s in cliente.get(f"{ruta(r)}/results").json()["symbols"] if s["id"] == simbolo)["type"] == "enchufe"


# ---------- RV-I09 · confirmar (RF-11, RNF-04, RNF-02) ----------

def test_rv_i09_escenario_s03_confirmar(cliente, carpeta_planos, motor_bd):
    """S03 del plan: sobre 2/2/2 cambiar una luminaria a enchufe, excluir un enchufe y agregar un interruptor."""
    r = analizado(cliente)
    v = r["version"]
    luminaria, enchufe = del_tipo(r, "luminaria")[0]["id"], del_tipo(r, "enchufe")[0]["id"]
    v = cliente.patch(f"{ruta(r)}/symbols/{luminaria}", json={"type": "enchufe", "version": v}).json()["version"]
    v = cliente.patch(f"{ruta(r)}/symbols/{enchufe}", json={"excluded": True, "version": v}).json()["version"]
    v = cliente.post(f"{ruta(r)}/symbols", json={"type": "interruptor", "x": 20, "y": 20, "version": v}).json()["version"]
    assert len(list(carpeta_planos.glob("*.png"))) == 1

    confirmado = cliente.post(f"{ruta(r)}/confirm", json={"version": v})
    assert confirmado.status_code == 200, confirmado.text
    datos = confirmado.json()
    assert datos["status"] == "reviewed" and datos["reviewed_at"]
    assert datos["counts"] == {"luminaria": 1, "enchufe": 2, "interruptor": 3} and datos["total"] == 6
    assert len(datos["symbols"]) == 7 and datos["corrections"] == 3
    assert cliente.get(f"{ruta(r)}/results").json() == datos
    with Session(motor_bd) as sesion:
        items = {i.categoria: i.cantidad for i in sesion.scalars(select(ItemCubicacion))}
    assert items == datos["counts"]
    # T11: la copia de trabajo se retiró y la imagen ya no se sirve.
    assert list(carpeta_planos.glob("*.png")) == []
    assert cliente.get(f"{ruta(r)}/image").status_code == 404
    # Estado final: no se edita, no se reanaliza, no se confirma dos veces.
    assert cliente.patch(f"{ruta(r)}/symbols/{luminaria}", json={"type": "luminaria", "version": datos["version"]}).status_code == 409
    assert cliente.post(f"{ruta(r)}/analyze").status_code == 409
    assert cliente.post(f"{ruta(r)}/analyze?discard_changes=true").status_code == 409
    assert cliente.post(f"{ruta(r)}/confirm", json={"version": datos["version"]}).status_code == 409
    assert cliente.get(f"{ruta(r)}/results").json() == datos


def test_rv_i10_no_se_confirma_sin_analisis_vigente(cliente, detector):
    datos = (FIXTURES / "01_sencillo.png").read_bytes()
    pid = cliente.post("/api/projects", data={"name": "Sin analizar"},
                       files={"file": ("a.png", datos, "image/png")}).json()["project_id"]
    sin_analizar = cliente.post(f"/api/projects/{pid}/confirm", json={"version": 1})
    assert sin_analizar.status_code == 409 and "Analiza" in sin_analizar.json()["detail"]
    assert cliente.post("/api/projects/999999/confirm", json={"version": 1}).status_code == 404


# ---------- RV-I11 · si guardar la confirmación falla, se revierte y la copia se conserva ----------

def test_rv_i11_rollback_conserva_la_copia(motor_bd, carpeta_planos, monkeypatch):
    carpeta_planos.mkdir(parents=True)
    copia = carpeta_planos / "copia.png"
    copia.write_bytes((FIXTURES / "01_sencillo.png").read_bytes())
    with Session(motor_bd, expire_on_commit=False) as sesion:
        repo = RepositorioCubicaciones(sesion)
        pid = repo.crear_plano("Casa", "a.png", str(copia))
        repo.reemplazar_detecciones(pid, predicciones("01_sencillo"))
        version = repo.buscar_cubicacion(pid)["version"]
        original = RepositorioCubicaciones.confirmar

        def confirmar_y_caer(self, *args):
            original(self, *args)  # alcanza a escribir los ítems
            raise RuntimeError("se cortó la conexión")

        monkeypatch.setattr(RepositorioCubicaciones, "confirmar", confirmar_y_caer)
        with pytest.raises(RuntimeError):
            ServicioCubicacion(repo, ServicioPlanos(carpeta_planos)).confirmar(pid, version)

    with Session(motor_bd) as sesion:
        despues = RepositorioCubicaciones(sesion).buscar_cubicacion(pid)
        assert despues["estado"] == "PENDIENTE_REVISION" and despues["version"] == version
        assert sesion.scalar(select(func.count()).select_from(ItemCubicacion)) == 0
    assert copia.exists()  # se puede volver a confirmar


# ---------- RV-I12 · si retirar la copia falla, se reintenta al iniciar ----------

def test_rv_i12_limpieza_fallida_y_reintento(cliente, carpeta_planos, motor_bd, monkeypatch):
    r = analizado(cliente)
    monkeypatch.setattr(ServicioPlanos, "retirar_copia",
                        lambda self, ruta: (_ for _ in ()).throw(PermissionError("archivo en uso")))
    confirmado = cliente.post(f"{ruta(r)}/confirm", json={"version": r["version"]})
    assert confirmado.status_code == 200 and confirmado.json()["status"] == "reviewed"
    assert len(list(carpeta_planos.glob("*.png"))) == 1

    monkeypatch.undo()
    with Session(motor_bd, expire_on_commit=False) as sesion:
        repo = RepositorioCubicaciones(sesion)
        assert repo.pendientes_de_limpieza() == [r["project_id"]]
        assert ServicioCubicacion(repo, ServicioPlanos(carpeta_planos)).limpiar_pendientes() == 1
        assert repo.pendientes_de_limpieza() == []
    assert list(carpeta_planos.glob("*.png")) == []


# ---------- RV-I13 · cancelar ----------

def test_rv_i13_cancelar(cliente, carpeta_planos):
    r = analizado(cliente)
    cancelado = cliente.post(f"{ruta(r)}/cancel", json={"version": r["version"]})
    assert cancelado.status_code == 200 and cancelado.json()["status"] == "cancelled"
    assert list(carpeta_planos.glob("*.png")) == []
    v = cancelado.json()["version"]
    assert cliente.post(f"{ruta(r)}/symbols", json={"type": "enchufe", "x": 1, "y": 1, "version": v}).status_code == 409
    assert cliente.post(f"{ruta(r)}/confirm", json={"version": v}).status_code == 409
    assert cliente.post(f"{ruta(r)}/analyze").status_code == 409


# ---------- RV-I14 · reanalizar con correcciones pide confirmación explícita (T06) ----------

def test_rv_i14_reanalisis_no_borra_correcciones_en_silencio(cliente):
    r = analizado(cliente)
    assert cliente.post(f"{ruta(r)}/analyze").status_code == 200  # sin correcciones: libre
    r = cliente.get(f"{ruta(r)}/results").json()
    editado = cliente.patch(f"{ruta(r)}/symbols/{r['symbols'][0]['id']}",
                            json={"excluded": True, "version": r["version"]}).json()
    bloqueado = cliente.post(f"{ruta(r)}/analyze")
    assert bloqueado.status_code == 409 and "1 correcciones" in bloqueado.json()["detail"]
    assert cliente.get(f"{ruta(r)}/results").json() == editado
    descartado = cliente.post(f"{ruta(r)}/analyze?discard_changes=true")
    assert descartado.status_code == 200
    assert descartado.json()["corrections"] == 0 and descartado.json()["total"] == 6


# ---------- RV-I15 · una ruta fuera de UPLOAD_DIR nunca se borra (RNF-02) ----------

def test_rv_i15_original_fuera_de_la_carpeta(motor_bd, carpeta_planos, tmp_path):
    carpeta_planos.mkdir(parents=True)
    original = tmp_path / "plano_del_usuario.png"
    original.write_bytes(b"original")
    with Session(motor_bd, expire_on_commit=False) as sesion:
        repo = RepositorioCubicaciones(sesion)
        pid = repo.crear_plano("Casa", "a.png", str(original))
        repo.reemplazar_detecciones(pid, predicciones("01_sencillo"))
        ServicioCubicacion(repo, ServicioPlanos(carpeta_planos)).confirmar(pid, repo.buscar_cubicacion(pid)["version"])
    assert original.read_bytes() == b"original"


# ---------- RV-I16 · concurrencia real con bloqueo de fila (PostgreSQL) ----------

def test_rv_i16_dos_confirmaciones_simultaneas(motor_bd, nuevo_repositorio, carpeta_planos):
    if motor_bd.dialect.name != "postgresql":
        pytest.skip("El bloqueo de filas se prueba en PostgreSQL (SQLite no tiene FOR UPDATE).")
    pid = nuevo_repositorio().crear_plano("Casa", "a.png", str(carpeta_planos / "no-existe.png"))
    nuevo_repositorio().reemplazar_detecciones(pid, predicciones("01_sencillo"))
    version = nuevo_repositorio().buscar_cubicacion(pid)["version"]
    resultados: list[str] = []
    barrera = threading.Barrier(2)

    def confirmar():
        servicio = ServicioCubicacion(nuevo_repositorio(), ServicioPlanos(carpeta_planos))
        barrera.wait()
        try:
            servicio.confirmar(pid, version)
            resultados.append("ok")
        except Exception as error:  # noqa: BLE001
            resultados.append(type(error).__name__)

    hilos = [threading.Thread(target=confirmar) for _ in range(2)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    assert sorted(resultados) == ["EstadoNoPermitido", "ok"]
    with Session(motor_bd) as sesion:
        assert sesion.scalar(select(func.count()).select_from(ItemCubicacion)) == 3
