"""ServicioCubicacion (LAB4, §3): revisión de la cubicación por el proyectista. LAB6 · T05 a T11.

En el LAB4 se separó el antiguo ServicioCubicacion en tres servicios. Este es el que
"reclasifica, excluye, agrega faltantes, recalcula, confirma o cancela" y "exporta
cubicaciones revisadas" (exportar, LAB6 · T12 a T14). La API solo recibe la petición y
delega aquí; el repositorio solo guarda.

Modelo de estados (LAB3, EstadoCubicacion):

    PENDIENTE_ANALISIS --analizar--> PENDIENTE_REVISION --confirmar--> REVISADA
            |                         |  ^      |
            |                  analizar  |      +--cancelar--> CANCELADA
            +--analizar (falla)--> FALLIDA ---analizar---+

Solo PENDIENTE_REVISION admite ediciones. REVISADA y CANCELADA son finales.

Concurrencia: cada cambio sube la `version` de la cubicación. El cliente manda la versión que
está viendo; si no coincide, otra pestaña o un reanálisis cambió los datos y se responde 409.
Así un doble clic no duplica un símbolo agregado y nadie confirma algo distinto de lo que vio.
"""

import logging
import math
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from datetime import datetime, timezone
from typing import Protocol

from app.detection.counter import count_components
from app.models import CATEGORIAS, EstadoCubicacion
from app.services.exportador_xlsx import DatosPlanilla, ExportadorXLSX, Planilla, nombre_archivo
from app.services.respuesta import vigentes
from app.services.servicio_planos import ServicioPlanos

logger = logging.getLogger(__name__)

EDITABLE = EstadoCubicacion.PENDIENTE_REVISION.value
FINALES = (EstadoCubicacion.REVISADA.value, EstadoCubicacion.CANCELADA.value)

MENSAJE_NO_EDITABLE = {
    EstadoCubicacion.PENDIENTE_ANALISIS.value: "Analiza el plano antes de revisar la cubicación.",
    EstadoCubicacion.FALLIDA.value: "El último análisis falló. Vuelve a analizar el plano antes de revisarlo.",
    EstadoCubicacion.REVISADA.value: "La cubicación ya fue confirmada y es de solo lectura.",
    EstadoCubicacion.CANCELADA.value: "La cubicación fue cancelada y ya no se puede modificar.",
}

# LAB6 · T13 (Boris). RF-12 y la secuencia del LAB3: solo se exporta una cubicación REVISADA.
MENSAJE_NO_EXPORTABLE = {
    EstadoCubicacion.PENDIENTE_ANALISIS.value: "Analiza el plano y confirma la revisión antes de exportar.",
    EstadoCubicacion.PENDIENTE_REVISION.value: "Confirma la revisión antes de exportar la planilla.",
    EstadoCubicacion.FALLIDA.value: "El último análisis falló. No hay una cubicación revisada que exportar.",
    EstadoCubicacion.CANCELADA.value: "La cubicación fue cancelada. No hay cantidades que exportar.",
}


# ---------- errores (la API los traduce a HTTP con su `status`) ----------

class ErrorRevision(Exception):
    status = 400

    def __init__(self, mensaje: str):
        super().__init__(mensaje)
        self.mensaje = mensaje


class ProyectoNoExiste(ErrorRevision):
    status = 404


class DeteccionNoExiste(ErrorRevision):
    status = 404


class EstadoNoPermitido(ErrorRevision):
    status = 409


class VersionDesactualizada(ErrorRevision):
    status = 409


class PlanoNoDisponible(ErrorRevision):
    status = 409


class DatosInvalidos(ErrorRevision):
    status = 422


# ---------- reglas puras (se prueban de forma aislada, sin base de datos) ----------

def validar_tipo(tipo: object) -> str:
    """Partición válida: una de las tres categorías del catálogo. Todo lo demás se rechaza."""
    if not isinstance(tipo, str) or tipo not in CATEGORIAS:
        raise DatosInvalidos(
            f"Tipo no válido: {tipo!r}. Usa luminaria, enchufe o interruptor."
        )
    return tipo


def validar_punto(x: float, y: float, dimensiones: tuple[int, int] | None) -> tuple[float, float]:
    """RF-10. El centro debe ser un número finito dentro del plano: 0 ≤ x ≤ ancho y 0 ≤ y ≤ alto.

    Los bordes cuentan como dentro, igual que en el visor (aOriginal limita a [0, ancho]).
    """
    if dimensiones is None:
        raise PlanoNoDisponible(
            "El plano no está disponible para ubicar el símbolo. Vuelve a cargarlo."
        )
    if not (isinstance(x, (int, float)) and isinstance(y, (int, float))) \
            or isinstance(x, bool) or isinstance(y, bool) \
            or not (math.isfinite(x) and math.isfinite(y)):
        raise DatosInvalidos("Las coordenadas deben ser números.")
    ancho, alto = dimensiones
    if not (0 <= x <= ancho and 0 <= y <= alto):
        raise DatosInvalidos(
            f"El punto ({x:g}, {y:g}) queda fuera del plano de {ancho} × {alto} px."
        )
    return float(x), float(y)


def exigir_editable(estado: str) -> None:
    if estado != EDITABLE:
        raise EstadoNoPermitido(MENSAJE_NO_EDITABLE.get(estado, "La cubicación no se puede modificar."))


def exigir_version(actual: int, enviada: int) -> None:
    if actual != enviada:
        raise VersionDesactualizada(
            "La cubicación cambió desde que la abriste (otra pestaña o un nuevo análisis). "
            "Recarga la página para ver la versión actual."
        )


def totales_vigentes(detecciones: Sequence[Mapping]) -> dict[str, int]:
    """RF-06 y RF-11. Cantidad por categoría contando solo lo no excluido. Siempre trae las tres claves."""
    return count_components(vigentes(detecciones))


# ---------- puerto del repositorio que necesita este servicio ----------

class RepositorioRevision(Protocol):
    def transaccion(self) -> AbstractContextManager: ...
    def buscar_cubicacion(self, project_id: int) -> dict | None: ...
    def listar_detecciones(self, project_id: int) -> list[dict]: ...
    def buscar_deteccion(self, project_id: int, deteccion_id: int) -> dict | None: ...
    def actualizar_deteccion(self, project_id: int, deteccion_id: int, *,
                             tipo: str | None = None, excluida: bool | None = None) -> None: ...
    def agregar_deteccion_manual(self, project_id: int, tipo: str, x: float, y: float) -> int: ...
    def confirmar(self, project_id: int, totales: dict[str, int], fecha: datetime) -> None: ...
    def cancelar(self, project_id: int) -> None: ...
    def quitar_ruta_temporal(self, project_id: int) -> None: ...
    def pendientes_de_limpieza(self) -> list[int]: ...
    def armar_respuesta(self, project_id: int) -> dict: ...
    def items_confirmados(self, project_id: int) -> dict[str, int]: ...


class ServicioCubicacion:
    def __init__(self, repositorio: RepositorioRevision, planos: ServicioPlanos,
                 reloj: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                 exportador: ExportadorXLSX | None = None):
        self.repositorio = repositorio
        self.planos = planos
        self.reloj = reloj
        self.exportador = exportador or ExportadorXLSX()

    # ---------- ayuda común ----------

    def _abrir_para_editar(self, project_id: int, version: int) -> dict:
        """Debe llamarse dentro de la transacción: así la fila queda bloqueada (FOR UPDATE)."""
        cubicacion = self.repositorio.buscar_cubicacion(project_id)
        if cubicacion is None:
            raise ProyectoNoExiste("El proyecto no existe.")
        exigir_editable(cubicacion["estado"])
        exigir_version(cubicacion["version"], version)
        return cubicacion

    def _deteccion(self, project_id: int, deteccion_id: int) -> dict:
        deteccion = self.repositorio.buscar_deteccion(project_id, deteccion_id)
        if deteccion is None:
            raise DeteccionNoExiste(f"El símbolo #{deteccion_id} no pertenece a este proyecto.")
        return deteccion

    # ---------- RF-08 · reclasificar ----------

    def reclasificar(self, project_id: int, deteccion_id: int, tipo: str, version: int) -> dict:
        validar_tipo(tipo)
        with self.repositorio.transaccion():
            self._abrir_para_editar(project_id, version)
            deteccion = self._deteccion(project_id, deteccion_id)
            if deteccion["excluded"]:
                raise EstadoNoPermitido(
                    f"El símbolo #{deteccion_id} está excluido. Restáuralo antes de cambiar su tipo."
                )
            if deteccion["type"] != tipo:  # elegir el mismo tipo no es un cambio
                self.repositorio.actualizar_deteccion(project_id, deteccion_id, tipo=tipo)
            return self.repositorio.armar_respuesta(project_id)

    # ---------- RF-09 · excluir y restaurar ----------

    def cambiar_exclusion(self, project_id: int, deteccion_id: int, excluida: bool, version: int) -> dict:
        if not isinstance(excluida, bool):
            raise DatosInvalidos("excluded debe ser true o false.")
        with self.repositorio.transaccion():
            self._abrir_para_editar(project_id, version)
            deteccion = self._deteccion(project_id, deteccion_id)
            if deteccion["excluded"] != excluida:  # repetir la operación no resta dos veces
                self.repositorio.actualizar_deteccion(project_id, deteccion_id, excluida=excluida)
            return self.repositorio.armar_respuesta(project_id)

    # ---------- RF-10 · agregar faltante ----------

    def agregar_faltante(self, project_id: int, tipo: str, x: float, y: float, version: int) -> dict:
        validar_tipo(tipo)
        with self.repositorio.transaccion():
            cubicacion = self._abrir_para_editar(project_id, version)
            punto = validar_punto(x, y, self.planos.dimensiones(cubicacion["ruta_temporal"]))
            nuevo_id = self.repositorio.agregar_deteccion_manual(project_id, tipo, *punto)
            respuesta = self.repositorio.armar_respuesta(project_id)
        respuesta["created_id"] = nuevo_id
        return respuesta

    # ---------- RF-11 · confirmar, y cancelar ----------

    def confirmar(self, project_id: int, version: int) -> dict:
        """Guarda estado, fecha e ítems en una transacción. Después retira la copia temporal.

        Si guardar falla, la transacción se revierte y la copia NO se toca (sigue editable).
        Si retirar la copia falla, la confirmación ya quedó guardada y la limpieza se reintenta
        al iniciar la API (limpiar_pendientes).
        """
        with self.repositorio.transaccion():
            self._abrir_para_editar(project_id, version)
            totales = totales_vigentes(self.repositorio.listar_detecciones(project_id))
            self.repositorio.confirmar(project_id, totales, self.reloj())
        self.limpiar_temporal(project_id)
        return self.repositorio.armar_respuesta(project_id)

    def cancelar(self, project_id: int, version: int) -> dict:
        with self.repositorio.transaccion():
            self._abrir_para_editar(project_id, version)
            self.repositorio.cancelar(project_id)
        self.limpiar_temporal(project_id)
        return self.repositorio.armar_respuesta(project_id)

    # ---------- T11 · copias temporales ----------

    def limpiar_temporal(self, project_id: int) -> bool:
        """Retira la copia de trabajo de un proyecto REVISADO o CANCELADO. Se puede repetir sin riesgo.

        Nunca toca la copia de un proyecto que todavía se está revisando.
        """
        cubicacion = self.repositorio.buscar_cubicacion(project_id)
        if cubicacion is None or cubicacion["estado"] not in FINALES:
            return False
        if cubicacion["ruta_temporal"] is None:
            return True
        try:
            self.planos.retirar_copia(cubicacion["ruta_temporal"])
        except OSError as error:
            logger.warning("No se pudo retirar la copia del proyecto %s; se reintentará: %s",
                           project_id, error)
            return False
        self.repositorio.quitar_ruta_temporal(project_id)
        return True

    def limpiar_pendientes(self) -> int:
        """Reintento seguro: retira las copias que quedaron tras una limpieza fallida."""
        return sum(1 for project_id in self.repositorio.pendientes_de_limpieza()
                   if self.limpiar_temporal(project_id))

    # ---------- RF-12 · exportar y reexportar (LAB6 · T12 a T14, Boris) ----------

    def exportar(self, project_id: int) -> Planilla:
        """Planilla XLSX de una cubicación REVISADA. Sirve igual para exportar y para reexportar.

        Solo lee: no cambia el estado ni la versión, así un error al generar o descargar se puede
        reintentar sin efectos. Las cantidades salen de items_confirmados (RNF-04), no se recalculan
        desde las detecciones, y no se necesita el plano: su copia temporal ya se retiró al confirmar.
        """
        cubicacion = self.repositorio.buscar_cubicacion(project_id)
        if cubicacion is None:
            raise ProyectoNoExiste("El proyecto no existe.")
        if cubicacion["estado"] != EstadoCubicacion.REVISADA.value:
            raise EstadoNoPermitido(MENSAJE_NO_EXPORTABLE.get(
                cubicacion["estado"], "Solo se puede exportar una cubicación revisada."))
        datos = DatosPlanilla(
            project_id=project_id,
            nombre=cubicacion["nombre"],
            archivo_original=cubicacion["archivo_original"],
            fecha_revision=cubicacion["fecha_revision"],
            items=self.repositorio.items_confirmados(project_id),
            detecciones=self.repositorio.listar_detecciones(project_id),
            generada=self.reloj(),
        )
        return Planilla(nombre_archivo(project_id, cubicacion["nombre"]), self.exportador.exportar(datos))
