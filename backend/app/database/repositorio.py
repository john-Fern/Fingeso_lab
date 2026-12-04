"""RepositorioCubicaciones (LAB4, patrón Repository) sobre PostgreSQL. P2-01.

Es lo único que escribe SQL. Los routers lo reciben por inyección (app/dependencies.py)
y trabajan con diccionarios simples, sin conocer SQLAlchemy.

Lo usan las tres funcionalidades:
- Cargar: crear_plano.
- Analizar: transaccion, buscar_cubicacion, reemplazar_detecciones, marcar_fallida y armar_respuesta.
- Resultados: buscar_cubicacion y armar_respuesta (que lee listar_detecciones).
"""

from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CATEGORIAS, Cubicacion, Deteccion, EstadoCubicacion, Plano
from app.services.respuesta import armar_respuesta


class ProyectoNoEncontrado(LookupError):
    """No existe un plano con ese project_id."""


class RepositorioCubicaciones:
    def __init__(self, sesion: Session):
        self._sesion = sesion
        self._en_transaccion = False

    # ---------- transacción ----------

    @contextmanager
    def transaccion(self) -> Iterator[None]:
        """Agrupa varias operaciones y las confirma juntas al salir (o las revierte si hay excepción).

        Dentro de la transacción, buscar_cubicacion bloquea la fila (SELECT ... FOR UPDATE):
        si llegan dos análisis del mismo plano, el segundo espera al primero y las
        detecciones no se duplican.
        """
        if self._en_transaccion:
            yield
            return
        self._en_transaccion = True
        try:
            yield
            self._sesion.commit()
        except BaseException:
            self._sesion.rollback()
            raise
        finally:
            self._en_transaccion = False

    def _guardar(self) -> None:
        """Dentro de una transacción solo envía los cambios; fuera de ella, los confirma."""
        if self._en_transaccion:
            self._sesion.flush()
            return
        try:
            self._sesion.commit()
        except BaseException:
            self._sesion.rollback()
            raise

    # ---------- consultas internas ----------

    def _cubicacion(self, project_id: int) -> Cubicacion | None:
        consulta = select(Cubicacion).where(Cubicacion.plano_id == project_id)
        if self._en_transaccion:
            consulta = consulta.with_for_update().execution_options(populate_existing=True)
        return self._sesion.scalars(consulta).one_or_none()

    def _exigir(self, project_id: int) -> Cubicacion:
        cubicacion = self._cubicacion(project_id)
        if cubicacion is None:
            raise ProyectoNoEncontrado(f"No existe el proyecto {project_id}.")
        return cubicacion

    @staticmethod
    def _nueva_deteccion(deteccion: dict) -> Deteccion:
        tipo = deteccion.get("type")
        if tipo not in CATEGORIAS:
            raise ValueError(f"Tipo de símbolo desconocido: {tipo!r}. Se esperaba uno de {CATEGORIAS}.")
        x, y = deteccion.get("x"), deteccion.get("y")
        return Deteccion(
            tipo=tipo,
            x=None if x is None else float(x),
            y=None if y is None else float(y),
        )

    @staticmethod
    def _simbolo(deteccion: Deteccion) -> dict:
        return {"id": deteccion.id, "type": deteccion.tipo, "x": deteccion.x, "y": deteccion.y}

    # ---------- operaciones del repositorio ----------

    def crear_plano(self, nombre: str, archivo_original: str, ruta_temporal: str) -> int:
        """Crea el plano y su cubicación en PENDIENTE_ANALISIS. Devuelve el id del plano (project_id)."""
        plano = Plano(
            nombre=nombre,
            archivo_original=archivo_original,
            ruta_temporal=ruta_temporal,
            cubicacion=Cubicacion(estado=EstadoCubicacion.PENDIENTE_ANALISIS),
        )
        self._sesion.add(plano)
        self._guardar()
        return plano.id

    def buscar_cubicacion(self, project_id: int) -> dict | None:
        """Datos del plano y de su cubicación, o None si el proyecto no existe."""
        cubicacion = self._cubicacion(project_id)
        if cubicacion is None:
            return None
        plano = cubicacion.plano
        return {
            "project_id": plano.id,
            "cubicacion_id": cubicacion.id,
            "nombre": plano.nombre,
            "archivo_original": plano.archivo_original,
            "ruta_temporal": plano.ruta_temporal,
            "estado": cubicacion.estado.value,
            "motivo": cubicacion.motivo_error,
        }

    def reemplazar_detecciones(self, project_id: int, detecciones: Iterable[dict]) -> None:
        """Guarda las detecciones de un análisis en lugar de las anteriores y deja la
        cubicación en PENDIENTE_REVISION. Reanalizar no acumula filas.

        Cada detección es un dict con type (luminaria, enchufe o interruptor), x e y,
        como lo entrega detect() del detector.
        """
        cubicacion = self._exigir(project_id)
        nuevas = [self._nueva_deteccion(d) for d in detecciones]
        cubicacion.detecciones.clear()
        self._sesion.flush()  # primero se borran las anteriores
        cubicacion.detecciones.extend(nuevas)
        cubicacion.estado = EstadoCubicacion.PENDIENTE_REVISION
        cubicacion.motivo_error = None
        self._guardar()

    def listar_detecciones(self, project_id: int) -> list[dict]:
        """Detecciones guardadas, en orden de id: [{id, type, x, y}, ...]."""
        cubicacion = self._exigir(project_id)
        return [self._simbolo(d) for d in cubicacion.detecciones]

    def marcar_fallida(self, project_id: int, motivo: str) -> None:
        """Deja la cubicación en FALLIDA con su motivo y sin detecciones, para que no se
        muestren resultados de un análisis anterior como si fueran vigentes."""
        cubicacion = self._exigir(project_id)
        cubicacion.detecciones.clear()
        cubicacion.estado = EstadoCubicacion.FALLIDA
        cubicacion.motivo_error = motivo
        self._guardar()

    def armar_respuesta(self, project_id: int) -> dict:
        """Respuesta del contrato con las detecciones guardadas (P2-03).

        Es lo que esperan POST /analyze y GET /results: lee la cubicación y sus
        detecciones desde la base y delega el armado en services/respuesta.py.
        """
        cubicacion = self.buscar_cubicacion(project_id)
        if cubicacion is None:
            raise ProyectoNoEncontrado(f"No existe el proyecto {project_id}.")
        return armar_respuesta(cubicacion, self.listar_detecciones(project_id))
