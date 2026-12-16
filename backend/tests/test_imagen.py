"""T03 · RF-03 y RNF-02. Lectura de la imagen asociada al proyecto."""
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image


@pytest.mark.parametrize("formato,extension", [("PNG", "png"), ("JPEG", "jpg")])
def test_imagen_original_antes_y_despues(cliente_bd, monkeypatch, formato, extension):
    monkeypatch.setenv("LAB5_LOCAL_ML", "1")
    datos = BytesIO()
    Image.new("RGB", (100, 60), "white").save(datos, formato)
    carga = cliente_bd.post("/api/projects", data={"name": "Plano"},
                            files={"file": (f"casa.{extension}", datos.getvalue())})
    assert carga.status_code == 201
    ruta = f"/api/projects/{carga.json()['project_id']}"
    for analizar in (False, True):
        if analizar:
            assert cliente_bd.post(ruta + "/analyze").status_code == 200
        respuesta = cliente_bd.get(ruta + "/image")
        assert respuesta.status_code == 200
        assert respuesta.headers["content-type"] == "image/" + formato.lower()
        assert respuesta.content == datos.getvalue()
        assert "content-disposition" not in respuesta.headers
        assert "no-store" in respuesta.headers["cache-control"]


def test_imagen_no_disponible(cliente_bd, nuevo_repositorio, carpeta_planos):
    repo = nuevo_repositorio()
    carpeta_planos.mkdir()
    externa = carpeta_planos.parent / "privada.png"
    Image.new("RGB", (10, 10)).save(externa)
    corrupta = carpeta_planos / "corrupta.png"
    corrupta.write_bytes(b"sin contenido valido")
    for archivo in (externa, carpeta_planos / "ausente.jpg", corrupta):
        proyecto = repo.crear_plano("Ejemplo", archivo.name, str(archivo))
        r = cliente_bd.get(f"/api/projects/{proyecto}/image")
        assert r.status_code == 404
        assert archivo.name not in r.text and str(carpeta_planos) not in r.text
    sin_copia = repo.crear_plano("Sin copia", "ausente.png", None)
    assert cliente_bd.get(f"/api/projects/{sin_copia}/image").status_code == 404
    assert cliente_bd.get("/api/projects/999/image").status_code == 404
    for valor in ("abc", "0", "-1", "2147483648"):
        assert cliente_bd.get(f"/api/projects/{valor}/image").status_code == 422
