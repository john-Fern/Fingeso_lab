"""Migraciones versionadas del esquema (LAB6 · T05).

`create_all` crea las tablas que faltan, pero no agrega columnas a una tabla que ya existe.
La base lab6_local ya tiene planos y detecciones del LAB5, así que no se puede recrear:
estas migraciones agregan lo nuevo sin borrar ni reescribir filas.

Reglas:
- Cada migración tiene un identificador y queda registrada en la tabla esquema_version.
- Se ejecuta completa dentro de una transacción. Si un paso falla, PostgreSQL revierte todo
  y la base queda como estaba (se prueba en test_revision_migracion.py).
- Es idempotente: revisa qué columnas existen antes de agregarlas.
"""

from collections.abc import Callable

from sqlalchemy import Connection, Engine, inspect, text

TABLA_VERSIONES = "esquema_version"

# (tabla, columna, definición en PostgreSQL, definición en SQLite)
COLUMNAS_T05: tuple[tuple[str, str, str, str], ...] = (
    ("deteccion", "origen", "VARCHAR(10) NOT NULL DEFAULT 'AUTOMATICO'", "VARCHAR(10) NOT NULL DEFAULT 'AUTOMATICO'"),
    ("deteccion", "tipo_original", "VARCHAR(20)", "VARCHAR(20)"),
    ("deteccion", "excluida", "BOOLEAN NOT NULL DEFAULT false", "BOOLEAN NOT NULL DEFAULT 0"),
    ("cubicacion", "version", "INTEGER NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
    ("cubicacion", "fecha_revision", "TIMESTAMP WITH TIME ZONE", "DATETIME"),
)
ESTADOS_NUEVOS = ("REVISADA", "CANCELADA")


def _m001_revision(conexion: Connection) -> None:
    """Columnas y estados de la revisión (T05 a T11)."""
    postgres = conexion.dialect.name == "postgresql"
    if postgres:
        for estado in ESTADOS_NUEVOS:
            conexion.execute(text(f"ALTER TYPE estado_cubicacion ADD VALUE IF NOT EXISTS '{estado}'"))
    inspector = inspect(conexion)
    for tabla, columna, def_pg, def_sqlite in COLUMNAS_T05:
        existentes = {c["name"] for c in inspector.get_columns(tabla)}
        if columna not in existentes:
            conexion.execute(text(
                f"ALTER TABLE {tabla} ADD COLUMN {columna} {def_pg if postgres else def_sqlite}"
            ))
    # Las detecciones del LAB5 vinieron del modelo: su tipo original es el tipo actual.
    conexion.execute(text(
        "UPDATE deteccion SET tipo_original = tipo "
        "WHERE tipo_original IS NULL AND origen = 'AUTOMATICO'"
    ))


MIGRACIONES: tuple[tuple[str, Callable[[Connection], None]], ...] = (
    ("M001_revision", _m001_revision),
)


def migraciones_aplicadas(conexion: Connection) -> set[str]:
    if not inspect(conexion).has_table(TABLA_VERSIONES):
        return set()
    return set(conexion.scalars(text(f"SELECT id FROM {TABLA_VERSIONES}")))


def actualizar_esquema(motor: Engine) -> list[str]:
    """Aplica las migraciones pendientes. Devuelve los identificadores aplicados ahora."""
    aplicadas_ahora: list[str] = []
    with motor.begin() as conexion:  # una sola transacción para todas
        conexion.execute(text(
            f"CREATE TABLE IF NOT EXISTS {TABLA_VERSIONES} (id VARCHAR(40) PRIMARY KEY)"
        ))
        ya_aplicadas = migraciones_aplicadas(conexion)
        for identificador, migrar in MIGRACIONES:
            if identificador in ya_aplicadas:
                continue
            migrar(conexion)
            conexion.execute(
                text(f"INSERT INTO {TABLA_VERSIONES} (id) VALUES (:id)"), {"id": identificador}
            )
            aplicadas_ahora.append(identificador)
    return aplicadas_ahora
