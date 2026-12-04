"""count_components: cantidad de símbolos por categoría (P2-03).

Corresponde al cálculo de totales de Cubicacion en el LAB4 (RF-06).
"""

from collections.abc import Iterable, Mapping

from app.models import CATEGORIAS


def count_components(detecciones: Iterable[Mapping]) -> dict[str, int]:
    """Cuenta los símbolos de cada categoría.

    Siempre devuelve las tres claves (luminaria, enchufe e interruptor), aunque valgan 0,
    para que la tabla de resultados muestre todas las categorías.
    """
    conteo = {categoria: 0 for categoria in CATEGORIAS}
    for deteccion in detecciones:
        tipo = deteccion["type"]
        if tipo not in conteo:
            raise ValueError(f"Tipo de símbolo desconocido: {tipo!r}. Se esperaba uno de {CATEGORIAS}.")
        conteo[tipo] += 1
    return conteo
