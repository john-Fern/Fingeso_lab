"""RepositorioCubicaciones (LAB4, patrón Repository) sobre PostgreSQL. P2-01.

Es lo único que escribe SQL. Los routers lo reciben por inyección (app/dependencies.py)
y trabajan con diccionarios simples, sin conocer SQLAlchemy.

Lo usan las funcionalidades:
- Cargar: crear_plano.
- Analizar: transaccion, buscar_cubicacion, reemplazar_detecciones, marcar_fallida y armar_respuesta.
- Resultados: buscar_cubicacion y armar_respuesta (que lee listar_detecciones).
- Revisar (LAB6 · T05 a T11): buscar_deteccion, actualizar_deteccion, agregar_deteccion_manual,
  confirmar, cancelar, quitar_ruta_temporal, pendientes_de_limpieza e items_confirmados.
  Las reglas (qué se puede editar y cuándo) están en ServicioCubicacion; aquí solo se guarda.
  Cada cambio aumenta `version` para detectar ediciones concurrentes.
- Exportar e historial (LAB6 · T12 a T14): items_confirmados y listar_revisadas. Solo leen.
- Catálogo (LAB6 · T15): catalogo() entrega RepositorioCatalogo con la misma sesión.
"""

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database.repositorio_catalogo import RepositorioCatalogo
from app.models import (
    CATEGORIAS, ORIGEN_API, Cubicacion, Deteccion, EstadoCubicacion, ItemCubicacion,
    OrigenDeteccion, Plano,
)
from app.services.respuesta import armar_respuesta, contar_correcciones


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
            origen=OrigenDeteccion.AUTOMATICO.value,
            tipo_original=tipo,
            excluida=False,
        )

    @staticmethod
    def _simbolo(deteccion: Deteccion) -> dict:
        return {
            "id": deteccion.id, "type": deteccion.tipo, "x": deteccion.x, "y": deteccion.y,
            "origin": ORIGEN_API[OrigenDeteccion(deteccion.origen)],
            "excluded": bool(deteccion.excluida),
            "original_type": deteccion.tipo_original,
        }

    def _deteccion(self, cubicacion: Cubicacion, deteccion_id: int) -> Deteccion | None:
        """La detección solo se encuentra si pertenece a esa cubicación (no a otro proyecto)."""
        return next((d for d in cubicacion.detecciones if d.id == deteccion_id), None)

    @staticmethod
    def _nueva_version(cubicacion: Cubicacion) -> None:
        cubicacion.version = (cubicacion.version or 1) + 1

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
            "version": cubicacion.version or 1,
            "fecha_revision": cubicacion.fecha_revision,
            "correcciones": contar_correcciones([self._simbolo(d) for d in cubicacion.detecciones]),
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
        self._nueva_version(cubicacion)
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
        self._nueva_version(cubicacion)
        self._guardar()

    def armar_respuesta(self, project_id: int) -> dict:
        """Respuesta del contrato con las detecciones guardadas (P2-03).

        Es lo que esperan POST /analyze y GET /results: lee la cubicación y sus
        detecciones desde la base y delega el armado en services/respuesta.py.
        """
        cubicacion = self.buscar_cubicacion(project_id)
        if cubicacion is None:
            raise ProyectoNoEncontrado(f"No existe el proyecto {project_id}.")
        items = None
        if cubicacion["estado"] == EstadoCubicacion.REVISADA.value:
            items = self.items_confirmados(project_id)
        return armar_respuesta(cubicacion, self.listar_detecciones(project_id), items)

    # ---------- revisión (LAB6 · T05 a T11) ----------

    def buscar_deteccion(self, project_id: int, deteccion_id: int) -> dict | None:
        """La detección con ese ID dentro del proyecto, o None si no existe o es de otro proyecto."""
        deteccion = self._deteccion(self._exigir(project_id), deteccion_id)
        return None if deteccion is None else self._simbolo(deteccion)

    def actualizar_deteccion(self, project_id: int, deteccion_id: int, *,
                             tipo: str | None = None, excluida: bool | None = None) -> None:
        """Reclasifica (RF-08) o excluye/restaura (RF-09). Conserva ID, coordenadas y origen."""
        cubicacion = self._exigir(project_id)
        deteccion = self._deteccion(cubicacion, deteccion_id)
        if deteccion is None:
            raise LookupError(f"No existe la detección {deteccion_id} en el proyecto {project_id}.")
        if tipo is not None:
            if tipo not in CATEGORIAS:
                raise ValueError(f"Tipo de símbolo desconocido: {tipo!r}.")
            deteccion.tipo = tipo
        if excluida is not None:
            deteccion.excluida = excluida
        self._nueva_version(cubicacion)
        self._guardar()

    def agregar_deteccion_manual(self, project_id: int, tipo: str, x: float, y: float) -> int:
        """RF-10. Agrega un símbolo que el modelo omitió, con origen MANUAL. Devuelve su ID."""
        cubicacion = self._exigir(project_id)
        if tipo not in CATEGORIAS:
            raise ValueError(f"Tipo de símbolo desconocido: {tipo!r}.")
        deteccion = Deteccion(tipo=tipo, x=float(x), y=float(y),
                              origen=OrigenDeteccion.MANUAL.value, tipo_original=None, excluida=False)
        cubicacion.detecciones.append(deteccion)
        self._nueva_version(cubicacion)
        self._sesion.flush()
        nuevo_id = deteccion.id
        self._guardar()
        return nuevo_id

    def confirmar(self, project_id: int, totales: dict[str, int], fecha: datetime) -> None:
        """RF-11. Deja la cubicación REVISADA con sus ítems finales, en la misma transacción."""
        cubicacion = self._exigir(project_id)
        cubicacion.items.clear()
        self._sesion.flush()
        cubicacion.items.extend(
            ItemCubicacion(categoria=categoria, cantidad=int(totales.get(categoria, 0)))
            for categoria in CATEGORIAS
        )
        cubicacion.estado = EstadoCubicacion.REVISADA
        cubicacion.fecha_revision = fecha
        self._nueva_version(cubicacion)
        self._guardar()

    def cancelar(self, project_id: int) -> None:
        """Descarta la cubicación: queda CANCELADA y sin más ediciones."""
        cubicacion = self._exigir(project_id)
        cubicacion.estado = EstadoCubicacion.CANCELADA
        self._nueva_version(cubicacion)
        self._guardar()

    def items_confirmados(self, project_id: int) -> dict[str, int]:
        """Totales guardados al confirmar: {categoria: cantidad}. Vacío si no se ha confirmado."""
        cubicacion = self._exigir(project_id)
        return {item.categoria: item.cantidad for item in cubicacion.items}

    def quitar_ruta_temporal(self, project_id: int) -> None:
        """T11. Olvida la copia de trabajo una vez retirada. No es un cambio visible: no sube la versión."""
        cubicacion = self._exigir(project_id)
        cubicacion.plano.ruta_temporal = None
        self._guardar()

    def pendientes_de_limpieza(self) -> list[int]:
        """Proyectos revisados o cancelados que todavía apuntan a una copia temporal (reintento de T11)."""
        consulta = (
            select(Plano.id)
            .join(Cubicacion, Cubicacion.plano_id == Plano.id)
            .where(Cubicacion.estado.in_([EstadoCubicacion.REVISADA, EstadoCubicacion.CANCELADA]))
            .where(Plano.ruta_temporal.is_not(None))
            .order_by(Plano.id)
        )
        return list(self._sesion.scalars(consulta))

    # ---------- historial (LAB6 · T14) ----------

    def listar_revisadas(self, filtro: str | None = None, limite: int = 100) -> list[dict]:
        """Cubicaciones confirmadas, la más reciente primero (informe de cambios: «Consultar historial»).

        `filtro` busca el texto dentro del nombre del proyecto sin distinguir mayúsculas. Los
        caracteres % y _ se buscan tal cual, no como comodines de SQL. Cada elemento trae los
        ítems confirmados: el historial no necesita el plano ni vuelve a contar detecciones.
        """
        consulta = (
            select(Cubicacion)
            .join(Plano, Cubicacion.plano_id == Plano.id)
            .where(Cubicacion.estado == EstadoCubicacion.REVISADA)
            .options(selectinload(Cubicacion.items), selectinload(Cubicacion.detecciones))
            .order_by(Cubicacion.fecha_revision.desc(), Plano.id.desc())
            .limit(limite)
        )
        if filtro:
            consulta = consulta.where(func.lower(Plano.nombre).contains(filtro.lower(), autoescape=True))
        return [
            {
                "project_id": c.plano.id,
                "nombre": c.plano.nombre,
                "archivo_original": c.plano.archivo_original,
                "fecha_revision": c.fecha_revision,
                "items": {item.categoria: item.cantidad for item in c.items},
                "correcciones": contar_correcciones([self._simbolo(d) for d in c.detecciones]),
            }
            for c in self._sesion.scalars(consulta)
        ]

    # ---------- catálogo (LAB6 · T15) ----------

    def catalogo(self) -> RepositorioCatalogo:
        """Acceso al catálogo con la misma sesión (y la misma transacción) de este repositorio."""
        return RepositorioCatalogo(self._sesion, en_transaccion=lambda: self._en_transaccion)
