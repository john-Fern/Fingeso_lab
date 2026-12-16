"""T01 · CP-01/11/12/15/16. HTTP, PostgreSQL de pruebas y YOLO real en CPU."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import io
import json
from multiprocessing import get_context
import os
from pathlib import Path
import socket
import subprocess
import time

import httpx
from PIL import Image
import pytest
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]


def _servir(puerto, carpeta):
    os.environ.update(DATABASE_URL=os.environ["TEST_DATABASE_URL"], LAB5_LOCAL_ML="1",
                      REPOSITORIO="postgres", UPLOAD_DIR=str(carpeta))
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=puerto, log_level="warning")


@contextmanager
def api_real(carpeta, puerto):
    proceso = get_context("spawn").Process(target=_servir, args=(puerto, carpeta))
    proceso.start()
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{puerto}", timeout=120, trust_env=False) as cliente:
            for _ in range(120):
                if not proceso.is_alive():
                    pytest.fail("FastAPI terminó antes de iniciar")
                try:
                    if cliente.get("/api/health", timeout=1).is_success:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(.25)
            else:
                pytest.fail("FastAPI no respondió")
            yield cliente
    finally:
        proceso.terminate()
        proceso.join(timeout=10)


def comprobar_limites(cliente, png):
    """RF-01/02. CP-02/03 con el límite de producción y sin dobles."""
    limite = 10 * 1024 * 1024
    casos = [("vacio.png", b""), ("uno.png", b"x"), ("roto.png", b"test"),
             ("plano.pdf", b"%PDF"), ("plano.dxf", b"0\nEOF"), ("falso.jpg", png)]
    for nombre, contenido in casos:
        respuesta = cliente.post("/api/projects", data={"name": "Inválido"}, files={"file": (nombre, contenido)})
        assert respuesta.status_code == 422, nombre
    for n in [limite - 1, limite, limite + 1]:
        archivo = ("limite.png", png.ljust(n, b"\0"))
        respuesta = cliente.post("/api/projects", data={"name": "Límite"}, files={"file": archivo})
        assert respuesta.status_code == (201 if n <= limite else 413)
    assert cliente.get("/api/projects/2147483647/results").status_code == 404
    assert cliente.post("/api/projects/2147483647/analyze").status_code == 404


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requiere PostgreSQL de pruebas")
def test_limites_http(motor_postgres, carpeta_planos):
    """RF-01/02/04/07. Tamaño real, rechazo, proyecto ausente y recuperación JPEG."""
    original = ROOT / "tests/fixtures/ml/01_sencillo.png"
    with api_real(carpeta_planos, puerto_libre()) as cliente:
        comprobar_limites(cliente, original.read_bytes())
        datos = io.BytesIO()
        with Image.open(original) as imagen:
            imagen.convert("RGB").save(datos, "JPEG", quality=95)
        carga = cliente.post("/api/projects", data={"name": "JPEG"},
                             files={"file": ("plano.jpg", datos.getvalue())})
        ruta = f"/api/projects/{carga.raise_for_status().json()['project_id']}"
        resultado = cliente.post(ruta + "/analyze").raise_for_status().json()
        assert resultado["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
        assert cliente.get(ruta + "/results").json() == resultado
        assert cliente.get(ruta + "/image").content == datos.getvalue()


def puerto_libre():
    with socket.socket() as reserva:
        reserva.bind(("127.0.0.1", 0))
        return reserva.getsockname()[1]


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requiere PostgreSQL de pruebas")
def test_sistema_cpu_postgres(motor_postgres, carpeta_planos):
    """RF-01/04/05/06/07, RNF-01/02. Sin dobles ni datos de la aplicación."""
    unused_tcp_port = puerto_libre()
    original = ROOT / "tests/fixtures/ml/01_sencillo.png"
    huella = hashlib.sha256(original.read_bytes()).digest()
    with api_real(carpeta_planos, unused_tcp_port) as cliente:
        carga = cliente.post("/api/projects", data={"name": "Prueba CPU"},
                             files={"file": (original.name, original.read_bytes())})
        assert carga.status_code == 201
        proyecto = carga.json()["project_id"]
        ruta = f"/api/projects/{proyecto}"
        assert cliente.get(ruta + "/results").status_code == 409
        resultado = cliente.post(ruta + "/analyze").raise_for_status().json()
        assert resultado["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
        assert len(resultado["symbols"]) == resultado["total"] == 6
        copia = next(carpeta_planos.glob("*.png"))
        assert hashlib.sha256(copia.read_bytes()).digest() == huella

    with api_real(carpeta_planos, unused_tcp_port) as cliente:
        assert cliente.get(ruta + "/image").content == original.read_bytes()
        assert cliente.get(ruta + "/results").json() == resultado
        with ThreadPoolExecutor(2) as pool:
            respuestas = list(pool.map(lambda _: cliente.post(ruta + "/analyze"), range(2)))
        assert all(r.status_code == 200 and r.json()["total"] == 6 for r in respuestas)
        actual = cliente.get(ruta + "/results").json()
        assert actual["counts"] == resultado["counts"]
        with motor_postgres.connect() as conexion:
            assert conexion.scalar(text("SELECT count(*) FROM deteccion")) == 6
        assert hashlib.sha256(original.read_bytes()).digest() == huella

        png = io.BytesIO()
        with Image.open(original) as imagen:
            lienzo = Image.new("RGB", (1920, 1080), "white")
            lienzo.paste(imagen, (200, 200))
            lienzo.save(png, "PNG")
        carga = cliente.post("/api/projects", data={"name": "CP-15"},
                             files={"file": ("1920.png", png.getvalue())})
        tiempos = []
        for _ in range(3):
            inicio = time.perf_counter()
            cliente.post(f"/api/projects/{carga.json()['project_id']}/analyze").raise_for_status()
            tiempos.append(round(time.perf_counter() - inicio, 4))
        (ROOT / ".runtime").mkdir(exist_ok=True)
        (ROOT / ".runtime/cp15.json").write_text(json.dumps(tiempos))
        print("CP-15 (s)", tiempos)
        assert max(tiempos) <= 120


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL") or not os.getenv("LAB6_BROWSER_PYTHON"),
                    reason="Requiere PostgreSQL de pruebas y Python con Playwright")
def test_visor(motor_postgres, carpeta_planos, monkeypatch):
    """PF-06 y CP-04. RNF-03, RF-01/03/04/05/06/07. React, FastAPI y CPU reales."""
    monkeypatch.setenv("CORS_ORIGINS", "http://127.0.0.1:15176")
    with api_real(carpeta_planos, puerto_libre()) as cliente:
        subprocess.run([os.environ["LAB6_BROWSER_PYTHON"], str(ROOT / "tools/verify_lab6_browser.py"),
                        str(cliente.base_url).rstrip("/")], check=True, timeout=240)
