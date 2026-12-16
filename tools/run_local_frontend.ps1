param([int]$Port = 5176)
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$env:VITE_USE_MOCK = "false"
$env:VITE_API_URL = "http://127.0.0.1:8006"
Push-Location (Join-Path $repoRoot "frontend")
try {
    npm run dev -- --host 127.0.0.1 --port $Port --strictPort
} finally {
    Pop-Location
}
