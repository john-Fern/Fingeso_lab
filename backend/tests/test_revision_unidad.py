"""LAB6 · Revisión (Jon) · Pruebas de COMPONENTES (unitarias, caja blanca).

Se prueba ServicioCubicacion y sus reglas de forma AISLADA (semana 14):
- sin base de datos: el repositorio se reemplaza por un fake (RepositorioMemoria, una
  implementación simplificada que funciona) y ServicioPlanos por un stub con medidas fijas;
- técnicas: particiones de equivalencia, valores límite y el modelo de estados de la clase.

IDs RV-U01 a RV-U09. Están en docs/lab6/revision/PLAN-PRUEBAS.md con su requerimiento.
"""

import math
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.local_demo import RepositorioMemoria
from app.services.respuesta import armar_respuesta, contar_correcciones
from app.services.servicio_cubicacion import (
    DatosInvalidos, DeteccionNoExiste, EstadoNoPermitido, PlanoNoDisponible, ProyectoNoExiste,
    ServicioCubicacion, VersionDesactualizada, exigir_editable, exigir_version, totales_vigentes,
    validar_punto, validar_tipo,
)

DOS_DE_CADA = [
    {"type": "luminaria", "x": 10.0, "y": 10.0}, {"type": "luminaria", "x": 20.0, "y": 10.0},
    {"type": "enchufe", "x": 30.0, "y": 20.0}, {"type": "enchufe", "x": 40.0, "y": 20.0},
    {"type": "interruptor", "x": 50.0, "y": 30.0}, {"type": "interruptor", "x": 60.0, "y": 30.0},
]
FECHA = datetime(2026, 12, 17, 19, 0, tzinfo=timezone.utc)


class PlanosStub:
    """Stub de ServicioPlanos: medidas fijas de 100 × 50 px y registro de las copias retiradas."""

    def __init__(self, dimensiones=(100, 50), falla_al_retirar: Exception | None = None):
        self._dimensiones = dimensiones
        self.falla_al_retirar = falla_al_retirar
        self.retiradas: list[str] = []

    def dimensiones(self, ruta):
        return self._dimensiones if ruta else None

    def retirar_copia(self, ruta):
        if self.falla_al_retirar:
            raise self.falla_al_retirar
        self.retiradas.append(ruta)
        return True


@pytest.fixture
def entorno():
    """Proyecto 1 analizado con 2 L, 2 E y 2 I (versión 2). Un fixture nuevo en cada prueba (FIRST)."""
    repo = RepositorioMemoria()
    planos = PlanosStub()
    pid = repo.crear_plano("Casa", "plano.png", "/uploads/copia.png")
    repo.reemplazar_detecciones(pid, DOS_DE_CADA)
    return repo, planos, ServicioCubicacion(repo, planos, reloj=lambda: FECHA), pid


# ---------- RV-U01 · validar_tipo: particiones de equivalencia ----------

@pytest.mark.parametrize("tipo", ["luminaria", "enchufe", "interruptor"])
def test_rv_u01_tipo_valido(tipo):
    assert validar_tipo(tipo) == tipo


@pytest.mark.parametrize("tipo", ["mueble", "", "Luminaria", " enchufe", None, 1, ["luminaria"]])
def test_rv_u01_tipo_invalido(tipo):
    with pytest.raises(DatosInvalidos):
        validar_tipo(tipo)


# ---------- RV-U02 · validar_punto: valores límite en un plano de 100 × 50 ----------

@pytest.mark.parametrize("x, y", [(0, 0), (100, 50), (0, 50), (100, 0), (50, 25), (0.001, 49.999)])
def test_rv_u02_punto_en_el_limite_o_dentro(x, y):
    assert validar_punto(x, y, (100, 50)) == (x, y)


@pytest.mark.parametrize("x, y", [(-0.001, 0), (100.001, 25), (50, -1), (50, 50.5),
                                  (math.nan, 1), (1, math.inf), (-math.inf, 0), (True, 1)])
def test_rv_u02_punto_fuera_o_no_numerico(x, y):
    with pytest.raises(DatosInvalidos):
        validar_punto(x, y, (100, 50))


def test_rv_u02_sin_plano_no_se_puede_ubicar():
    with pytest.raises(PlanoNoDisponible):
        validar_punto(1, 1, None)


# ---------- RV-U03 · modelo de estados: solo PENDIENTE_REVISION es editable ----------

def test_rv_u03_estado_editable():
    exigir_editable("PENDIENTE_REVISION")


@pytest.mark.parametrize("estado, texto", [
    ("PENDIENTE_ANALISIS", "Analiza el plano"), ("FALLIDA", "falló"),
    ("REVISADA", "solo lectura"), ("CANCELADA", "cancelada"),
])
def test_rv_u03_estados_no_editables(estado, texto):
    with pytest.raises(EstadoNoPermitido, match=texto):
        exigir_editable(estado)


# ---------- RV-U04 · versión: igual pasa, anterior o posterior se rechaza ----------

def test_rv_u04_version():
    exigir_version(5, 5)
    for enviada in (4, 6):
        with pytest.raises(VersionDesactualizada):
            exigir_version(5, enviada)


# ---------- RV-U05 · conteo de vigentes (RF-06) y fuente única de totales revisados ----------

def test_rv_u05_excluidas_no_cuentan():
    simbolos = [{"id": i, **d, "excluded": i == 0} for i, d in enumerate(DOS_DE_CADA)]
    assert totales_vigentes(simbolos) == {"luminaria": 1, "enchufe": 2, "interruptor": 2}


def test_rv_u05_colecciones_vacias_y_todas_excluidas():
    assert totales_vigentes([]) == {"luminaria": 0, "enchufe": 0, "interruptor": 0}
    todas = [{"id": i, **d, "excluded": True} for i, d in enumerate(DOS_DE_CADA)]
    assert totales_vigentes(todas) == {"luminaria": 0, "enchufe": 0, "interruptor": 0}


def test_rv_u05_revisada_usa_los_items_confirmados():
    cubicacion = {"project_id": 1, "estado": "REVISADA", "version": 9, "fecha_revision": FECHA}
    simbolos = [{"id": i, **d} for i, d in enumerate(DOS_DE_CADA)]
    respuesta = armar_respuesta(cubicacion, simbolos, {"luminaria": 1, "enchufe": 2, "interruptor": 3})
    assert respuesta["counts"] == {"luminaria": 1, "enchufe": 2, "interruptor": 3}
    assert respuesta["total"] == 6
    assert respuesta["status"] == "reviewed"
    assert respuesta["reviewed_at"] == "2026-12-17T19:00:00+00:00"


# ---------- RV-U06 · qué cuenta como corrección (aviso antes de reanalizar) ----------

def test_rv_u06_correcciones():
    base = {"id": 1, "type": "luminaria", "x": 1, "y": 1}
    assert contar_correcciones([base]) == 0
    assert contar_correcciones([{**base, "origin": "auto", "original_type": "luminaria", "type": "enchufe"}]) == 1
    assert contar_correcciones([{**base, "excluded": True}]) == 1
    assert contar_correcciones([{**base, "origin": "manual", "original_type": None}]) == 1
    # Reclasificada y además excluida sigue siendo una sola detección corregida.
    assert contar_correcciones([{**base, "type": "enchufe", "original_type": "luminaria", "excluded": True}]) == 1


# ---------- RV-U07 · operaciones del servicio con el fake ----------

def test_rv_u07_reclasificar_conserva_id_y_coordenadas(entorno):
    repo, _, servicio, pid = entorno
    antes = repo.armar_respuesta(pid)
    elegido = antes["symbols"][0]
    respuesta = servicio.reclasificar(pid, elegido["id"], "enchufe", antes["version"])
    nuevo = next(s for s in respuesta["symbols"] if s["id"] == elegido["id"])
    assert (nuevo["x"], nuevo["y"], nuevo["type"], nuevo["original_type"]) == (10.0, 10.0, "enchufe", "luminaria")
    assert respuesta["counts"] == {"luminaria": 1, "enchufe": 3, "interruptor": 2}
    assert respuesta["version"] == antes["version"] + 1
    assert respuesta["corrections"] == 1


def test_rv_u07_mismo_tipo_no_es_cambio(entorno):
    repo, _, servicio, pid = entorno
    antes = repo.armar_respuesta(pid)
    respuesta = servicio.reclasificar(pid, antes["symbols"][0]["id"], "luminaria", antes["version"])
    assert respuesta["version"] == antes["version"] and respuesta["corrections"] == 0


def test_rv_u07_excluir_dos_veces_resta_una_vez(entorno):
    repo, _, servicio, pid = entorno
    version = repo.armar_respuesta(pid)["version"]
    simbolo = repo.armar_respuesta(pid)["symbols"][2]["id"]
    primera = servicio.cambiar_exclusion(pid, simbolo, True, version)
    segunda = servicio.cambiar_exclusion(pid, simbolo, True, primera["version"])
    assert primera["counts"]["enchufe"] == segunda["counts"]["enchufe"] == 1
    assert segunda["version"] == primera["version"]  # repetir no genera otro cambio
    restaurada = servicio.cambiar_exclusion(pid, simbolo, False, segunda["version"])
    assert restaurada["counts"]["enchufe"] == 2 and restaurada["corrections"] == 0


def test_rv_u07_no_se_reclasifica_una_excluida(entorno):
    repo, _, servicio, pid = entorno
    simbolo = repo.armar_respuesta(pid)["symbols"][0]["id"]
    excluida = servicio.cambiar_exclusion(pid, simbolo, True, repo.armar_respuesta(pid)["version"])
    with pytest.raises(EstadoNoPermitido, match="Restáuralo"):
        servicio.reclasificar(pid, simbolo, "enchufe", excluida["version"])


def test_rv_u07_errores_de_identificacion(entorno):
    repo, _, servicio, pid = entorno
    version = repo.armar_respuesta(pid)["version"]
    with pytest.raises(ProyectoNoExiste):
        servicio.reclasificar(999, 1, "enchufe", version)
    with pytest.raises(DeteccionNoExiste):
        servicio.cambiar_exclusion(pid, 999, True, version)
    with pytest.raises(VersionDesactualizada):
        servicio.agregar_faltante(pid, "enchufe", 1, 1, version - 1)


def test_rv_u07_agregar_y_la_falla_no_deja_cambios(entorno):
    repo, _, servicio, pid = entorno
    version = repo.armar_respuesta(pid)["version"]
    respuesta = servicio.agregar_faltante(pid, "interruptor", 100, 50, version)  # esquina inferior derecha
    nuevo = next(s for s in respuesta["symbols"] if s["id"] == respuesta["created_id"])
    assert nuevo == {"id": respuesta["created_id"], "type": "interruptor", "x": 100.0, "y": 50.0,
                     "origin": "manual", "excluded": False, "original_type": None}
    with pytest.raises(DatosInvalidos):
        servicio.agregar_faltante(pid, "interruptor", 101, 50, respuesta["version"])
    assert len(repo.listar_detecciones(pid)) == 7


# ---------- RV-U08 · confirmar y cancelar en el modelo de estados ----------

def test_rv_u08_confirmar_guarda_totales_y_retira_la_copia(entorno):
    repo, planos, servicio, pid = entorno
    respuesta = servicio.confirmar(pid, repo.armar_respuesta(pid)["version"])
    assert respuesta["status"] == "reviewed"
    assert repo.items_confirmados(pid) == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
    assert planos.retiradas == ["/uploads/copia.png"]
    assert repo.buscar_cubicacion(pid)["ruta_temporal"] is None
    for operacion in (lambda v: servicio.confirmar(pid, v), lambda v: servicio.cancelar(pid, v),
                      lambda v: servicio.agregar_faltante(pid, "enchufe", 1, 1, v)):
        with pytest.raises(EstadoNoPermitido):
            operacion(respuesta["version"])


def test_rv_u08_no_se_confirma_sin_analizar():
    repo = RepositorioMemoria()
    pid = repo.crear_plano("Casa", "plano.png", "/uploads/copia.png")
    servicio = ServicioCubicacion(repo, PlanosStub())
    with pytest.raises(EstadoNoPermitido, match="Analiza"):
        servicio.confirmar(pid, 1)
    repo.marcar_fallida(pid, "ilegible")
    with pytest.raises(EstadoNoPermitido, match="falló"):
        servicio.confirmar(pid, 2)


def test_rv_u08_cancelar(entorno):
    repo, planos, servicio, pid = entorno
    respuesta = servicio.cancelar(pid, repo.armar_respuesta(pid)["version"])
    assert respuesta["status"] == "cancelled" and planos.retiradas == ["/uploads/copia.png"]


# ---------- RV-U09 · limpieza de temporales (mock: se verifica cómo se llamó) ----------

def test_rv_u09_falla_al_retirar_y_reintento(entorno):
    repo, planos, servicio, pid = entorno
    planos.falla_al_retirar = PermissionError("archivo en uso")
    respuesta = servicio.confirmar(pid, repo.armar_respuesta(pid)["version"])
    assert respuesta["status"] == "reviewed"  # la confirmación no se pierde
    assert repo.buscar_cubicacion(pid)["ruta_temporal"] == "/uploads/copia.png"
    assert repo.pendientes_de_limpieza() == [pid]

    planos.falla_al_retirar = None
    assert servicio.limpiar_pendientes() == 1
    assert repo.pendientes_de_limpieza() == [] and planos.retiradas == ["/uploads/copia.png"]
    assert servicio.limpiar_pendientes() == 0  # repetir no hace nada


def test_rv_u09_nunca_retira_la_copia_de_un_proyecto_en_revision(entorno):
    repo, planos, servicio, pid = entorno
    assert servicio.limpiar_temporal(pid) is False
    assert planos.retiradas == [] and repo.buscar_cubicacion(pid)["ruta_temporal"]


def test_rv_u09_servicio_planos_real_no_borra_fuera_de_la_carpeta(tmp_path):
    from app.services.servicio_planos import ServicioPlanos

    carpeta = tmp_path / "uploads"
    carpeta.mkdir()
    propia, ajena = carpeta / "copia.png", tmp_path / "original_del_usuario.png"
    for archivo in (propia, ajena):
        archivo.write_bytes(b"x")
    planos = ServicioPlanos(carpeta)
    assert planos.retirar_copia(str(ajena)) and ajena.exists()  # RNF-02: el original no se toca
    assert planos.retirar_copia(str(propia)) and not propia.exists()
    assert planos.retirar_copia(str(propia))  # ya no existe: repetir es seguro
    assert planos.retirar_copia(None)
    assert planos.dimensiones(str(Path(ajena))) is None
