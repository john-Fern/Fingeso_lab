"""P1-06 · Pruebas de la funcionalidad Cargar (RF-01 a RF-03).

PP = particiones y límites del archivo (ServicioPlanos).
PA = pruebas de la API (POST /api/projects).
Los IDs coinciden con los casos de docs/lab5/casos-carga.md.
"""

import pytest

from app.services.servicio_planos import (
    ArchivoDemasiadoGrande,
    ArchivoIlegible,
    ArchivoVacio,
    FormatoNoSoportado,
    ServicioPlanos,
    validar_tamano,
)
from tests.conftest import L_PRUEBA

L = 10 * 1024 * 1024  # 10 MiB, el valor real de MAX_UPLOAD_MB


# ---------- PP: particiones y límites ----------


def test_pp01_cero_bytes_es_archivo_vacio():
    with pytest.raises(ArchivoVacio):
        validar_tamano(0, L)


def test_pp02_un_byte_pasa_el_control_de_tamano():
    validar_tamano(1, L)


def test_pp03_l_bytes_pasa_el_control_de_tamano():
    validar_tamano(L, L)


def test_pp04_l_mas_uno_es_demasiado_grande():
    with pytest.raises(ArchivoDemasiadoGrande):
        validar_tamano(L + 1, L)


def test_pp05_plano_conocido_es_aceptado(planos, carpeta_planos):
    plano = ServicioPlanos(carpeta_planos).recibir_plano(
        "plano_conocido.dxf", planos["conocido"].read_bytes(), L
    )
    assert plano.ruta_temporal.exists()
    assert plano.ruta_temporal.parent == carpeta_planos
    assert plano.ruta_temporal.name != "plano_conocido.dxf"  # nombre UUID
    assert plano.nombre_original == "plano_conocido.dxf"


def test_pp06_png_no_es_formato_admitido(planos, carpeta_planos):
    with pytest.raises(FormatoNoSoportado):
        ServicioPlanos(carpeta_planos).recibir_plano("imagen.png", planos["imagen"].read_bytes(), L)


def test_pp07_dxf_corrupto_es_ilegible_y_no_deja_archivo(planos, carpeta_planos):
    with pytest.raises(ArchivoIlegible):
        ServicioPlanos(carpeta_planos).recibir_plano(
            "plano_corrupto.dxf", planos["corrupto"].read_bytes(), L
        )
    assert list(carpeta_planos.iterdir()) == []


def test_pp08_el_orden_de_validacion_revisa_vacio_antes_que_extension(carpeta_planos):
    with pytest.raises(ArchivoVacio):
        ServicioPlanos(carpeta_planos).recibir_plano("imagen.png", b"", L)


def test_pp09_la_extension_no_distingue_mayusculas(planos, carpeta_planos):
    plano = ServicioPlanos(carpeta_planos).recibir_plano(
        "PLANO.DXF", planos["conocido"].read_bytes(), L
    )
    assert plano.ruta_temporal.suffix == ".dxf"


# ---------- PA: API POST /api/projects ----------


def subir(cliente, nombre_archivo, contenido, nombre="Casa Lote 12"):
    return cliente.post(
        "/api/projects",
        data={"name": nombre},
        files={"file": (nombre_archivo, contenido, "application/octet-stream")},
    )


def test_pa01_crear_proyecto_responde_201(cliente, planos, repositorio, carpeta_planos):
    respuesta = subir(cliente, "plano_conocido.dxf", planos["conocido"].read_bytes())

    assert respuesta.status_code == 201
    assert respuesta.json() == {"project_id": 1, "status": "uploaded"}
    guardado = repositorio.planos[1]
    assert guardado["nombre"] == "Casa Lote 12"
    assert guardado["archivo_original"] == "plano_conocido.dxf"
    assert guardado["estado"] == "PENDIENTE_ANALISIS"
    assert len(list(carpeta_planos.iterdir())) == 1


def test_pa02_png_responde_422(cliente, planos):
    respuesta = subir(cliente, "imagen.png", planos["imagen"].read_bytes())
    assert respuesta.status_code == 422
    assert "DXF" in respuesta.json()["detail"]


def test_pa03_archivo_vacio_responde_422(cliente, planos):
    respuesta = subir(cliente, "vacio.dxf", planos["vacio"].read_bytes())
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "El archivo está vacío."}


def test_pa04_archivo_mayor_que_l_responde_413(cliente, repositorio):
    respuesta = subir(cliente, "grande.dxf", b"0" * (L_PRUEBA + 1))
    assert respuesta.status_code == 413
    assert isinstance(respuesta.json()["detail"], str)
    assert repositorio.planos == {}


def test_pa05_archivo_de_l_bytes_pasa_el_tamano(cliente):
    # Exactamente L bytes pasa el control de tamaño; luego falla la legibilidad (422, no 413).
    respuesta = subir(cliente, "limite.dxf", b"0" * L_PRUEBA)
    assert respuesta.status_code == 422


def test_pa06_dxf_corrupto_responde_422_y_no_registra(cliente, planos, repositorio, carpeta_planos):
    respuesta = subir(cliente, "plano_corrupto.dxf", planos["corrupto"].read_bytes())
    assert respuesta.status_code == 422
    assert repositorio.planos == {}
    assert not carpeta_planos.exists() or list(carpeta_planos.iterdir()) == []


def test_pa07_nombre_vacio_responde_422(cliente, planos):
    respuesta = subir(cliente, "plano_conocido.dxf", planos["conocido"].read_bytes(), nombre="   ")
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "Ingresa un nombre para el proyecto."}
