"""Candidato opcional de LAB 6. La aplicación sigue usando p3_detector_ml.detect."""
from pathlib import Path
from threading import Lock

from p3_detector_ml.detector import as_contract
from p3_detector_ml.errors import InferenciaError, ModeloNoDisponibleError, PlanoIlegibleError
from tools.ml6.fusion import collect, filter_profile
from tools.ml6.inference import model_for

_PROFILE = "especialistas-LI"
_MODELS = {}
_LOCK = Lock()


def detect(ruta: str | Path) -> list[dict]:
    """RF-04/05. Misma salida type/x/y, posiciones en el PNG/JPEG de entrada."""
    with _LOCK:
        for name in ("combinado", "last"):
            if name not in _MODELS:
                try:
                    _MODELS[name] = model_for(name)
                except (OSError, ValueError) as exc:
                    raise ModeloNoDisponibleError("Faltan pesos verificados de Especialistas L+I.") from exc
        try:
            boxes, _ = collect(Path(ruta), _PROFILE, "segmento_512", _MODELS)
            return as_contract(filter_profile(boxes, _PROFILE, (.35, .50, .60)))
        except PlanoIlegibleError:
            raise
        except (OSError, RuntimeError, ValueError, TypeError, AttributeError) as exc:
            raise InferenciaError("Falló la inferencia del candidato en CPU.") from exc
