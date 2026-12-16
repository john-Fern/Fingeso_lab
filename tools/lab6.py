"""Arranque local reproducible de LAB 6. Ejecutar desde la raíz del clon."""
import argparse
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"
CONFIG = RUNTIME / "postgres.env"


def preparar_db():
    # La etapa 0 creó este contenedor sin Compose. Conservar su volumen y datos.
    previo = subprocess.check_output(
        ["docker", "ps", "-aq", "--filter", "name=^/fingeso-lab6-db$"], text=True
    ).strip()
    if not CONFIG.exists():
        volumen = subprocess.check_output(
            ["docker", "volume", "ls", "-q", "--filter", "name=^fingeso_lab6_data$"], text=True
        ).strip()
        if previo or volumen:
            sys.exit("Ya hay datos de LAB 6. Restaura .runtime/postgres.env del mismo entorno.")
        with CONFIG.open("x", encoding="utf-8") as archivo:
            archivo.write("POSTGRES_USER=lab6\nPOSTGRES_DB=lab6_local\n")
            archivo.write(f"POSTGRES_PASSWORD={secrets.token_hex(24)}\n")
    if previo:
        subprocess.run(["docker", "start", "fingeso-lab6-db"], check=True)
        for _ in range(40):
            if subprocess.run(["docker", "exec", "fingeso-lab6-db", "pg_isready", "-q",
                               "-h", "127.0.0.1", "-U", "lab6", "-d", "lab6_local"]).returncode == 0:
                return
            time.sleep(1)
        sys.exit("PostgreSQL no estuvo disponible en 40 segundos.")
    else:
        subprocess.run(["docker", "compose", "-p", "fingeso-lab6", "up", "-d", "--wait", "db"], check=True)


def entorno():
    if not CONFIG.exists():
        sys.exit("Falta configuración. Ejecuta primero python tools/lab6.py db")
    from sqlalchemy import URL

    valores = dict(line.split("=", 1) for line in CONFIG.read_text().splitlines() if "=" in line)
    base = URL.create("postgresql+psycopg", username="lab6", password=valores["POSTGRES_PASSWORD"],
                      host="127.0.0.1", port=55436, database="lab6_local")
    return dict(os.environ, DATABASE_URL=base.render_as_string(hide_password=False),
                REPOSITORIO="postgres", LAB5_LOCAL_ML="1", MAX_UPLOAD_MB="10",
                UPLOAD_DIR=str(RUNTIME / "uploads"), YOLO_CONFIG_DIR=str(RUNTIME),
                PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / "backend")]),
                PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="4", MKL_NUM_THREADS="4",
                CORS_ORIGINS="http://127.0.0.1:5176,http://localhost:5176,http://localhost:5173")


def preparar_pruebas(env):
    from sqlalchemy import create_engine, text

    motor = create_engine(env["DATABASE_URL"], isolation_level="AUTOCOMMIT")
    with motor.connect() as conexion:
        if conexion.scalar(text("SELECT current_database()")) != "lab6_local":
            sys.exit("Se esperaba la instancia local de LAB 6.")
        if not conexion.scalar(text("SELECT 1 FROM pg_database WHERE datname='lab6_pytest'")):
            conexion.execute(text("CREATE DATABASE lab6_pytest"))
    motor.dispose()
    env["TEST_DATABASE_URL"] = motor.url.set(database="lab6_pytest").render_as_string(hide_password=False)
    # El lifespan de TestClient tampoco debe inicializar las tablas de la aplicación.
    env["DATABASE_URL"] = "sqlite://"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("accion", choices=["db", "api", "test"])
    args = parser.parse_args()
    RUNTIME.mkdir(exist_ok=True)
    os.chdir(ROOT)
    if args.accion == "db":
        preparar_db()
        return
    env = entorno()
    if args.accion == "api":
        comando = ["uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8006"]
    else:
        preparar_pruebas(env)
        comando = ["pytest", "backend/tests", "tests", "-q", "-rs", "--junitxml=.runtime/lab6.xml"]
    sys.exit(subprocess.call([sys.executable, "-m", *comando], env=env))


if __name__ == "__main__":
    main()
