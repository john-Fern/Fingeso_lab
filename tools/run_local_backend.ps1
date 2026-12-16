param([string]$Python = "python")
$ErrorActionPreference = "Stop"
& $Python (Join-Path $PSScriptRoot "lab6.py") api
exit $LASTEXITCODE
