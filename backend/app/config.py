"""Configuración de la API, leída desde variables de entorno o desde un archivo .env.

Variables: DATABASE_URL, MAX_UPLOAD_MB, UPLOAD_DIR y CORS_ORIGINS (ver .env.example).
"""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

RAIZ_BACKEND = Path(__file__).resolve().parent.parent
RAIZ_REPO = RAIZ_BACKEND.parent


def _cargar_env(ruta: Path) -> None:
    """Carga un archivo .env simple (CLAVE=valor) sin pisar variables ya definidas."""
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Config:
    database_url: str
    max_upload_mb: float
    upload_dir: Path
    cors_origins: list[str]

    @property
    def max_upload_bytes(self) -> int:
        """Límite L del archivo en bytes (1 MiB = 1024 * 1024 bytes)."""
        return int(self.max_upload_mb * 1024 * 1024)


@lru_cache
def obtener_config() -> Config:
    """Se usa como dependencia de FastAPI, así las pruebas pueden reemplazarla."""
    _cargar_env(RAIZ_REPO / ".env")
    _cargar_env(RAIZ_BACKEND / ".env")

    upload_dir = Path(os.getenv("UPLOAD_DIR", "planos_temporales"))
    if not upload_dir.is_absolute():
        upload_dir = RAIZ_BACKEND / upload_dir

    origenes = os.getenv("CORS_ORIGINS", "http://127.0.0.1:5176,http://localhost:5176,http://localhost:5173")

    return Config(
        database_url=os.getenv(
            "DATABASE_URL", "postgresql+psycopg://lab6@127.0.0.1:55436/lab6_local"
        ),
        max_upload_mb=float(os.getenv("MAX_UPLOAD_MB", "10")),
        upload_dir=upload_dir,
        cors_origins=[o.strip() for o in origenes.split(",") if o.strip()],
    )
