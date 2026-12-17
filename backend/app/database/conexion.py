"""Conexión a PostgreSQL con SQLAlchemy 2.0 (P2-01).

Las tablas se crean al iniciar la API con `create_all`. Alembic (migraciones) queda fuera
de esta entrega por tiempo; está anotado en backend/README.md. Si un modelo cambia,
se requiere una migración que preserve los datos existentes.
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
    """Crea las tablas que falten y aplica las migraciones pendientes (LAB6 · T05).

    No borra tablas ni filas: las columnas nuevas se agregan con migraciones versionadas.
    """
    import app.models  # noqa: F401  (registra las tablas en Base.metadata)
    from app.database.migraciones import actualizar_esquema

    with _candado:
        motor = obtener_engine(database_url)
        Base.metadata.create_all(motor)
        actualizar_esquema(motor)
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
