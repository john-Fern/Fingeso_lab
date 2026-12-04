"""Conexión a PostgreSQL con SQLAlchemy 2.0 (P2-01).

Las tablas se crean al iniciar la API con `create_all`. Alembic (migraciones) queda fuera
de esta entrega por tiempo; está anotado en backend/README.md. Si un modelo cambia,
hay que borrar el volumen de datos_postgres o ajustar la tabla a mano.
"""

from functools import lru_cache
from threading import Lock

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    """Base de los modelos de app/models."""


@lru_cache
def obtener_engine(database_url: str) -> Engine:
    """Un motor (con su pool de conexiones) por URL, compartido por todas las peticiones."""
    if database_url.startswith("sqlite"):
        # SQLite solo se usa en pruebas; en memoria necesita una única conexión compartida.
        opciones: dict = {"connect_args": {"check_same_thread": False}}
        if database_url in ("sqlite://", "sqlite:///:memory:"):
            opciones["poolclass"] = StaticPool
        return create_engine(database_url, **opciones)
    return create_engine(database_url, pool_pre_ping=True, connect_args={"connect_timeout": 5})


_tablas_creadas: set[str] = set()
_candado = Lock()


def crear_tablas(database_url: str) -> None:
    """Crea las tablas que falten. No borra ni modifica tablas existentes."""
    import app.models  # noqa: F401  (registra plano, cubicacion y deteccion en Base.metadata)

    with _candado:
        Base.metadata.create_all(obtener_engine(database_url))
        _tablas_creadas.add(database_url)


def abrir_sesion(database_url: str) -> Session:
    """Abre una sesión lista para usar; falla aquí, y no a mitad de una petición, si la base no responde."""
    if database_url not in _tablas_creadas:
        crear_tablas(database_url)
    sesion = Session(obtener_engine(database_url), expire_on_commit=False)
    try:
        sesion.connection()
    except Exception:
        sesion.close()
        raise
    return sesion
