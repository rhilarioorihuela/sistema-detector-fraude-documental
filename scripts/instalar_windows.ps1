# CAPA: Transversal · operación (instalación en Windows)
# ForenseDOC · instalación nativa en Windows (sin Docker) con PyTorch CUDA 12.8.
# Uso:  powershell -ExecutionPolicy Bypass -File scripts\instalar_windows.ps1  [-Cpu]
param([switch]$Cpu)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

function Buscar-Python {
    foreach ($c in @('py -3.11', 'py -3.12', 'python')) {
        $partes = $c.Split(' ')
        try {
            $v = & $partes[0] @($partes[1..9] | Where-Object { $_ }) -c "import sys; print(sys.version_info[:2] >= (3,10) and sys.version_info[:2] <= (3,12))" 2>$null
            if ($v -eq 'True') { return $partes }
        } catch {}
    }
    return $null
}

$py = Buscar-Python
if (-not $py) {
    Write-Host "No se encontró Python 3.10-3.12." -ForegroundColor Red
    Write-Host "Instálelo con:  winget install -e --id Python.Python.3.11   (luego abra una terminal nueva)"
    exit 1
}
Write-Host "Python: $($py -join ' ')"

if (-not (Test-Path .venv)) { & $py[0] @($py[1..9] | Where-Object { $_ }) -m venv .venv }
$vpy = Join-Path $raiz '.venv\Scripts\python.exe'
& $vpy -m pip install --upgrade pip wheel

$indice = if ($Cpu) { 'https://download.pytorch.org/whl/cpu' } else { 'https://download.pytorch.org/whl/cu128' }
Write-Host "Instalando PyTorch desde $indice (unos 3 GB con CUDA)..." -ForegroundColor Cyan
& $vpy -m pip install torch==2.7.1 torchvision==0.22.1 --index-url $indice
& $vpy -m pip install -r requirements.txt
& $vpy -m pip install --no-deps "rapidocr_onnxruntime==1.4.4"   # OCR de comprobantes (sin reemplazar opencv-headless)
try { & $vpy -m pip install "jpegio>=0.4" } catch { Write-Host "jpegio no disponible: la DCT se recalcula por bloques." -ForegroundColor Yellow }

Write-Host "`nComprobando GPU..." -ForegroundColor Cyan
& $vpy -c "import sys; sys.path.insert(0,'.'); from capa4.modulo3_detector import info_dispositivo; import json; print(json.dumps(info_dispositivo('auto'), indent=2, ensure_ascii=False))"

Write-Host "`nListo. Inicie con:  scripts\iniciar_windows.ps1" -ForegroundColor Green
