"""LAB6 · Exportación, historial y catálogo (Boris) · Pruebas del SISTEMA.

Sin dobles: API en otro proceso (uvicorn), PostgreSQL 16 de pruebas y YOLO11n real en CPU.

- EX-S01 por HTTP: tres cubicaciones (sin cambios 2/2/2, corregida 1/2/3 y plano vacío 0/0/0),
  exportarlas, reiniciar la API, verlas en el historial y reexportarlas sin el plano.
- EX-S02 el catálogo con el modelo real: sin interruptores, el mismo plano da 2/2/0.
- EX-S03 RNF-06: las tres planillas abiertas en Microsoft Excel (tools/verificar_excel.ps1).
  Se ejecuta solo con LAB6_EXCEL=1, porque necesita Excel instalado.
- EX-S04 a EX-S08 en el navegador (tools/verify_lab6_exportacion.py), con LAB6_BROWSER_PYTHON.

Las planillas y el registro quedan en .runtime/exportacion/.
"""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess

import pytest
from openpyxl import load_workbook
from sqlalchemy import text

from .test_sistema_ml import api_real, puerto_libre

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures/ml"
SALIDA = ROOT / ".runtime/exportacion"
POSTGRES = pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requiere PostgreSQL de pruebas")


def cargar_y_analizar(cliente, nombre, plano="01_sencillo.png") -> dict:
    archivo = FIXTURES / plano
    pid = cliente.post("/api/projects", data={"name": nombre},
                       files={"file": (archivo.name, archivo.read_bytes())}).raise_for_status().json()["project_id"]
    return cliente.post(f"/api/projects/{pid}/analyze").raise_for_status().json()  # YOLO real


def corregir(cliente, r) -> int:
    """Escenario S03: una luminaria era enchufe, un enchufe sobraba y faltaba un interruptor."""
    ruta = f"/api/projects/{r['project_id']}"
    luminaria = next(s for s in r["symbols"] if s["type"] == "luminaria")
    enchufe = next(s for s in r["symbols"] if s["type"] == "enchufe")
    v = cliente.patch(f"{ruta}/symbols/{luminaria['id']}", json={"type": "enchufe", "version": r["version"]}).json()["version"]
    v = cliente.patch(f"{ruta}/symbols/{enchufe['id']}", json={"excluded": True, "version": v}).json()["version"]
    return cliente.post(f"{ruta}/symbols", json={"type": "interruptor", "x": 320, "y": 420, "version": v}).json()["version"]


def tres_cubicaciones(cliente) -> dict[str, dict]:
    """Confirma las tres cubicaciones del plan y devuelve {nombre: respuesta de /confirm}."""
    confirmadas = {}
    casos = (("sencilla", "EX-S Casa sencilla", "01_sencillo.png", False),
             ("corregida", "EX-S Casa corregida", "01_sencillo.png", True),
             ("vacia", "EX-S Plano vacío", "04_sin_componentes.png", False))
    for clave, nombre, plano, con_cambios in casos:
        r = cargar_y_analizar(cliente, nombre, plano)
        version = corregir(cliente, r) if con_cambios else r["version"]
        confirmadas[clave] = cliente.post(f"/api/projects/{r['project_id']}/confirm",
                                          json={"version": version}).raise_for_status().json()
    return confirmadas


def cantidades(contenido: bytes) -> list[int]:
    hoja = load_workbook(BytesIO(contenido))["Cubicación"]
    return [hoja.cell(row=f, column=4).value for f in range(10, 14)]


def celdas(contenido: bytes) -> list:
    libro = load_workbook(BytesIO(contenido))
    return [(h.title, c.coordinate, c.value) for h in libro.worksheets for fila in h.iter_rows()
            for c in fila if not (h.title == "Cubicación" and c.coordinate == "B7")]


ESPERADO = {"sencilla": [2, 2, 2, 6], "corregida": [1, 2, 3, 6], "vacia": [0, 0, 0, 0]}


@POSTGRES
def test_ex_s01_exportar_reiniciar_y_reexportar(motor_postgres, carpeta_planos):
    """RF-12, historial y reexportación, RNF-02 y RNF-04 con servicios reales."""
    SALIDA.mkdir(parents=True, exist_ok=True)
    puerto = puerto_libre()
    with api_real(carpeta_planos, puerto) as cliente:
        confirmadas = tres_cubicaciones(cliente)
        planillas = {}
        for clave, confirmada in confirmadas.items():
            pid = confirmada["project_id"]
            r = cliente.get(f"/api/projects/{pid}/export").raise_for_status()
            assert cantidades(r.content) == ESPERADO[clave] == [
                *confirmada["counts"].values(), confirmada["total"]]
            assert r.headers["content-disposition"].startswith(f'attachment; filename="cubicacion-{pid}-')
            planillas[clave] = r.content
            (SALIDA / f"{clave}.xlsx").write_bytes(r.content)
        assert list(carpeta_planos.glob("*.png")) == []  # T11: ninguna copia temporal

    with api_real(carpeta_planos, puerto) as cliente:  # otro proceso: lo confirmado persiste
        historial = cliente.get("/api/history", params={"q": "EX-S"}).raise_for_status().json()["items"]
        ids = [confirmadas[c]["project_id"] for c in ("vacia", "corregida", "sencilla")]
        assert [h["project_id"] for h in historial] == ids
        for clave, confirmada in confirmadas.items():
            fila = next(h for h in historial if h["project_id"] == confirmada["project_id"])
            assert fila["counts"] == confirmada["counts"] and fila["reviewed_at"] == confirmada["reviewed_at"]
            reexportada = cliente.get(f"/api/projects/{confirmada['project_id']}/export").raise_for_status()
            assert celdas(reexportada.content) == celdas(planillas[clave])  # sin plano ni modelo

    with motor_postgres.connect() as conexion:
        for clave, confirmada in confirmadas.items():
            pid = confirmada["project_id"]
            items = dict(conexion.execute(text(
                "SELECT i.categoria, i.cantidad FROM item_cubicacion i JOIN cubicacion c ON c.id = i.cubicacion_id "
                "WHERE c.plano_id = :p"), {"p": pid}).all())
            assert [items["luminaria"], items["enchufe"], items["interruptor"]] == ESPERADO[clave][:3]
            assert conexion.scalar(text("SELECT ruta_temporal FROM plano WHERE id = :p"), {"p": pid}) is None
    (SALIDA / "sistema.json").write_text(json.dumps(
        {"EX-S01": {c: {"project_id": v["project_id"], "conteo": ESPERADO[c]} for c, v in confirmadas.items()}},
        indent=2, ensure_ascii=False), encoding="utf-8")


@POSTGRES
def test_ex_s02_catalogo_con_el_modelo_real(motor_postgres, carpeta_planos):
    """RF-13. El catálogo filtra lo que entrega YOLO y no cambia lo ya confirmado."""
    with api_real(carpeta_planos, puerto_libre()) as cliente:
        antes = cargar_y_analizar(cliente, "EX-S02 antes")
        confirmada = cliente.post(f"/api/projects/{antes['project_id']}/confirm",
                                  json={"version": antes["version"]}).raise_for_status().json()
        try:
            cliente.put("/api/catalog", json={"enabled": ["luminaria", "enchufe"]}).raise_for_status()
            sin_interruptores = cargar_y_analizar(cliente, "EX-S02 sin interruptores")
            assert sin_interruptores["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 0}
            assert cliente.get(f"/api/projects/{antes['project_id']}/results").json() == confirmada
            assert cantidades(cliente.get(f"/api/projects/{antes['project_id']}/export").content) == [2, 2, 2, 6]
        finally:
            cliente.put("/api/catalog", json={"enabled": ["luminaria", "enchufe", "interruptor"]})
        assert cargar_y_analizar(cliente, "EX-S02 restaurado")["counts"] == {
            "luminaria": 2, "enchufe": 2, "interruptor": 2}


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL") or os.getenv("LAB6_EXCEL") != "1",
                    reason="Requiere PostgreSQL de pruebas y Microsoft Excel (LAB6_EXCEL=1)")
def test_ex_s03_excel_lee_lo_mismo(motor_postgres, carpeta_planos):
    """RNF-06. Las planillas generadas por la API real se abren en Excel con las mismas cifras."""
    SALIDA.mkdir(parents=True, exist_ok=True)
    with api_real(carpeta_planos, puerto_libre()) as cliente:
        confirmadas = tres_cubicaciones(cliente)
        rutas = []
        for clave, confirmada in confirmadas.items():
            ruta = SALIDA / f"excel-{clave}.xlsx"
            ruta.write_bytes(cliente.get(f"/api/projects/{confirmada['project_id']}/export").raise_for_status().content)
            rutas.append(ruta)
    proceso = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "tools/verificar_excel.ps1"),
         *map(str, rutas)], capture_output=True, timeout=300)
    assert proceso.returncode == 0, proceso.stderr.decode("utf-8", "replace")  # muestra el error de Excel
    leido = json.loads(proceso.stdout.decode("utf-8").strip())
    for ruta, (clave, confirmada), excel in zip(rutas, confirmadas.items(), leido["archivos"]):
        assert excel["archivo"] == ruta.name
        assert excel["hojas"] == ["Cubicación", "Detalle"]
        assert excel["numero"] == confirmada["project_id"] and not excel["proyecto_tiene_formula"]
        assert excel["partidas"] == [["Luminaria", ESPERADO[clave][0]], ["Enchufe", ESPERADO[clave][1]],
                                     ["Interruptor", ESPERADO[clave][2]], ["Total", ESPERADO[clave][3]]]
        assert excel["cantidades_son_numeros"]
        assert excel["filas_detalle"] == len(confirmada["symbols"])
    (SALIDA / "excel.json").write_text(json.dumps(leido, indent=2, ensure_ascii=False), encoding="utf-8")


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL") or not os.getenv("LAB6_BROWSER_PYTHON"),
                    reason="Requiere PostgreSQL de pruebas y Python con Playwright")
def test_ex_s04_a_s08_navegador(motor_postgres, carpeta_planos, monkeypatch):
    """EX-S04 a EX-S08. React, FastAPI, PostgreSQL y CPU reales en Chromium."""
    puerto_web = os.getenv("LAB6_EXPORTACION_WEB_PORT", "15178")
    monkeypatch.setenv("CORS_ORIGINS", f"http://127.0.0.1:{puerto_web}")
    with api_real(carpeta_planos, puerto_libre()) as cliente:
        subprocess.run([os.environ["LAB6_BROWSER_PYTHON"], str(ROOT / "tools/verify_lab6_exportacion.py"),
                        str(cliente.base_url).rstrip("/")], check=True, timeout=900)
