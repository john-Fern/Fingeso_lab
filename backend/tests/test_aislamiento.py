"""T00 · RNF-02. Validar destinos sin abrir conexiones ni ejecutar DDL."""
import pytest

from .conftest import destino_pruebas_seguro


@pytest.mark.parametrize("destino", [
    "postgresql://localhost:55436/aplicacion",
    "postgresql://otro:55436/lab6_pytest",
    "postgresql://localhost:5432/lab6_pytest",
    "postgresql://localhost:55436/lab6_pytest?dbname=otra",
])
def test_rechaza_destinos_ajenos(destino):
    assert not destino_pruebas_seguro(destino, "sqlite://")


def test_rechaza_base_compartida_y_acepta_aislada():
    pruebas = "postgresql://localhost:55436/lab6_pytest"
    assert not destino_pruebas_seguro(pruebas, pruebas)
    assert destino_pruebas_seguro(pruebas, "postgresql://localhost:55436/aplicacion")
