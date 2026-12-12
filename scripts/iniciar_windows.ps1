# CAPA: Transversal · operación (arranque en Windows)
# ForenseDOC · inicia el servidor en http://localhost:8000 (SQLite en datos\forensedoc.db)
param([int]$Puerto = 8000)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$vpy = Join-Path $raiz '.venv\Scripts\python.exe'
if (-not (Test-Path $vpy)) { Write-Host "Ejecute primero scripts\instalar_windows.ps1" -ForegroundColor Red; exit 1 }
if (Test-Path datos\CREDENCIALES_INICIALES.txt) {
    Write-Host "Credenciales iniciales del administrador en: datos\CREDENCIALES_INICIALES.txt" -ForegroundColor Yellow
}
Start-Job { Start-Sleep 4; Start-Process "http://localhost:$using:Puerto" } | Out-Null
& $vpy -m uvicorn backend.app.main:app --host 127.0.0.1 --port $Puerto
