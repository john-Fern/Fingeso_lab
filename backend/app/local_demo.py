"""Repositorio en memoria SOLO para probar sin PostgreSQL (REPOSITORIO=memoria).

El repositorio definitivo es RepositorioCubicaciones (P2-01) y la consulta de
resultados es GET /results de routers/resultados.py (P2-04). Este adaptador se
conserva para las pruebas del análisis y para una demo sin base de datos.
Los símbolos siempre provienen del detector real, nunca de datos de ejemplo.

LAB6 · T05 a T11: implementa las mismas operaciones de revisión que RepositorioCubicaciones
y arma la respuesta con la misma función (services/respuesta.py), así ambos modos
entregan el mismo contrato.
"""
from contextlib import contextmanager
from copy import deepcopy
from functools import lru_cache
from threading import RLock

from app.database.repositorio_catalogo import CatalogoMemoria
from app.models import CATEGORIAS
from app.services.respuesta import armar_respuesta, contar_correcciones


class RepositorioMemoria:
    def __init__(self):
        self._planos = {}
        self._lock = RLock()
        self._siguiente_plano = 1
        self._siguiente_simbolo = 1
        self._catalogo = CatalogoMemoria()

    def transaccion(self):
        # Serializa análisis, revisión y reemplazo para evitar estados parciales.
        return self._con_copia()

    @contextmanager
    def _con_copia(self):
        """Como una transacción: si algo falla dentro, se restauran los datos previos."""
        with self._lock:
            respaldo = deepcopy(self._planos)
            try:
                yield
            except BaseException:
                self._planos = respaldo
                raise

    def _cambio(self, plano):
        plano["version"] += 1

    def crear_plano(self, nombre, archivo_original, ruta_temporal):
        with self._lock:
            project_id = self._siguiente_plano
            self._siguiente_plano += 1
            self._planos[project_id] = {
                "nombre": nombre, "archivo_original": archivo_original,
                "ruta_temporal": ruta_temporal, "estado": "PENDIENTE_ANALISIS",
                "motivo": None, "symbols": [], "version": 1, "fecha_revision": None, "items": {},
            }
            return project_id

    def buscar_cubicacion(self, project_id):
        with self._lock:
            plano = self._planos.get(project_id)
            if plano is None:
                return None
            datos = deepcopy(plano)
            datos["project_id"] = project_id
            datos["correcciones"] = contar_correcciones(plano["symbols"])
            return datos

    def listar_detecciones(self, project_id):
        with self._lock:
            return deepcopy(self._planos[project_id]["symbols"])

    def reemplazar_detecciones(self, project_id, detecciones):
        with self._lock:
            symbols = [
                {"id": self._siguiente_simbolo + i, "type": d["type"], "x": d.get("x"), "y": d.get("y"),
                 "origin": "auto", "excluded": False, "original_type": d["type"]}
                for i, d in enumerate(detecciones)
            ]
            self._siguiente_simbolo += len(symbols)
            plano = self._planos[project_id]
            plano.update(symbols=symbols, estado="PENDIENTE_REVISION", motivo=None)
            self._cambio(plano)

    def marcar_fallida(self, project_id, motivo):
        with self._lock:
            plano = self._planos[project_id]
            plano.update(symbols=[], estado="FALLIDA", motivo=motivo)
            self._cambio(plano)

    def buscar_deteccion(self, project_id, deteccion_id):
        with self._lock:
            return deepcopy(next((s for s in self._planos[project_id]["symbols"] if s["id"] == deteccion_id), None))

    def actualizar_deteccion(self, project_id, deteccion_id, *, tipo=None, excluida=None):
        with self._lock:
            plano = self._planos[project_id]
            simbolo = next(s for s in plano["symbols"] if s["id"] == deteccion_id)
            if tipo is not None:
                simbolo["type"] = tipo
            if excluida is not None:
                simbolo["excluded"] = excluida
            self._cambio(plano)

    def agregar_deteccion_manual(self, project_id, tipo, x, y):
        with self._lock:
            plano = self._planos[project_id]
            nuevo_id = self._siguiente_simbolo
            self._siguiente_simbolo += 1
            plano["symbols"].append({"id": nuevo_id, "type": tipo, "x": float(x), "y": float(y),
                                     "origin": "manual", "excluded": False, "original_type": None})
            self._cambio(plano)
            return nuevo_id

    def confirmar(self, project_id, totales, fecha):
        with self._lock:
            plano = self._planos[project_id]
            plano.update(estado="REVISADA", fecha_revision=fecha,
                         items={c: int(totales.get(c, 0)) for c in CATEGORIAS})
            self._cambio(plano)

    def cancelar(self, project_id):
        with self._lock:
            plano = self._planos[project_id]
            plano["estado"] = "CANCELADA"
            self._cambio(plano)

    def items_confirmados(self, project_id):
        with self._lock:
            return dict(self._planos[project_id]["items"])

    def quitar_ruta_temporal(self, project_id):
        with self._lock:
            self._planos[project_id]["ruta_temporal"] = None

    def pendientes_de_limpieza(self):
        with self._lock:
            return [pid for pid, p in self._planos.items()
                    if p["estado"] in ("REVISADA", "CANCELADA") and p["ruta_temporal"]]

    def armar_respuesta(self, project_id):
        with self._lock:
            cubicacion = self.buscar_cubicacion(project_id)
            items = cubicacion["items"] if cubicacion["estado"] == "REVISADA" else None
            return armar_respuesta(cubicacion, deepcopy(cubicacion["symbols"]), items)

    # LAB6 · T14 y T15: historial y catálogo, con el mismo contrato que RepositorioCubicaciones.

    def listar_revisadas(self, filtro=None, limite=100):
        with self._lock:
            revisadas = [
                {"project_id": pid, "nombre": p["nombre"], "archivo_original": p["archivo_original"],
                 "fecha_revision": p["fecha_revision"], "items": dict(p["items"]),
                 "correcciones": contar_correcciones(p["symbols"])}
                for pid, p in self._planos.items()
                if p["estado"] == "REVISADA" and (not filtro or filtro.lower() in p["nombre"].lower())
            ]
        revisadas.sort(key=lambda r: (r["fecha_revision"], r["project_id"]), reverse=True)
        return revisadas[:limite]

    def catalogo(self):
        return self._catalogo


@lru_cache
def repositorio_demo():
    return RepositorioMemoria()
