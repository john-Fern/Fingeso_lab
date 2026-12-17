"""ServicioPlanos (LAB4, §3): recibe el plano, lo valida y lo guarda como copia temporal.

Cubre RF-01 (cargar plano), RF-02 (validar archivo) y RF-03 (el plano queda disponible
para la vista y el análisis). Según RNF-02 el original del usuario nunca se modifica:
el sistema trabaja sobre una copia con nombre UUID dentro de UPLOAD_DIR.

Orden de validación: vacío, tamaño, extensión y legibilidad.
"""

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import ezdxf

EXTENSIONES_PERMITIDAS = {".dxf"}


class ErrorPlano(Exception):
    """Error de validación del plano, con un mensaje pensado para el usuario."""

    mensaje = "El plano no es válido."

    def __init__(self, mensaje: str | None = None):
        super().__init__(mensaje or self.mensaje)
        self.mensaje = mensaje or self.mensaje


class ArchivoVacio(ErrorPlano):
    mensaje = "El archivo está vacío."


class ArchivoDemasiadoGrande(ErrorPlano):
    mensaje = "El archivo supera el tamaño máximo permitido."


class FormatoNoSoportado(ErrorPlano):
    mensaje = "Formato no soportado. En esta versión solo se admite DXF."


class ArchivoIlegible(ErrorPlano):
    mensaje = "No se pudo leer el plano. Revisa que sea un DXF válido y no esté dañado."


@dataclass(frozen=True)
class PlanoRecibido:
    """Plano validado y guardado como copia temporal."""

    nombre_original: str
    ruta_temporal: Path
    n_bytes: int


def validar_tamano(n_bytes: int, max_bytes: int) -> None:
    """Revisa el tamaño sin necesidad de crear archivos (sirve para probar los límites).

    0 bytes es inválido (ArchivoVacio); de 1 a max_bytes es válido; max_bytes + 1
    o más es inválido (ArchivoDemasiadoGrande).
    """
    if n_bytes <= 0:
        raise ArchivoVacio()
    if n_bytes > max_bytes:
        max_mib = max_bytes / (1024 * 1024)
        raise ArchivoDemasiadoGrande(
            f"El archivo supera el máximo de {max_mib:g} MiB."
        )


def validar_extension(nombre: str, *, raster: bool = False) -> str:
    extension = Path(nombre or "").suffix.lower()
    permitidas = {".png", ".jpg", ".jpeg"} if raster else EXTENSIONES_PERMITIDAS
    if extension not in permitidas:
        raise FormatoNoSoportado("Se requiere un plano PNG o JPG/JPEG." if raster else None)
    return extension


def validar_legibilidad(ruta: Path, *, raster: bool = False) -> None:
    """Abre el archivo con ezdxf; si no se puede leer, el plano es ilegible."""
    if raster:
        from p3_detector_ml.detector import read_image
        from p3_detector_ml import PlanoIlegibleError
        try:
            read_image(ruta).close()
        except PlanoIlegibleError as error:
            raise ArchivoIlegible(str(error)) from error
        return
    try:
        ezdxf.readfile(ruta)
    except (IOError, OSError, ezdxf.DXFError, UnicodeDecodeError, ValueError) as error:
        raise ArchivoIlegible() from error


class ServicioPlanos:
    """Recibe, valida y guarda planos en la carpeta temporal."""

    def __init__(self, upload_dir: Path, *, raster: bool = False):
        self.upload_dir = Path(upload_dir)
        self.raster = raster

    def recibir_plano(self, nombre: str, datos: bytes, max_bytes: int) -> PlanoRecibido:
        validar_tamano(len(datos), max_bytes)
        extension = validar_extension(nombre, raster=self.raster)

        self.upload_dir.mkdir(parents=True, exist_ok=True)
        ruta = self.upload_dir / f"{uuid4().hex}{extension}"
        ruta.write_bytes(datos)

        try:
            validar_legibilidad(ruta, raster=self.raster)
        except ArchivoIlegible:
            ruta.unlink(missing_ok=True)
            raise

        return PlanoRecibido(nombre_original=Path(nombre).name, ruta_temporal=ruta, n_bytes=len(datos))

    def leer_imagen(self, ruta: str | None) -> tuple[bytes, str] | None:
        """RF-03. Solo sirve imágenes dentro del directorio de cargas de la API."""
        if not ruta:
            return None
        tipos = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
        try:
            archivo = Path(ruta).resolve(strict=True)
            tipo = tipos.get(archivo.suffix.lower())
            if not tipo or archivo.parent != self.upload_dir.resolve() or not archivo.is_file():
                return None
            validar_legibilidad(archivo, raster=True)
            return archivo.read_bytes(), tipo
        except (OSError, RuntimeError, ArchivoIlegible):
            return None

    def eliminar_temporal(self, ruta: Path) -> None:
        """Borra la copia temporal (por ejemplo, si falla el registro en la base de datos)."""
        Path(ruta).unlink(missing_ok=True)

    def _copia_propia(self, ruta: str | None) -> Path | None:
        """La ruta solo cuenta como copia de trabajo si está directamente en UPLOAD_DIR."""
        if not ruta:
            return None
        archivo = Path(ruta).resolve()
        return archivo if archivo.parent == self.upload_dir.resolve() else None

    def dimensiones(self, ruta: str | None) -> tuple[int, int] | None:
        """LAB6 · T08. Ancho y alto en píxeles de la copia de trabajo, o None si no está disponible.

        Sirve para validar que un símbolo agregado a mano quede dentro del plano.
        """
        archivo = self._copia_propia(ruta)
        if archivo is None or not archivo.is_file():
            return None
        try:
            from PIL import Image

            with Image.open(archivo) as imagen:
                return imagen.size
        except (OSError, ImportError, ValueError):
            return None

    def retirar_copia(self, ruta: str | None) -> bool:
        """LAB6 · T11. Borra la copia de trabajo tras confirmar o cancelar (RNF-02).

        Nunca borra un archivo fuera de UPLOAD_DIR: en ese caso no toca nada y devuelve True,
        porque esa ruta no es una copia del sistema. Si la copia ya no existe, también da True.
        Si el sistema operativo impide borrarla, deja que el OSError suba para reintentar después.
        """
        archivo = self._copia_propia(ruta)
        if archivo is None:
            return True
        archivo.unlink(missing_ok=True)
        return True


def recibir_plano(nombre: str, datos: bytes, max_bytes: int, upload_dir: Path) -> PlanoRecibido:
    """Atajo funcional de ServicioPlanos.recibir_plano."""
    return ServicioPlanos(upload_dir).recibir_plano(nombre, datos, max_bytes)
