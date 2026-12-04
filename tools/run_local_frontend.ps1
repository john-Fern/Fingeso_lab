param([int]$Port = 5173)
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$env:VITE_USE_MOCK = "false"
$env:VITE_API_URL = "http://127.0.0.1:8000"
Push-Location (Join-Path $repoRoot "frontend")
try {
    npm run dev -- --host 127.0.0.1 --port $Port --strictPort
} finally {
    Pop-Location
}
