"""Persistencia en PostgreSQL (P2-01).

- `conexion`: motor de SQLAlchemy, sesiones y creación de tablas con create_all.
- `repositorio`: RepositorioCubicaciones, el único componente que escribe SQL (patrón Repository del LAB4).
"""

from app.database.conexion import Base, abrir_sesion, crear_tablas, obtener_engine

__all__ = ["Base", "abrir_sesion", "crear_tablas", "obtener_engine"]
