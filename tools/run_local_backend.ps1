param(
    [string]$Python = "python",
    [int]$Port = 8000
)
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$env:LAB5_LOCAL_ML = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$repoRoot;$repoRoot/backend"
$env:YOLO_CONFIG_DIR = Join-Path $repoRoot ".runtime"
$env:UPLOAD_DIR = Join-Path $repoRoot ".runtime/uploads"
$env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
# Un solo worker: los registros temporales no se comparten entre procesos.
& $Python -m uvicorn app.main:app --host 127.0.0.1 --port $Port --workers 1
exit $LASTEXITCODE
