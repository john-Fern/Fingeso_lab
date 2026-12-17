"""ExportadorXLSX (LAB3 y LAB4, capa de infraestructura): planilla de una cubicación revisada.

LAB6 · T12 (Boris). RF-12, RNF-04 y RNF-06.

Recibe los datos ya leídos de la base y devuelve los bytes de un archivo XLSX estándar, que se
abre igual en Excel y en LibreOffice Calc. No consulta la base, no lee el plano y no recalcula
nada: las cantidades vienen de los ítems guardados al confirmar (ItemCubicacion), que son la
única fuente de los totales revisados (RNF-04). Por eso sirve también para reexportar desde el
historial, cuando la copia del plano ya se borró.

Hoja «Cubicación»: proyecto, plano, fechas y una partida por categoría (descripción, unidad y
cantidad entera), más el total. Hoja «Detalle»: cada símbolo con su origen y si quedó excluido,
para que el mandante pueda contrastar la planilla con el plano revisado.

Decisiones:
- Las cantidades y el total se escriben como números enteros, no como fórmulas. Una fórmula
  no trae su valor calculado hasta que un programa la abre, y RNF-06 exige que cualquier lector
  vea las mismas cifras.
- El nombre del proyecto y el del archivo se escriben siempre como texto. Si alguien nombra el
  proyecto «=HIPERVINCULO(...)», la planilla muestra ese texto y no ejecuta una fórmula.
- Las fechas se guardan en hora de Chile (America/Santiago), que es la que ve el proyectista.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from io import BytesIO
import re
import unicodedata

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.models import CATEGORIAS, NOMBRES_CATEGORIA

TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Descripción de cada partida, en el orden fijo de la tabla de resultados.
DESCRIPCION = NOMBRES_CATEGORIA
UNIDAD = "un"
FORMATO_FECHA = "dd-mm-yyyy hh:mm"

try:
    from zoneinfo import ZoneInfo

    ZONA_CHILE = ZoneInfo("America/Santiago")
except Exception:  # sin base de zonas horarias (tzdata) se usa UTC y se indica en la planilla
    ZONA_CHILE = None

_NEGRITA = Font(bold=True)
_TITULO = Font(bold=True, size=14)
_ENCABEZADO = PatternFill("solid", fgColor="1F2937")
_TEXTO_ENCABEZADO = Font(bold=True, color="FFFFFF")
_LINEA = Side(style="thin", color="9CA3AF")
_BORDE_TOTAL = Border(top=_LINEA)


@dataclass(frozen=True)
class DatosPlanilla:
    """Lo que necesita la planilla. `items` son los totales confirmados por categoría."""

    project_id: int
    nombre: str
    archivo_original: str
    fecha_revision: datetime | None
    items: Mapping[str, int]
    detecciones: Sequence[Mapping] = field(default_factory=tuple)
    generada: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class Planilla:
    nombre_archivo: str
    contenido: bytes
    tipo: str = TIPO_XLSX


def texto_seguro(valor: object) -> str:
    """Quita los caracteres de control que XLSX no admite (openpyxl fallaría al guardar)."""
    return ILLEGAL_CHARACTERS_RE.sub("", "" if valor is None else str(valor))


def hora_chile(fecha: datetime) -> datetime:
    """Fecha sin zona horaria, en hora de Chile, como la guardan Excel y Calc."""
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    if ZONA_CHILE is not None:
        fecha = fecha.astimezone(ZONA_CHILE)
    else:
        fecha = fecha.astimezone(timezone.utc)
    return fecha.replace(tzinfo=None, microsecond=0)


def nombre_archivo(project_id: int, nombre: str) -> str:
    """cubicacion-<id>-<nombre en minúsculas, sin tildes ni símbolos>.xlsx (máximo 40 letras del nombre).

    Solo letras ASCII, números y guiones: así el nombre funciona igual en Windows, en el
    encabezado HTTP y en cualquier navegador.
    """
    simple = unicodedata.normalize("NFKD", texto_seguro(nombre)).encode("ascii", "ignore").decode()
    simple = re.sub(r"[^a-z0-9]+", "-", simple.lower()).strip("-")[:40].strip("-")
    return f"cubicacion-{project_id}-{simple}.xlsx" if simple else f"cubicacion-{project_id}.xlsx"


def _texto(celda, valor: object) -> None:
    """Escribe un valor como texto aunque empiece con «=», «+», «-» o «@»."""
    celda.value = texto_seguro(valor)
    celda.data_type = "s"


def _fecha(celda, fecha: datetime | None) -> None:
    if fecha is None:  # no debería pasar en una revisada; se deja visible en vez de fallar
        _texto(celda, "—")
        return
    celda.value = hora_chile(fecha)
    celda.number_format = FORMATO_FECHA


def _encabezados(hoja, fila: int, titulos: Sequence[str]) -> None:
    for columna, titulo in enumerate(titulos, start=1):
        celda = hoja.cell(row=fila, column=columna, value=titulo)
        celda.font = _TEXTO_ENCABEZADO
        celda.fill = _ENCABEZADO


def _anchos(hoja, anchos: Sequence[int]) -> None:
    for columna, ancho in enumerate(anchos, start=1):
        hoja.column_dimensions[get_column_letter(columna)].width = ancho


class ExportadorXLSX:
    """Genera la planilla. No guarda archivos: devuelve los bytes para enviarlos al navegador."""

    FILA_PARTIDAS = 10  # primera partida (la fila 9 tiene los encabezados)

    def exportar(self, datos: DatosPlanilla) -> bytes:
        libro = Workbook()
        libro.properties.creator = "CubicaPlanos"
        libro.properties.title = texto_seguro(f"Cubicación {datos.nombre}")[:250]
        self._hoja_cubicacion(libro.active, datos)
        self._hoja_detalle(libro.create_sheet("Detalle"), datos.detecciones)
        salida = BytesIO()
        libro.save(salida)
        return salida.getvalue()

    def _hoja_cubicacion(self, hoja, datos: DatosPlanilla) -> None:
        hoja.title = "Cubicación"
        hoja["A1"] = "Cubicación de componentes eléctricos"
        hoja["A1"].font = _TITULO

        zona = "hora de Chile" if ZONA_CHILE is not None else "UTC"
        rotulos = ("Proyecto", "N.º de proyecto", "Plano", f"Revisada ({zona})", f"Generada ({zona})")
        for fila, rotulo in enumerate(rotulos, start=3):
            hoja.cell(row=fila, column=1, value=rotulo).font = _NEGRITA
        _texto(hoja["B3"], datos.nombre)
        hoja["B4"] = int(datos.project_id)
        _texto(hoja["B5"], datos.archivo_original)
        _fecha(hoja["B6"], datos.fecha_revision)
        _fecha(hoja["B7"], datos.generada)
        for fila in range(3, 8):
            hoja.cell(row=fila, column=2).alignment = Alignment(horizontal="left")

        _encabezados(hoja, self.FILA_PARTIDAS - 1, ("Partida", "Descripción", "Unidad", "Cantidad"))
        total = 0
        for numero, categoria in enumerate(CATEGORIAS, start=1):
            cantidad = int(datos.items.get(categoria, 0))
            total += cantidad
            fila = self.FILA_PARTIDAS + numero - 1
            hoja.cell(row=fila, column=1, value=numero)
            hoja.cell(row=fila, column=2, value=DESCRIPCION[categoria])
            hoja.cell(row=fila, column=3, value=UNIDAD)
            hoja.cell(row=fila, column=4, value=cantidad).number_format = "0"

        fila_total = self.FILA_PARTIDAS + len(CATEGORIAS)
        hoja.cell(row=fila_total, column=2, value="Total")
        hoja.cell(row=fila_total, column=3, value=UNIDAD)
        hoja.cell(row=fila_total, column=4, value=total).number_format = "0"
        for columna in range(1, 5):
            celda = hoja.cell(row=fila_total, column=columna)
            celda.font = _NEGRITA
            celda.border = _BORDE_TOTAL

        hoja.cell(row=fila_total + 2, column=1, value=(
            "Cantidades confirmadas por el proyectista al revisar la cubicación. "
            "Se reexportan sin volver a analizar el plano."
        ))
        _anchos(hoja, (22, 30, 10, 12))

    def _hoja_detalle(self, hoja, detecciones: Sequence[Mapping]) -> None:
        _encabezados(hoja, 1, ("ID", "Tipo", "X (px)", "Y (px)", "Origen", "Estado", "Tipo original"))
        hoja.freeze_panes = "A2"
        for fila, simbolo in enumerate(detecciones, start=2):
            original = simbolo.get("original_type")
            hoja.cell(row=fila, column=1, value=int(simbolo["id"]))
            hoja.cell(row=fila, column=2, value=DESCRIPCION.get(simbolo["type"], texto_seguro(simbolo["type"])))
            for columna, eje in ((3, "x"), (4, "y")):
                valor = simbolo.get(eje)
                hoja.cell(row=fila, column=columna, value=None if valor is None else round(float(valor), 1))
            hoja.cell(row=fila, column=5, value="Manual" if simbolo.get("origin") == "manual" else "Modelo")
            hoja.cell(row=fila, column=6, value="Excluida" if simbolo.get("excluded") else "Vigente")
            hoja.cell(row=fila, column=7, value=DESCRIPCION.get(original, "—") if original else "—")
        _anchos(hoja, (8, 14, 10, 10, 10, 10, 14))


def exportar(datos: DatosPlanilla) -> bytes:
    """Atajo funcional de ExportadorXLSX.exportar."""
    return ExportadorXLSX().exportar(datos)
