from fastapi.testclient import TestClient

from app.main import app


def test_health_responde_ok():
    respuesta = TestClient(app).get("/api/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}


def test_cors_permite_el_frontend():
    respuesta = TestClient(app).options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert respuesta.headers.get("access-control-allow-origin") == "http://localhost:5173"
