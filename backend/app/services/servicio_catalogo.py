"""ServicioCatalogo (LAB4, capa de aplicación): consulta y modifica el catálogo. LAB6 · T15 (Boris).

RF-13 «Configurar tipos de componentes». CatalogoComponentes del LAB3 agrupa las Categoria;
su regla principal es que al menos una quede habilitada, porque un análisis sin categorías
no tiene sentido.

El catálogo solo afecta a los análisis siguientes: el router de análisis filtra con
`filtrar_habilitadas` lo que entrega el detector antes de guardarlo. Las cubicaciones
confirmadas no cambian (sus cantidades están en item_cubicacion) y se reexportan igual.
Deshabilitar una categoría no enseña nada al modelo ni le quita clases: solo decide qué
detecciones se registran.
"""

from collections.abc import Iterable, Mapping, Sequence
from typing import Protocol

from app.models import CATEGORIAS, NOMBRES_CATEGORIA


class CatalogoInvalido(ValueError):
    """La selección no cumple las reglas del catálogo (la API responde 422)."""


class RepositorioCatalogoPuerto(Protocol):
    def estado(self) -> dict[str, bool]: ...
    def guardar(self, habilitadas: Iterable[str]) -> None: ...


def validar_seleccion(claves: object) -> tuple[str, ...]:
    """Partición válida: una lista no vacía con claves del catálogo. Repetir una clave no es error.

    Devuelve las claves sin repetir, en el orden del catálogo (luminaria, enchufe, interruptor).
    """
    if not isinstance(claves, (list, tuple)):
        raise CatalogoInvalido("enabled debe ser una lista de categorías.")
    desconocidas = [c for c in claves if not isinstance(c, str) or c not in CATEGORIAS]
    if desconocidas:
        raise CatalogoInvalido(
            f"Categoría desconocida: {desconocidas[0]!r}. Usa luminaria, enchufe o interruptor."
        )
    elegidas = tuple(c for c in CATEGORIAS if c in claves)
    if not elegidas:
        raise CatalogoInvalido("Habilita al menos una categoría para poder analizar planos.")
    return elegidas


def filtrar_habilitadas(detecciones: Sequence[Mapping], habilitadas: Iterable[str]) -> list[Mapping]:
    """Deja solo las detecciones de categorías habilitadas, sin cambiar su orden ni sus datos."""
    permitidas = set(habilitadas)
    return [d for d in detecciones if d.get("type") in permitidas]


class ServicioCatalogo:
    def __init__(self, repositorio: RepositorioCatalogoPuerto):
        self.repositorio = repositorio

    def consultar(self) -> dict:
        """Respuesta de GET /api/catalog: las tres categorías con su estado, en orden fijo."""
        estado = self.repositorio.estado()
        return {
            "categories": [
                {"key": clave, "name": NOMBRES_CATEGORIA[clave], "enabled": estado[clave]}
                for clave in CATEGORIAS
            ],
            "enabled": [clave for clave in CATEGORIAS if estado[clave]],
        }

    def actualizar(self, claves: object) -> dict:
        self.repositorio.guardar(validar_seleccion(claves))
        return self.consultar()

    def habilitadas(self) -> tuple[str, ...]:
        estado = self.repositorio.estado()
        return tuple(clave for clave in CATEGORIAS if estado[clave])
