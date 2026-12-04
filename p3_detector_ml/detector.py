"""P3-03: Strategy Detector/DetectorML, inferencia local sin entrenamiento."""
from abc import ABC, abstractmethod
import hashlib
import math
import os
from pathlib import Path
import tempfile
from threading import Lock
from typing import TypedDict
import warnings

from PIL import Image, UnidentifiedImageError
# Conserva el lector de Pillow antes de que la carga diferida de YOLO lo reemplace.
from PIL.Image import open as open_image

from .classifier import CATEGORIES, THRESHOLDS, clasificar
from .errors import (DependenciaNoDisponibleError, FormatoNoSoportadoError,
                     InferenciaError, ModeloNoDisponibleError, PlanoIlegibleError)
from .geometry import GLOBAL_IOU, TILE_SIZE, suppress_global, tiles

MODEL_DIR = Path(__file__).resolve().parent / 'models'
DEFAULT_WEIGHTS = MODEL_DIR / 'yolo11n-electrico-cl-v1.pt'
EXPECTED_SHA256 = '48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe'
MAX_IMAGE_PIXELS = 40_000_000

class Detection(TypedDict):
    type: str
    x: float
    y: float
    bbox: list[float]
    confidence: float

class Detector(ABC):
    @abstractmethod
    def detectar(self, ruta: str | Path) -> list[Detection]:
        """Devuelve detecciones; una imagen legible sin coincidencias da []."""

def read_image(path: str | Path) -> Image.Image:
    try:
        path = Path(path)
        if path.suffix.lower() not in {'.png', '.jpg', '.jpeg'}:
            raise FormatoNoSoportadoError('Solo se admiten PNG y JPG/JPEG. Para PDF, use una planta recortada y renderizada a 300 dpi.')
        if not path.is_file() or path.stat().st_size == 0:
            raise PlanoIlegibleError('La imagen no existe, no es un archivo o está vacía.')
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with open_image(path) as image:
                expected_format = 'PNG' if path.suffix.lower() == '.png' else 'JPEG'
                if image.format != expected_format:
                    raise FormatoNoSoportadoError('El contenido de la imagen no coincide con su extensión PNG/JPEG.')
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise PlanoIlegibleError('La imagen supera el límite de 40 millones de píxeles; recorte la planta.')
                if getattr(image, 'n_frames', 1) != 1:
                    raise FormatoNoSoportadoError('Se requiere una imagen estática de una sola página.')
                image.load()
                if 'A' in image.getbands() or 'transparency' in image.info:
                    rgba = image.convert('RGBA')
                    background = Image.new('RGBA', image.size, 'white')
                    return Image.alpha_composite(background, rgba).convert('RGB')
                return image.convert('RGB')
    except PlanoIlegibleError:
        raise
    except (OSError, ValueError, TypeError, UnidentifiedImageError,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise PlanoIlegibleError('No se pudo leer una imagen PNG/JPEG válida.') from exc

def _create_model(weights: Path):
    # Solo se pasa una ruta local verificada. Nunca se descarga un modelo alternativo.
    os.environ.setdefault('YOLO_CONFIG_DIR', str(Path(tempfile.gettempdir()) / 'lab5-detector-ml'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    os.environ.setdefault('YOLO_OFFLINE', 'true')
    try:
        from ultralytics import YOLO, settings
    except ImportError as exc:
        raise DependenciaNoDisponibleError('Instale las dependencias de inferencia del módulo P3-03.') from exc
    settings.update({'sync': False})
    try:
        model = YOLO(str(weights), task='detect')
        names = model.names
        if [names[i] for i in range(3)] != list(CATEGORIES) or len(names) != 3:
            raise ValueError('Catálogo incompatible')
        return model
    except (OSError, RuntimeError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise ModeloNoDisponibleError('No se pudieron cargar los pesos aprobados de YOLO11n.') from exc

class DetectorML(Detector):
    """Modelo único por instancia, carga diferida y predicciones serializadas.

    Todas las coordenadas son píxeles del raster almacenado, origen superior
    izquierdo; x/y es el centro y bbox=[x1,y1,x2,y2]. No aplica rotación EXIF.
    No convierte a unidades CAD ni renumera IDs de base de datos.
    """
    def __init__(self, weights: str | Path | None = None):
        configured = weights if weights is not None else os.getenv('LAB5_MODEL_PATH')
        self.weights = Path(configured).expanduser().resolve() if configured else DEFAULT_WEIGHTS
        self._model = None
        self._lock = Lock()

    def _load_once(self):
        if self._model is not None:
            return self._model
        try:
            with self.weights.open('rb') as file:
                digest = hashlib.sha256(file.read()).hexdigest()
        except OSError as exc:
            raise ModeloNoDisponibleError('No están disponibles los pesos. Instale el paquete completo o configure LAB5_MODEL_PATH.') from exc
        if digest != EXPECTED_SHA256:
            raise ModeloNoDisponibleError('El SHA-256 de los pesos no coincide con el modelo aprobado para LAB 5.')
        self._model = _create_model(self.weights)
        return self._model

    def detectar(self, ruta: str | Path) -> list[Detection]:
        image = read_image(ruta)
        with self._lock:
            model = self._load_once()
            found: list[Detection] = []
            for tile in tiles(image.width, image.height):
                # PIL rellena fuera del raster con negro, como el prototipo congelado.
                crop = image.crop((tile.x, tile.y, tile.x+TILE_SIZE, tile.y+TILE_SIZE))
                try:
                    result = model.predict(crop, imgsz=TILE_SIZE, conf=.01, iou=GLOBAL_IOU,
                                           max_det=300, device='cpu', verbose=False, save=False)[0]
                    boxes = result.boxes
                    entries = zip(boxes.xyxy.cpu().tolist(), boxes.conf.cpu().tolist(), boxes.cls.cpu().tolist())
                    for box, confidence, class_id in entries:
                        category = clasificar(int(class_id))
                        if category is None or not math.isfinite(confidence) or confidence < THRESHOLDS[category]:
                            continue
                        b = [box[0]+tile.x, box[1]+tile.y, box[2]+tile.x, box[3]+tile.y]
                        if not all(math.isfinite(v) for v in b):
                            continue
                        if not tile.owns((b[0]+b[2])/2, (b[1]+b[3])/2):
                            continue
                        b = [max(0., min(float(image.width), b[0])), max(0., min(float(image.height), b[1])),
                             max(0., min(float(image.width), b[2])), max(0., min(float(image.height), b[3]))]
                        if b[2] <= b[0] or b[3] <= b[1]:
                            continue
                        found.append({'type': category, 'x': (b[0]+b[2])/2, 'y': (b[1]+b[3])/2,
                                      'bbox': b, 'confidence': float(confidence)})
                except (RuntimeError, OSError, ValueError, TypeError, AttributeError) as exc:
                    raise InferenciaError('No se pudo completar la detección del plano en CPU.') from exc
            return suppress_global(found)

def as_contract(detections: list[Detection]) -> list[dict]:
    """Proyección exacta al contrato existente; bbox/confidence no se persisten aquí."""
    return [{'type': item['type'], 'x': item['x'], 'y': item['y']} for item in detections]

_default_detector: DetectorML | None = None
_default_lock = Lock()

def get_detector() -> DetectorML:
    """Una instancia compartida por proceso; sin carga del modelo al importar."""
    global _default_detector
    with _default_lock:
        if _default_detector is None:
            _default_detector = DetectorML()
        return _default_detector

def detect_details(file_path: str | Path) -> list[Detection]:
    return get_detector().detectar(file_path)

def detect(file_path: str | Path) -> list[dict]:
    return as_contract(detect_details(file_path))
