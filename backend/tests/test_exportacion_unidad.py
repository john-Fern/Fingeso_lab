"""LAB6 · Exportación, historial y catálogo (Boris) · Pruebas de COMPONENTES (unitarias).

Se prueban de forma aislada, sin base de datos ni API:
- ExportadorXLSX: la planilla se abre con openpyxl, que lee el mismo formato que Excel y Calc;
- ServicioCubicacion.exportar con un fake del repositorio (RepositorioMemoria) y un stub de planos;
- las reglas del catálogo (validar_seleccion, filtrar_habilitadas) y el resumen del historial.

Técnicas (semanas 13 y 14): particiones de equivalencia, valores límite, el modelo de estados de
la cubicación y entradas pensadas para romper la planilla (guías de Whittaker).

IDs EX-U01 a EX-U12 en docs/lab6/exportacion/PLAN-PRUEBAS.md.
"""

from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from app.local_demo import RepositorioMemoria
from app.services.exportador_xlsx import DatosPlanilla, ExportadorXLSX, hora_chile, nombre_archivo
from app.services.respuesta import armar_resumen_historial
from app.services.servicio_catalogo import (
    CatalogoInvalido, ServicioCatalogo, filtrar_habilitadas, validar_seleccion,
)
from app.database.repositorio_catalogo import CatalogoMemoria
from app.services.servicio_cubicacion import EstadoNoPermitido, ProyectoNoExiste, ServicioCubicacion

RAIZ = Path(__file__).resolve().parents[2]
REVISADA = datetime(2026, 12, 17, 18, 30, tzinfo=timezone.utc)   # 15:30 en Chile (verano, UTC−3)
GENERADA = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
DOS_DE_CADA = [
    {"type": "luminaria", "x": 10.0, "y": 10.0}, {"type": "luminaria", "x": 20.0, "y": 10.0},
    {"type": "enchufe", "x": 30.0, "y": 20.0}, {"type": "enchufe", "x": 40.0, "y": 20.0},
    {"type": "interruptor", "x": 50.0, "y": 30.0}, {"type": "interruptor", "x": 60.0, "y": 30.0},
]


def planilla(items, nombre="Casa sencilla", detecciones=(), fecha=REVISADA):
    datos = DatosPlanilla(project_id=7, nombre=nombre, archivo_original="01_sencillo.png",
                          fecha_revision=fecha, items=items, detecciones=detecciones, generada=GENERADA)
    return load_workbook(BytesIO(ExportadorXLSX().exportar(datos)))


def partidas(libro) -> list[list]:
    """Filas 10 a 13 de la hoja Cubicación: tres partidas y el total."""
    hoja = libro["Cubicación"]
    return [[hoja.cell(row=f, column=c).value for c in range(1, 5)] for f in range(10, 14)]


class PlanosStub:
    def dimensiones(self, ruta):
        return (100, 50) if ruta else None

    def retirar_copia(self, ruta):
        return True


@pytest.fixture
def entorno():
    """Proyecto 1 analizado con 2 L, 2 E y 2 I. Un fixture nuevo en cada prueba."""
    repo = RepositorioMemoria()
    pid = repo.crear_plano("Casa sencilla", "01_sencillo.png", "/uploads/copia.png")
    repo.reemplazar_detecciones(pid, DOS_DE_CADA)
    servicio = ServicioCubicacion(repo, PlanosStub(), reloj=lambda: REVISADA)
    return repo, servicio, pid


# ---------- EX-U01 · estructura de la planilla (RF-12, RNF-06) ----------

def test_ex_u01_estructura_de_la_planilla():
    libro = planilla({"luminaria": 2, "enchufe": 2, "interruptor": 2})
    assert libro.sheetnames == ["Cubicación", "Detalle"]
    hoja = libro["Cubicación"]
    assert hoja["A1"].value == "Cubicación de componentes eléctricos"
    assert [hoja.cell(row=f, column=1).value for f in range(3, 8)] == [
        "Proyecto", "N.º de proyecto", "Plano", "Revisada (hora de Chile)", "Generada (hora de Chile)"]
    assert [hoja["B3"].value, hoja["B4"].value, hoja["B5"].value] == ["Casa sencilla", 7, "01_sencillo.png"]
    assert [c.value for c in hoja[9][:4]] == ["Partida", "Descripción", "Unidad", "Cantidad"]
    assert partidas(libro) == [
        [1, "Luminaria", "un", 2], [2, "Enchufe", "un", 2], [3, "Interruptor", "un", 2], [None, "Total", "un", 6]]
    # Cantidades numéricas enteras, no texto ni fórmulas (RNF-06: cualquier lector ve la cifra).
    for fila in range(10, 14):
        celda = hoja.cell(row=fila, column=4)
        assert celda.data_type == "n" and isinstance(celda.value, int)
    assert libro.properties.creator == "CubicaPlanos"


# ---------- EX-U02 y EX-U03 · ceros, claves ausentes y total (RF-12, RNF-04) ----------

@pytest.mark.parametrize("items, esperado", [
    ({"luminaria": 0, "enchufe": 0, "interruptor": 0}, [0, 0, 0, 0]),   # plano sin componentes
    ({}, [0, 0, 0, 0]),                                                  # sin ítems: no quedan celdas vacías
    ({"luminaria": 1}, [1, 0, 0, 1]),                                    # claves ausentes valen 0
])
def test_ex_u02_ceros_y_claves_ausentes(items, esperado):
    assert [fila[3] for fila in partidas(planilla(items))] == esperado


@pytest.mark.parametrize("items", [
    {"luminaria": 2, "enchufe": 2, "interruptor": 2},
    {"luminaria": 1, "enchufe": 2, "interruptor": 3},
    {"luminaria": 10, "enchufe": 8, "interruptor": 6},
    {"luminaria": 9999, "enchufe": 0, "interruptor": 1},
])
def test_ex_u03_total_es_la_suma_de_las_partidas(items):
    filas = partidas(planilla(items))
    assert [f[3] for f in filas[:3]] == [items["luminaria"], items["enchufe"], items["interruptor"]]
    assert filas[3][3] == sum(items.values())


# ---------- EX-U04 · el nombre siempre es texto (RNF-06, entradas peligrosas) ----------

@pytest.mark.parametrize("nombre", [
    '=HYPERLINK("http://ejemplo.cl";"abrir")', "=1+1", "+SUMA(A1:A3)", "-2", "@x",
    "Casa Ñuñoa – 2.º piso", "Plano 💡", "x" * 300,
])
def test_ex_u04_nombre_como_texto(nombre):
    celda = planilla({"luminaria": 1}, nombre=nombre)["Cubicación"]["B3"]
    assert celda.data_type == "s" and celda.value == nombre


def test_ex_u04_caracteres_de_control_se_quitan():
    celda = planilla({}, nombre="Casa\x01 sencilla\x07")["Cubicación"]["B3"]
    assert celda.value == "Casa sencilla"


# ---------- EX-U05 · fechas en hora de Chile ----------

@pytest.mark.parametrize("fecha, esperado", [
    (datetime(2026, 12, 17, 18, 30, tzinfo=timezone.utc), datetime(2026, 12, 17, 15, 30)),   # verano, UTC−3
    (datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc), datetime(2026, 7, 1, 8, 0)),          # invierno, UTC−4
    (datetime(2026, 12, 17, 18, 30), datetime(2026, 12, 17, 15, 30)),                         # sin zona = UTC (SQLite)
])
def test_ex_u05_fecha_en_hora_de_chile(fecha, esperado):
    assert hora_chile(fecha) == esperado
    hoja = planilla({}, fecha=fecha)["Cubicación"]
    assert hoja["B6"].value == esperado and hoja["B6"].number_format == "dd-mm-yyyy hh:mm"
    assert hoja["B7"].value == datetime(2026, 12, 18, 9, 0)


# ---------- EX-U06 · nombre del archivo descargado ----------

@pytest.mark.parametrize("nombre, archivo", [
    ("Casa sencilla", "cubicacion-7-casa-sencilla.xlsx"),
    ("Ñuñoa / 2.º piso", "cubicacion-7-nunoa-2-o-piso.xlsx"),
    ("..\\..\\windows\\system32", "cubicacion-7-windows-system32.xlsx"),
    ('"; rm -rf', "cubicacion-7-rm-rf.xlsx"),
    ("///", "cubicacion-7.xlsx"),
    ("", "cubicacion-7.xlsx"),
    ("💡💡", "cubicacion-7.xlsx"),
])
def test_ex_u06_nombre_de_archivo(nombre, archivo):
    assert nombre_archivo(7, nombre) == archivo


def test_ex_u06_nombre_largo_se_acorta():
    archivo = nombre_archivo(7, "Edificio " * 20)
    assert archivo.startswith("cubicacion-7-edificio-") and len(archivo) <= len("cubicacion-7-.xlsx") + 40
    assert not archivo.removesuffix(".xlsx").endswith("-")


# ---------- EX-U07 · hoja Detalle coherente con las partidas (RF-12, RNF-04) ----------

def test_ex_u07_detalle_coincide_con_partidas():
    detecciones = [
        {"id": 1, "type": "enchufe", "x": 10.04, "y": 20.0, "origin": "auto", "excluded": False, "original_type": "luminaria"},
        {"id": 2, "type": "enchufe", "x": 30.0, "y": 40.0, "origin": "auto", "excluded": True, "original_type": "enchufe"},
        {"id": 3, "type": "interruptor", "x": 320.0, "y": 420.0, "origin": "manual", "excluded": False, "original_type": None},
        {"id": 4, "type": "luminaria", "x": None, "y": None, "origin": "auto", "excluded": False, "original_type": "luminaria"},
    ]
    libro = planilla({"luminaria": 1, "enchufe": 1, "interruptor": 1}, detecciones=detecciones)
    hoja = libro["Detalle"]
    filas = [[c.value for c in fila] for fila in hoja.iter_rows(min_row=2)]
    assert [c.value for c in hoja[1]] == ["ID", "Tipo", "X (px)", "Y (px)", "Origen", "Estado", "Tipo original"]
    assert filas == [
        [1, "Enchufe", 10.0, 20.0, "Modelo", "Vigente", "Luminaria"],
        [2, "Enchufe", 30.0, 40.0, "Modelo", "Excluida", "Enchufe"],
        [3, "Interruptor", 320.0, 420.0, "Manual", "Vigente", "—"],
        [4, "Luminaria", None, None, "Modelo", "Vigente", "Luminaria"],
    ]
    vigentes = {}
    for fila in filas:
        if fila[5] == "Vigente":
            vigentes[fila[1]] = vigentes.get(fila[1], 0) + 1
    assert vigentes == {"Enchufe": 1, "Interruptor": 1, "Luminaria": 1} == {
        f[1]: f[3] for f in partidas(libro)[:3]}


# ---------- EX-U08 · exportar según el estado de la cubicación (modelo de estados del LAB3) ----------

def test_ex_u08_solo_se_exporta_una_revisada(entorno):
    repo, servicio, pid = entorno
    with pytest.raises(EstadoNoPermitido, match="Confirma la revisión"):
        servicio.exportar(pid)  # PENDIENTE_REVISION
    servicio.confirmar(pid, repo.buscar_cubicacion(pid)["version"])
    resultado = servicio.exportar(pid)
    assert resultado.nombre_archivo == f"cubicacion-{pid}-casa-sencilla.xlsx"
    assert resultado.tipo == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert [f[3] for f in partidas(load_workbook(BytesIO(resultado.contenido)))] == [2, 2, 2, 6]


@pytest.mark.parametrize("preparar, mensaje", [
    (lambda repo, s, pid: None, None),                                              # PENDIENTE_REVISION
    (lambda repo, s, pid: repo.marcar_fallida(pid, "ilegible"), "falló"),           # FALLIDA
    (lambda repo, s, pid: s.cancelar(pid, repo.buscar_cubicacion(pid)["version"]), "cancelada"),
])
def test_ex_u08_estados_no_exportables(entorno, preparar, mensaje):
    repo, servicio, pid = entorno
    preparar(repo, servicio, pid)
    antes = repo.buscar_cubicacion(pid)
    with pytest.raises(EstadoNoPermitido, match=mensaje) as error:
        servicio.exportar(pid)
    assert error.value.status == 409
    assert repo.buscar_cubicacion(pid)["version"] == antes["version"]  # no cambia nada


def test_ex_u08_pendiente_de_analisis_y_proyecto_inexistente():
    repo = RepositorioMemoria()
    servicio = ServicioCubicacion(repo, PlanosStub())
    pid = repo.crear_plano("Casa", "a.png", "/uploads/a.png")
    with pytest.raises(EstadoNoPermitido, match="Analiza el plano"):
        servicio.exportar(pid)
    with pytest.raises(ProyectoNoExiste) as error:
        servicio.exportar(999)
    assert error.value.status == 404


# ---------- EX-U09 · la planilla usa los ítems guardados y no recalcula (RNF-04) ----------

def test_ex_u09_usa_items_confirmados_y_no_cambia_la_version(entorno):
    repo, servicio, pid = entorno
    servicio.confirmar(pid, repo.buscar_cubicacion(pid)["version"])
    version = repo.buscar_cubicacion(pid)["version"]
    # Si alguien alterara las detecciones después de confirmar, la planilla igual usa los ítems.
    repo._planos[pid]["symbols"] = repo._planos[pid]["symbols"][:1]
    contenido = servicio.exportar(pid).contenido
    assert [f[3] for f in partidas(load_workbook(BytesIO(contenido)))] == [2, 2, 2, 6]
    assert repo.buscar_cubicacion(pid)["version"] == version
    assert repo.buscar_cubicacion(pid)["estado"] == "REVISADA"


# ---------- EX-U10 · catálogo: particiones de la selección (RF-13) ----------

@pytest.mark.parametrize("seleccion, esperado", [
    (["luminaria"], ("luminaria",)),
    (["enchufe"], ("enchufe",)),
    (["interruptor"], ("interruptor",)),
    (["interruptor", "luminaria"], ("luminaria", "interruptor")),   # se ordena como el catálogo
    (["enchufe", "interruptor"], ("enchufe", "interruptor")),
    (["luminaria", "enchufe"], ("luminaria", "enchufe")),
    (["luminaria", "enchufe", "interruptor"], ("luminaria", "enchufe", "interruptor")),
    (["enchufe", "enchufe"], ("enchufe",)),                         # repetir no es error
])
def test_ex_u10_seleccion_valida(seleccion, esperado):
    assert validar_seleccion(seleccion) == esperado


@pytest.mark.parametrize("seleccion", [
    [], "luminaria", None, {"luminaria": True}, ["Luminaria"], ["mueble"], [""], [1], [None], [True],
    ["luminaria", "mueble"], [["luminaria"]],
])
def test_ex_u10_seleccion_invalida(seleccion):
    with pytest.raises(CatalogoInvalido):
        validar_seleccion(seleccion)


def test_ex_u10_servicio_no_guarda_una_seleccion_invalida():
    servicio = ServicioCatalogo(CatalogoMemoria())
    servicio.actualizar(["luminaria", "enchufe"])
    with pytest.raises(CatalogoInvalido):
        servicio.actualizar([])
    assert servicio.habilitadas() == ("luminaria", "enchufe")
    assert servicio.consultar()["categories"][2] == {"key": "interruptor", "name": "Interruptor", "enabled": False}


# ---------- EX-U11 · filtro del análisis por categorías habilitadas (RF-13) ----------

def predicciones_sencillo():
    return json.loads((RAIZ / "docs/p3-02/results/01_sencillo.contract.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("habilitadas, esperado", [
    (("luminaria", "enchufe", "interruptor"), {"luminaria": 2, "enchufe": 2, "interruptor": 2}),
    (("luminaria", "enchufe"), {"luminaria": 2, "enchufe": 2}),
    (("interruptor",), {"interruptor": 2}),
])
def test_ex_u11_filtrar_habilitadas(habilitadas, esperado):
    entrada = predicciones_sencillo()
    salida = filtrar_habilitadas(entrada, habilitadas)
    conteo = {}
    for d in salida:
        conteo[d["type"]] = conteo.get(d["type"], 0) + 1
    assert conteo == esperado
    assert salida == [d for d in entrada if d["type"] in habilitadas]  # mismo orden y mismos datos


def test_ex_u11_lista_vacia():
    assert filtrar_habilitadas([], ("luminaria",)) == []


# ---------- EX-U12 · resumen del historial ----------

def test_ex_u12_resumen_del_historial():
    resumen = armar_resumen_historial({
        "project_id": 4, "nombre": "Casa", "archivo_original": "casa.png",
        "fecha_revision": datetime(2026, 12, 17, 18, 30), "items": {"luminaria": 1, "interruptor": 3},
        "correcciones": 2,
    })
    assert resumen == {
        "project_id": 4, "name": "Casa", "file_name": "casa.png",
        "reviewed_at": "2026-12-17T18:30:00+00:00",
        "counts": {"luminaria": 1, "enchufe": 0, "interruptor": 3}, "total": 4, "corrections": 2,
    }


def test_ex_u12_historial_en_memoria_ordena_y_filtra(entorno):
    repo, servicio, pid = entorno
    otro = repo.crear_plano("Edificio 100%", "b.png", "/uploads/b.png")
    repo.reemplazar_detecciones(otro, DOS_DE_CADA[:1])
    servicio.confirmar(pid, repo.buscar_cubicacion(pid)["version"])
    ServicioCubicacion(repo, PlanosStub(), reloj=lambda: GENERADA).confirmar(
        otro, repo.buscar_cubicacion(otro)["version"])
    assert [r["project_id"] for r in repo.listar_revisadas()] == [otro, pid]   # la más reciente primero
    assert [r["project_id"] for r in repo.listar_revisadas("CASA")] == [pid]
    assert repo.listar_revisadas("no existe") == []
    assert len(repo.listar_revisadas(limite=1)) == 1
