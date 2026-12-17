"""P2-04 · Pruebas de GET /api/projects/{id}/results con el repositorio real.

Flujo completo por la API: cargar → analizar → consultar. El detector se reemplaza por
las predicciones reales del modelo guardadas en docs/p3-02/results (P3-02), para probar
la persistencia y el contrato sin cargar YOLO. Los IDs coinciden con PA-26 a PA-32 de
docs/lab5/plan-pruebas.md.
"""

import json
from pathlib import Path

import pytest

from p3_detector_ml import PlanoIlegibleError

RAIZ = Path(__file__).resolve().parents[2]
PREDICCIONES = RAIZ / "docs/p3-02/results"


def predicciones(caso: str) -> list[dict]:
    return json.loads((PREDICCIONES / f"{caso}.contract.json").read_text(encoding="utf-8"))


@pytest.fixture
def detector(monkeypatch):
    """Elige qué devuelve detect() en el router de análisis."""
    estado = {"salida": predicciones("01_sencillo"), "error": None}

    def detect_guardado(_ruta):
        if estado["error"] is not None:
            raise estado["error"]
        return [dict(d) for d in estado["salida"]]

    monkeypatch.setattr("app.routers.analisis.detect", detect_guardado)
    return estado


def cargar(cliente, planos) -> int:
    respuesta = cliente.post(
        "/api/projects",
        data={"name": "Casa Lote 12"},
        files={"file": ("plano_conocido.dxf", planos["conocido"].read_bytes(), "application/dxf")},
    )
    assert respuesta.status_code == 201
    return respuesta.json()["project_id"]


def test_pa26_proyecto_inexistente_es_404(cliente_bd):
    respuesta = cliente_bd.get("/api/projects/999/results")
    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "El proyecto no existe."


def test_pa27_sin_analizar_es_409(cliente_bd, planos):
    project_id = cargar(cliente_bd, planos)
    respuesta = cliente_bd.get(f"/api/projects/{project_id}/results")
    assert respuesta.status_code == 409
    assert "aún no se ha analizado" in respuesta.json()["detail"]


def test_pa28_consulta_igual_al_analisis(cliente_bd, planos, detector):
    project_id = cargar(cliente_bd, planos)
    analisis = cliente_bd.post(f"/api/projects/{project_id}/analyze")
    assert analisis.status_code == 200

    consulta = cliente_bd.get(f"/api/projects/{project_id}/results")
    assert consulta.status_code == 200
    assert consulta.json() == analisis.json()  # lo que se muestra y lo que se guarda no difieren

    datos = consulta.json()
    assert datos["status"] == "analyzed"
    assert datos["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
    assert datos["total"] == 6
    assert len({s["id"] for s in datos["symbols"]}) == 6


def test_pa29_plano_sin_coincidencias_es_200_vacio(cliente_bd, planos, detector):
    detector["salida"] = predicciones("04_sin_componentes")
    assert detector["salida"] == []
    project_id = cargar(cliente_bd, planos)
    assert cliente_bd.post(f"/api/projects/{project_id}/analyze").status_code == 200

    respuesta = cliente_bd.get(f"/api/projects/{project_id}/results")
    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "project_id": project_id,
        "status": "analyzed",
        "symbols": [],
        "counts": {"luminaria": 0, "enchufe": 0, "interruptor": 0},
        "total": 0,
        "version": 2,  # LAB6 · T05: crear = 1, analizar = 2
        "reviewed_at": None,
        "corrections": 0,
    }


def test_pa30_analisis_fallido_es_409_con_motivo(cliente_bd, planos, detector, nuevo_repositorio):
    project_id = cargar(cliente_bd, planos)
    assert cliente_bd.post(f"/api/projects/{project_id}/analyze").status_code == 200
    detector["error"] = PlanoIlegibleError("No se pudo decodificar la imagen.")
    assert cliente_bd.post(f"/api/projects/{project_id}/analyze").status_code == 422

    respuesta = cliente_bd.get(f"/api/projects/{project_id}/results")
    assert respuesta.status_code == 409
    assert respuesta.json()["detail"] == "El último análisis falló: No se pudo decodificar la imagen."
    guardado = nuevo_repositorio().buscar_cubicacion(project_id)
    assert guardado["estado"] == "FALLIDA"
    assert nuevo_repositorio().listar_detecciones(project_id) == []  # sin resultados viejos


def test_pa31_reanalizar_no_duplica(cliente_bd, planos, detector):
    project_id = cargar(cliente_bd, planos)
    primero = cliente_bd.post(f"/api/projects/{project_id}/analyze").json()
    segundo = cliente_bd.post(f"/api/projects/{project_id}/analyze").json()

    consulta = cliente_bd.get(f"/api/projects/{project_id}/results").json()
    assert consulta == segundo
    assert consulta["counts"] == primero["counts"]
    assert len(consulta["symbols"]) == 6


def test_pa32_resultados_sobreviven_a_un_reinicio(cliente_bd, planos, detector, motor_bd):
    """CP-11 por la API: tras cerrar todas las conexiones, la consulta devuelve lo mismo."""
    project_id = cargar(cliente_bd, planos)
    antes = cliente_bd.post(f"/api/projects/{project_id}/analyze").json()
    motor_bd.dispose()
    despues = cliente_bd.get(f"/api/projects/{project_id}/results")
    assert despues.status_code == 200
    assert despues.json() == antes
