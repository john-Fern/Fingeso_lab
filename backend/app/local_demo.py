"""Repositorio en memoria SOLO para probar sin PostgreSQL (REPOSITORIO=memoria).

El repositorio definitivo es RepositorioCubicaciones (P2-01) y la consulta de
resultados es GET /results de routers/resultados.py (P2-04). Este adaptador se
conserva para las pruebas del análisis y para una demo sin base de datos.
Los símbolos siempre provienen del detector real, nunca de datos de ejemplo.
"""
from copy import deepcopy
from functools import lru_cache
from threading import RLock

from p3_detector_ml.classifier import CATEGORIES


class RepositorioMemoria:
    def __init__(self):
        self._planos = {}
        self._lock = RLock()
        self._siguiente_plano = 1
        self._siguiente_simbolo = 1

    def transaccion(self):
        # Serializa análisis y reemplazo para evitar estados parciales/reanálisis duplicados.
        # PostgreSQL deberá aportar su propia transacción en el adaptador definitivo.
        return self._lock

    def crear_plano(self, nombre, archivo_original, ruta_temporal):
        with self._lock:
            project_id = self._siguiente_plano
            self._siguiente_plano += 1
            self._planos[project_id] = {
                "nombre": nombre, "archivo_original": archivo_original,
                "ruta_temporal": ruta_temporal, "estado": "PENDIENTE_ANALISIS",
                "motivo": None, "symbols": [],
            }
            return project_id

    def buscar_cubicacion(self, project_id):
        with self._lock:
            return deepcopy(self._planos.get(project_id))

    def reemplazar_detecciones(self, project_id, detecciones):
        with self._lock:
            symbols = [
                {"id": self._siguiente_simbolo + i, **d}
                for i, d in enumerate(detecciones)
            ]
            self._siguiente_simbolo += len(symbols)
            self._planos[project_id].update(
                symbols=symbols, estado="PENDIENTE_REVISION", motivo=None
            )

    def marcar_fallida(self, project_id, motivo):
        with self._lock:
            self._planos[project_id].update(symbols=[], estado="FALLIDA", motivo=motivo)

    def armar_respuesta(self, project_id):
        with self._lock:
            plano = self._planos[project_id]
            counts = {category: 0 for category in CATEGORIES}
            for symbol in plano["symbols"]:
                counts[symbol["type"]] += 1
            return {
                "project_id": project_id,
                "status": {
                    "PENDIENTE_ANALISIS": "uploaded",
                    "PENDIENTE_REVISION": "analyzed",
                    "FALLIDA": "failed",
                }[plano["estado"]],
                "symbols": deepcopy(plano["symbols"]),
                "counts": counts,
                "total": sum(counts.values()),
            }


@lru_cache
def repositorio_demo():
    return RepositorioMemoria()

