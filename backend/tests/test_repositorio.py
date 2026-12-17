"""P2-01 · Pruebas de RepositorioCubicaciones (PostgreSQL, modelos y repositorio).

Los IDs coinciden con los casos PA-11 a PA-23 de docs/lab5/plan-pruebas.md.
Cada prueba corre en SQLite y, con TEST_DATABASE_URL, también en PostgreSQL (ver conftest.py).
"""

import threading
import time

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.database.repositorio import ProyectoNoEncontrado
from app.models import ESTADO_API, Deteccion, EstadoCubicacion

TRES = [
    {"type": "luminaria", "x": 10.5, "y": 20.0},
    {"type": "enchufe", "x": 30.0, "y": 40.25},
    {"type": "interruptor", "x": 50.0, "y": 60.0},
]


def contar_filas_deteccion(motor) -> int:
    with Session(motor) as sesion:
        return sesion.scalar(select(func.count()).select_from(Deteccion))


def test_pa11_tablas_con_nombres_acordados(motor_bd):
    columnas = {
        tabla: {c["name"] for c in inspect(motor_bd).get_columns(tabla)}
        for tabla in ("plano", "cubicacion", "deteccion")
    }
    assert columnas["plano"] == {"id", "nombre", "archivo_original", "ruta_temporal"}
    # LAB6 · T05 amplió cubicacion y deteccion; las columnas de T00 se mantienen.
    assert columnas["cubicacion"] == {"id", "plano_id", "estado", "motivo_error", "version", "fecha_revision"}
    assert columnas["deteccion"] == {"id", "cubicacion_id", "tipo", "x", "y",
                                     "origen", "tipo_original", "excluida"}


def test_pa12_crear_plano_deja_cubicacion_pendiente_de_analisis(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("Casa Lote 12", "plano.png", "/tmp/abc.png")

    guardado = nuevo_repositorio().buscar_cubicacion(project_id)  # otra sesión: quedó confirmado
    assert guardado["project_id"] == project_id
    assert guardado["nombre"] == "Casa Lote 12"
    assert guardado["archivo_original"] == "plano.png"
    assert guardado["ruta_temporal"] == "/tmp/abc.png"
    assert guardado["estado"] == "PENDIENTE_ANALISIS"
    assert guardado["motivo"] is None


def test_pa13_proyecto_inexistente(nuevo_repositorio):
    repo = nuevo_repositorio()
    assert repo.buscar_cubicacion(999) is None
    with pytest.raises(ProyectoNoEncontrado):
        repo.listar_detecciones(999)
    with pytest.raises(ProyectoNoEncontrado):
        repo.reemplazar_detecciones(999, TRES)


def test_pa14_reemplazar_y_listar_detecciones(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("P", "p.png", "/tmp/p.png")
    repo.reemplazar_detecciones(project_id, TRES)

    otro = nuevo_repositorio()
    simbolos = otro.listar_detecciones(project_id)
    assert [{k: s[k] for k in ("type", "x", "y")} for s in simbolos] == TRES
    ids = [s["id"] for s in simbolos]
    assert ids == sorted(ids) and len(set(ids)) == 3
    assert otro.buscar_cubicacion(project_id)["estado"] == "PENDIENTE_REVISION"


def test_pa15_reanalizar_reemplaza_sin_acumular(nuevo_repositorio, motor_bd):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("P", "p.png", "/tmp/p.png")
    repo.reemplazar_detecciones(project_id, TRES)
    repo.reemplazar_detecciones(project_id, TRES[:2])

    assert len(nuevo_repositorio().listar_detecciones(project_id)) == 2
    assert contar_filas_deteccion(motor_bd) == 2


def test_pa16_marcar_fallida_guarda_motivo_y_quita_resultados(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("P", "p.png", "/tmp/p.png")
    repo.reemplazar_detecciones(project_id, TRES)
    repo.marcar_fallida(project_id, "No se pudo leer la imagen.")

    guardado = nuevo_repositorio().buscar_cubicacion(project_id)
    assert guardado["estado"] == "FALLIDA"
    assert guardado["motivo"] == "No se pudo leer la imagen."
    assert nuevo_repositorio().listar_detecciones(project_id) == []

    repo.reemplazar_detecciones(project_id, TRES)  # un análisis exitoso limpia el motivo
    assert nuevo_repositorio().buscar_cubicacion(project_id)["motivo"] is None


def test_pa17_tipo_desconocido_no_cambia_nada(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("P", "p.png", "/tmp/p.png")
    repo.reemplazar_detecciones(project_id, TRES)
    with pytest.raises(ValueError):
        repo.reemplazar_detecciones(project_id, [*TRES, {"type": "mueble", "x": 1, "y": 1}])
    assert len(nuevo_repositorio().listar_detecciones(project_id)) == 3


def test_pa18_coordenadas_nulas(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("P", "p.dxf", "/tmp/p.dxf")
    repo.reemplazar_detecciones(project_id, [{"type": "enchufe", "x": None, "y": None}])
    simbolo = nuevo_repositorio().listar_detecciones(project_id)[0]
    assert simbolo["x"] is None and simbolo["y"] is None


def test_pa19_transaccion_revierte_si_hay_error(nuevo_repositorio):
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("P", "p.png", "/tmp/p.png")
    with pytest.raises(RuntimeError):
        with repo.transaccion():
            repo.reemplazar_detecciones(project_id, TRES)
            raise RuntimeError("falla a mitad del análisis")
    guardado = nuevo_repositorio().buscar_cubicacion(project_id)
    assert guardado["estado"] == "PENDIENTE_ANALISIS"
    assert nuevo_repositorio().listar_detecciones(project_id) == []


def test_pa20_persistencia_tras_reinicio(motor_bd, nuevo_repositorio):
    """CP-11: los datos siguen ahí después de cerrar todas las conexiones (reinicio del backend)."""
    repo = nuevo_repositorio()
    project_id = repo.crear_plano("Casa C", "casa.png", "/tmp/casa.png")
    repo.reemplazar_detecciones(project_id, TRES)
    repo._sesion.close()
    motor_bd.dispose()  # se cierran todas las conexiones del pool

    with Session(motor_bd) as sesion:
        from app.database.repositorio import RepositorioCubicaciones

        despues = RepositorioCubicaciones(sesion)
        assert despues.buscar_cubicacion(project_id)["estado"] == "PENDIENTE_REVISION"
        assert len(despues.listar_detecciones(project_id)) == 3


def test_pa21_analisis_simultaneos_no_duplican(motor_bd, nuevo_repositorio):
    """Dos análisis del mismo plano a la vez: el segundo espera al primero (SELECT ... FOR UPDATE)."""
    if motor_bd.dialect.name != "postgresql":
        pytest.skip("El bloqueo de filas se prueba en PostgreSQL (SQLite no tiene FOR UPDATE).")
    project_id = nuevo_repositorio().crear_plano("P", "p.png", "/tmp/p.png")
    errores: list[BaseException] = []

    def analizar():
        try:
            repo = nuevo_repositorio()
            with repo.transaccion():
                assert repo.buscar_cubicacion(project_id) is not None
                time.sleep(0.3)  # simula el tiempo del detector
                repo.reemplazar_detecciones(project_id, TRES)
                time.sleep(0.3)  # simula armar la respuesta antes de confirmar
        except BaseException as error:  # noqa: BLE001
            errores.append(error)

    hilos = [threading.Thread(target=analizar) for _ in range(2)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert errores == []
    assert contar_filas_deteccion(motor_bd) == 3


def test_pa22_estados_expuestos_en_la_api():
    assert {estado.value: ESTADO_API[estado] for estado in EstadoCubicacion} == {
        "PENDIENTE_ANALISIS": "uploaded",
        "PENDIENTE_REVISION": "analyzed",
        "FALLIDA": "failed",
        "REVISADA": "reviewed",  # LAB6 · T09
        "CANCELADA": "cancelled",  # LAB6 · T11
    }


def test_pa23_carga_registra_el_plano_en_la_base(cliente_bd, planos, nuevo_repositorio):
    """Cargar usa el repositorio real: POST /api/projects deja el plano y su cubicación guardados."""
    respuesta = cliente_bd.post(
        "/api/projects",
        data={"name": "Casa Lote 12"},
        files={"file": ("plano_conocido.dxf", planos["conocido"].read_bytes(), "application/dxf")},
    )
    assert respuesta.status_code == 201
    project_id = respuesta.json()["project_id"]
    guardado = nuevo_repositorio().buscar_cubicacion(project_id)
    assert guardado["nombre"] == "Casa Lote 12"
    assert guardado["archivo_original"] == "plano_conocido.dxf"
    assert guardado["estado"] == "PENDIENTE_ANALISIS"
