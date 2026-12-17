"""Acceso al catálogo de componentes en PostgreSQL (LAB4: «acceso al catálogo»). LAB6 · T15.

Comparte la sesión de RepositorioCubicaciones (RepositorioCubicaciones.catalogo()), así una
petición usa una sola conexión y el análisis lee el catálogo dentro de su misma transacción.
Las reglas (al menos una categoría habilitada, solo claves conocidas) están en ServicioCatalogo.
"""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CATEGORIAS, NOMBRES_CATEGORIA, Categoria


class RepositorioCatalogo:
    def __init__(self, sesion: Session, *, en_transaccion=lambda: False):
        self._sesion = sesion
        self._en_transaccion = en_transaccion

    def estado(self) -> dict[str, bool]:
        """{clave: habilitada} de las tres categorías. Si una no tiene fila, se considera habilitada."""
        guardadas = {c.clave: bool(c.habilitada) for c in self._sesion.scalars(select(Categoria))}
        return {clave: guardadas.get(clave, True) for clave in CATEGORIAS}

    def guardar(self, habilitadas: Iterable[str]) -> None:
        """Guarda la selección completa: las tres filas quedan escritas (habilitada o no)."""
        elegidas = set(habilitadas)
        for clave in CATEGORIAS:
            self._sesion.merge(Categoria(clave=clave, nombre=NOMBRES_CATEGORIA[clave],
                                         habilitada=clave in elegidas))
        if self._en_transaccion():
            self._sesion.flush()
            return
        try:
            self._sesion.commit()
        except BaseException:
            self._sesion.rollback()
            raise


class CatalogoMemoria:
    """Mismo contrato, en memoria: lo usan la demo sin base de datos y las pruebas unitarias."""

    def __init__(self):
        self._estado = {clave: True for clave in CATEGORIAS}

    def estado(self) -> dict[str, bool]:
        return dict(self._estado)

    def guardar(self, habilitadas: Iterable[str]) -> None:
        elegidas = set(habilitadas)
        self._estado = {clave: clave in elegidas for clave in CATEGORIAS}
