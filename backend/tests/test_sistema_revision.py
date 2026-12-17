"""LAB6 · Revisión (Jon) · Pruebas del SISTEMA: API real en otro proceso, PostgreSQL y YOLO en CPU.

RV-S07 se hace por HTTP, sin dobles: el escenario S03 completo y la limpieza tras reiniciar.
RV-S01 a RV-S06 recorren la interfaz React en Chrome (tools/verify_lab6_revision.py).
"""
import os
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import text

from .test_sistema_ml import api_real, puerto_libre

ROOT = Path(__file__).resolve().parents[2]
PLANO = ROOT / "tests/fixtures/ml/01_sencillo.png"


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requiere PostgreSQL de pruebas")
def test_rv_s07_revision_http_y_reinicio(motor_postgres, carpeta_planos):
    """RF-08 a RF-11, RNF-02, RNF-04. Confirmar, reiniciar la API y consultar lo mismo."""
    puerto = puerto_libre()
    with api_real(carpeta_planos, puerto) as cliente:
        pid = cliente.post("/api/projects", data={"name": "RV-S07"},
                           files={"file": (PLANO.name, PLANO.read_bytes())}).json()["project_id"]
        ruta = f"/api/projects/{pid}"
        r = cliente.post(ruta + "/analyze").raise_for_status().json()  # YOLO real
        assert r["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
        luminaria = next(s for s in r["symbols"] if s["type"] == "luminaria")
        enchufe = next(s for s in r["symbols"] if s["type"] == "enchufe")
        v = cliente.patch(f"{ruta}/symbols/{luminaria['id']}", json={"type": "enchufe", "version": r["version"]}).json()["version"]
        v = cliente.patch(f"{ruta}/symbols/{enchufe['id']}", json={"excluded": True, "version": v}).json()["version"]
        v = cliente.post(f"{ruta}/symbols", json={"type": "interruptor", "x": 320, "y": 420, "version": v}).json()["version"]
        assert cliente.post(ruta + "/analyze").status_code == 409  # no se pierden en silencio
        confirmado = cliente.post(ruta + "/confirm", json={"version": v}).raise_for_status().json()
        assert confirmado["counts"] == {"luminaria": 1, "enchufe": 2, "interruptor": 3}
        assert list(carpeta_planos.glob("*.png")) == []

    with api_real(carpeta_planos, puerto) as cliente:  # otro proceso: lo guardado persiste
        assert cliente.get(f"/api/projects/{pid}/results").json() == confirmado
    with motor_postgres.connect() as conexion:
        items = dict(conexion.execute(text("SELECT categoria, cantidad FROM item_cubicacion")).all())
        assert items == {"luminaria": 1, "enchufe": 2, "interruptor": 3}
        assert conexion.scalar(text("SELECT ruta_temporal FROM plano WHERE id = :p"), {"p": pid}) is None


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL") or not os.getenv("LAB6_BROWSER_PYTHON"),
                    reason="Requiere PostgreSQL de pruebas y Python con Playwright")
def test_rv_s01_a_s06_navegador(motor_postgres, carpeta_planos, monkeypatch):
    """RV-S01 a RV-S06. React, FastAPI, PostgreSQL y CPU reales, en Chrome/Chromium."""
    puerto_web = os.getenv("LAB6_REVISION_WEB_PORT", "15177")
    monkeypatch.setenv("CORS_ORIGINS", f"http://127.0.0.1:{puerto_web}")
    with api_real(carpeta_planos, puerto_libre()) as cliente:
        subprocess.run([os.environ["LAB6_BROWSER_PYTHON"], str(ROOT / "tools/verify_lab6_revision.py"),
                        str(cliente.base_url).rstrip("/")], check=True, timeout=600)
