"""Detector ML P3-03 independiente de FastAPI y PostgreSQL."""
from .detector import Detector, DetectorML, as_contract, detect, detect_details, get_detector
from .errors import (DetectorError, PlanoIlegibleError, FormatoNoSoportadoError,
                     ModeloNoDisponibleError, DependenciaNoDisponibleError, InferenciaError)

__all__ = ['Detector', 'DetectorML', 'detect', 'detect_details', 'as_contract', 'get_detector',
           'DetectorError', 'PlanoIlegibleError', 'FormatoNoSoportadoError',
           'ModeloNoDisponibleError', 'DependenciaNoDisponibleError', 'InferenciaError']
