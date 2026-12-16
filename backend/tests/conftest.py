"""Fixtures de las pruebas de carga.

Los planos se generan aquí con ezdxf para no depender del script de P3-02;
tienen el mismo contenido que acordamos para plano_conocido.dxf.
"""

import os
from pathlib import Path

import ezdxf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app import models as _modelos  # noqa: F401  (registra las tablas en Base.metadata)
from app.config import Config, obtener_config
from app.database import Base
from app.database.repositorio import RepositorioCubicaciones
from app.dependencies import obtener_repositorio
from app.main import app

# L reducido para las pruebas: 64 KiB (alcanza para plano_conocido.dxf).
L_PRUEBA = 64 * 1024


class RepositorioEnMemoria:
    """Reemplazo de RepositorioCubicaciones para probar la API sin PostgreSQL."""

    def __init__(self):
        self.planos: dict[int, dict] = {}

    def crear_plano(self, nombre: str, archivo_original: str, ruta_temporal: str) -> int:
        nuevo_id = len(self.planos) + 1
        self.planos[nuevo_id] = {
            "nombre": nombre,
            "archivo_original": archivo_original,
            "ruta_temporal": ruta_temporal,
            "estado": "PENDIENTE_ANALISIS",
        }
        return nuevo_id


@pytest.fixture
def carpeta_planos(tmp_path) -> Path:
    return tmp_path / "planos_temporales"


@pytest.fixture
def repositorio() -> RepositorioEnMemoria:
    return RepositorioEnMemoria()


@pytest.fixture
def cliente(carpeta_planos, repositorio, monkeypatch):
    monkeypatch.setenv("LAB5_LOCAL_ML", "0")  # Casos heredados de carga.
    config = Config(
        database_url="sqlite://",
        max_upload_mb=L_PRUEBA / (1024 * 1024),
        upload_dir=carpeta_planos,
        cors_origins=["http://localhost:5173"],
    )
    app.dependency_overrides[obtener_config] = lambda: config
    app.dependency_overrides[obtener_repositorio] = lambda: repositorio
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def planos(tmp_path_factory) -> dict[str, Path]:
    carpeta = tmp_path_factory.mktemp("fixtures")

    doc = ezdxf.new()
    for nombre in ("LUMINARIA", "ENCHUFE", "MUEBLE"):
        bloque = doc.blocks.new(name=nombre)
        bloque.add_circle((0, 0), radius=1)
    msp = doc.modelspace()
    msp.add_blockref("LUMINARIA", (120, 80))
    msp.add_blockref("LUMINARIA", (50, 90))
    msp.add_blockref("ENCHUFE", (60, 20))
    msp.add_blockref("MUEBLE", (10, 10))  # ruido: bloque ajeno al catálogo
    conocido = carpeta / "plano_conocido.dxf"
    doc.saveas(conocido)

    texto = conocido.read_bytes()
    corrupto = carpeta / "plano_corrupto.dxf"
    corrupto.write_bytes(texto[: len(texto) // 2])

    vacio = carpeta / "vacio.dxf"
    vacio.write_bytes(b"")

    imagen = carpeta / "imagen.png"
    imagen.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)

    return {"conocido": conocido, "corrupto": corrupto, "vacio": vacio, "imagen": imagen}


# ---------- P2: base de datos ----------
#
# Las pruebas del repositorio corren siempre sobre SQLite (un archivo temporal) y,
# si se define TEST_DATABASE_URL, también sobre PostgreSQL real mediante tools/lab6.py test.
# Usa una base de prueba: sus tablas se borran y se vuelven a crear en cada prueba.

URL_POSTGRES_PRUEBA = os.getenv("TEST_DATABASE_URL")


def destino_pruebas_seguro(destino, aplicacion):
    url = make_url(destino)
    return (url.get_backend_name() == "postgresql" and url.database == "lab6_pytest"
            and url.host in ("localhost", "127.0.0.1") and url.port == 55436
            and not url.query and make_url(aplicacion).database != url.database)


@pytest.fixture(
    params=[
        "sqlite",
        pytest.param(
            "postgres",
            marks=pytest.mark.skipif(
                not URL_POSTGRES_PRUEBA, reason="Define TEST_DATABASE_URL para probar con PostgreSQL."
            ),
        ),
    ]
)
def motor_bd(request, tmp_path):
    """Motor de SQLAlchemy con las tablas recién creadas y vacías."""
    if request.param == "sqlite":
        motor = create_engine(f"sqlite:///{tmp_path / 'prueba.db'}")
    else:
        yield from _motor_postgres()
        return
    Base.metadata.drop_all(motor)
    Base.metadata.create_all(motor)
    yield motor
    Base.metadata.drop_all(motor)
    motor.dispose()


def _motor_postgres():
    if not destino_pruebas_seguro(URL_POSTGRES_PRUEBA, obtener_config().database_url):
        pytest.fail("Base no autorizada. Solo se recrean tablas en lab6_pytest local.")
    motor = create_engine(URL_POSTGRES_PRUEBA)
    with motor.connect() as conexion:
        if conexion.scalar(text("SELECT current_database()")) != "lab6_pytest":
            pytest.fail("La conexión no corresponde a lab6_pytest.")
    Base.metadata.drop_all(motor)
    Base.metadata.create_all(motor)
    yield motor
    Base.metadata.drop_all(motor)
    motor.dispose()


@pytest.fixture
def motor_postgres():
    """Solo para el recorrido con servidor real, sin parametrización SQLite."""
    yield from _motor_postgres()


@pytest.fixture
def nuevo_repositorio(motor_bd):
    """Crea repositorios con su propia sesión, como hace la API en cada petición."""
    sesiones: list[Session] = []

    def crear() -> RepositorioCubicaciones:
        sesion = Session(motor_bd, expire_on_commit=False)
        sesiones.append(sesion)
        return RepositorioCubicaciones(sesion)

    yield crear
    for sesion in sesiones:
        sesion.close()


@pytest.fixture
def cliente_bd(carpeta_planos, motor_bd, monkeypatch):
    """Cliente de la API con RepositorioCubicaciones real (una sesión por petición)."""
    monkeypatch.setenv("LAB5_LOCAL_ML", "0")  # Carga DXF de los casos P2.
    config = Config(
        database_url="no-se-usa",
        max_upload_mb=L_PRUEBA / (1024 * 1024),
        upload_dir=carpeta_planos,
        cors_origins=["http://localhost:5173"],
    )

    def repositorio_por_peticion():
        with Session(motor_bd, expire_on_commit=False) as sesion:
            yield RepositorioCubicaciones(sesion)

    app.dependency_overrides[obtener_config] = lambda: config
    app.dependency_overrides[obtener_repositorio] = repositorio_por_peticion
    yield TestClient(app)
    app.dependency_overrides.clear()
