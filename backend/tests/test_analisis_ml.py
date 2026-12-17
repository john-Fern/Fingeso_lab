"""Integración real CPU: no se sustituyen predicciones por datos simulados."""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Config, obtener_config
from app.dependencies import obtener_repositorio
from app.local_demo import RepositorioMemoria
from app.main import crear_app
from p3_detector_ml import DetectorML
from p3_detector_ml import detector as motor

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures/ml"


@pytest.fixture
def demo(monkeypatch, tmp_path):
    monkeypatch.setenv("LAB5_LOCAL_ML", "1")
    repo = RepositorioMemoria()
    monkeypatch.setattr("app.local_demo.repositorio_demo", lambda: repo)
    app = crear_app()
    config = Config("unused", 1, tmp_path / "uploads", ["http://localhost:5173"])
    app.dependency_overrides[obtener_config] = lambda: config
    app.dependency_overrides[obtener_repositorio] = lambda: repo
    torch.set_num_threads(4)
    with TestClient(app) as client:
        yield client, repo, config


def upload(client, name="01_sencillo.png", data=None):
    if data is None:
        data = (FIXTURES / name).read_bytes()
    return client.post("/api/projects", data={"name": "Integración ML"},
                       files={"file": (name, data, "application/octet-stream")})


@pytest.mark.parametrize("case", [
    "01_sencillo", "02_intermedio", "03_muchos_componentes",
    "04_sin_componentes", "05_distractores",
])
def test_cpu_matches_saved_predictions_and_contract(demo, case):
    client, repo, _ = demo
    created = upload(client, case + ".png")
    assert created.status_code == 201
    project_id = created.json()["project_id"]
    # P2-04: antes de analizar no hay resultados que consultar (409).
    assert client.get(f"/api/projects/{project_id}/results").status_code == 409
    response = client.post(f"/api/projects/{project_id}/analyze")
    assert response.status_code == 200
    result = response.json()
    expected = json.loads((ROOT / f"docs/p3-02/results/{case}.contract.json").read_text())
    # LAB6 · T05 (D07): claves de LAB5 más version, reviewed_at y corrections.
    assert set(result) == {"project_id", "status", "symbols", "counts", "total",
                           "version", "reviewed_at", "corrections"}
    assert result["corrections"] == 0 and result["reviewed_at"] is None
    assert result["status"] == "analyzed"
    assert result["total"] == len(expected) == sum(result["counts"].values())
    assert set(result["counts"]) == {"luminaria", "enchufe", "interruptor"}
    for actual, reference in zip(result["symbols"], expected, strict=True):
        assert set(actual) == {"id", "type", "x", "y", "origin", "excluded", "original_type"}
        assert actual["origin"] == "auto" and actual["excluded"] is False
        assert actual["original_type"] == actual["type"]
        assert actual["type"] == reference["type"]
        assert actual["x"] == pytest.approx(reference["x"], abs=.001)
        assert actual["y"] == pytest.approx(reference["y"], abs=.001)
    assert client.get(f"/api/projects/{project_id}/results").json() == result
    assert repo.buscar_cubicacion(project_id)["estado"] == "PENDIENTE_REVISION"


def test_reanalysis_replaces_and_reuses_model(demo):
    client, _, _ = demo
    project_id = upload(client).json()["project_id"]
    first = client.post(f"/api/projects/{project_id}/analyze").json()
    model = motor.get_detector()._model
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: client.post(f"/api/projects/{project_id}/analyze"), range(2)))
    assert all(r.status_code == 200 and r.json()["total"] == 6 for r in responses)
    final = client.get(f"/api/projects/{project_id}/results").json()
    assert final["counts"] == first["counts"]
    assert len(final["symbols"]) == 6
    assert len({s["id"] for s in final["symbols"]}) == 6
    assert motor.get_detector()._model is model


def test_jpeg_is_decoded_and_analyzed_by_real_model(demo):
    client, repo, _ = demo
    data = io.BytesIO()
    with Image.open(FIXTURES / "01_sencillo.png") as image:
        image.save(data, format="JPEG", quality=95)
    created = upload(client, "PLANO.JPG", data.getvalue())
    assert created.status_code == 201
    project_id = created.json()["project_id"]
    result = client.post(f"/api/projects/{project_id}/analyze")
    assert result.status_code == 200
    reference = motor.detect(repo.buscar_cubicacion(project_id)["ruta_temporal"])
    assert [{k: s[k] for k in ("type", "x", "y")} for s in result.json()["symbols"]] == reference


def test_missing_project_is_404(demo):
    client, _, _ = demo
    assert client.post("/api/projects/999/analyze").status_code == 404
    assert client.get("/api/projects/999/results").status_code == 404


@pytest.mark.parametrize("name,data,status", [
    ("bad.png", b"invalid image", 422),
    ("empty.jpg", b"", 422),
    ("plan.dxf", b"not an image", 422),
    ("plan.pdf", b"%PDF", 422),
    ("huge.png", b"x" * (1024 * 1024 + 1), 413),
])
def test_invalid_upload_leaves_no_project_or_file(demo, name, data, status):
    client, repo, config = demo
    assert upload(client, name, data).status_code == status
    assert repo.buscar_cubicacion(1) is None
    assert not config.upload_dir.exists() or not list(config.upload_dir.iterdir())


def test_content_extension_mismatch_rejected(demo):
    client, _, _ = demo
    assert upload(client, "fake.jpg", (FIXTURES / "01_sencillo.png").read_bytes()).status_code == 422


def test_corrupt_after_upload_marks_failed_and_clears_stale_result(demo):
    client, repo, _ = demo
    project_id = upload(client).json()["project_id"]
    assert client.post(f"/api/projects/{project_id}/analyze").status_code == 200
    Path(repo.buscar_cubicacion(project_id)["ruta_temporal"]).write_bytes(b"corrupt")
    result = client.post(f"/api/projects/{project_id}/analyze")
    assert result.status_code == 422
    stored = repo.buscar_cubicacion(project_id)
    assert stored["estado"] == "FALLIDA" and stored["motivo"]
    # P2-04: tras un análisis fallido, la consulta responde 409 con el motivo, sin resultados viejos.
    fallido = client.get(f"/api/projects/{project_id}/results")
    assert fallido.status_code == 409 and stored["motivo"] in fallido.json()["detail"]


def test_missing_weights_is_server_error_not_invalid_upload(demo, monkeypatch, tmp_path):
    client, repo, _ = demo
    project_id = upload(client).json()["project_id"]
    monkeypatch.setattr(motor, "_default_detector", DetectorML(tmp_path / "missing.pt"))
    assert client.post(f"/api/projects/{project_id}/analyze").status_code == 503
    assert repo.buscar_cubicacion(project_id)["estado"] == "FALLIDA"


def test_demo_is_opt_in(monkeypatch):
    """P2-01: sin REPOSITORIO=memoria se usa PostgreSQL; si no responde, 503 (nunca la memoria de la demo)."""
    monkeypatch.delenv("LAB5_LOCAL_ML", raising=False)
    monkeypatch.delenv("REPOSITORIO", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://fiso:fiso@127.0.0.1:1/fiso")
    obtener_config.cache_clear()
    try:
        app = crear_app()
        with TestClient(app) as client:
            assert client.get("/api/projects/1/results").status_code == 503
            assert client.post("/api/projects/1/analyze").status_code == 503
    finally:
        obtener_config.cache_clear()
