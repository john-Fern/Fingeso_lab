"""Errores del motor; su traducción a HTTP pertenece al futuro servicio."""

class DetectorError(Exception):
    """Error controlado del detector independiente."""

class PlanoIlegibleError(DetectorError):
    """Archivo ausente, vacío, corrupto o imposible de decodificar."""

class FormatoNoSoportadoError(PlanoIlegibleError):
    """La versión inicial recibe únicamente imágenes PNG y JPEG."""

class ModeloNoDisponibleError(DetectorError):
    """Pesos ausentes, modificados o incompatibles."""

class DependenciaNoDisponibleError(DetectorError):
    """Falta el runtime de inferencia."""

class InferenciaError(DetectorError):
    """El motor no pudo completar la inferencia."""
