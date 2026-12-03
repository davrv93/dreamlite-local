# Prepara DreamLite Studio en Windows: PyTorch + diffusers en .venv (GPU NVIDIA si hay, si no CPU).
# Se ejecuta con preparar.bat (doble clic). Necesita internet solo esta vez.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:PYTHONIOENCODING = 'utf-8'

function Paso($exe, [string[]]$argumentos) {
  & $exe @argumentos
  if ($LASTEXITCODE -ne 0) { throw "Fallo: $exe $($argumentos -join ' ') (codigo $LASTEXITCODE)" }
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host 'Instalando uv (gestor de Python de Astral, https://docs.astral.sh/uv/)...'
  powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
  $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

try {
  $libre = [math]::Floor((Get-PSDrive $PSScriptRoot.Substring(0, 1)).Free / 1GB)
  if ($libre -lt 9) {
    Write-Host "Aviso: quedan $libre GB libres. Hacen falta unos 9 GB (5 GB de pesos y PyTorch; con GPU NVIDIA, unos 4 GB mas)."
    if ((Read-Host 'Seguir de todos modos? (s/n)') -ne 's') { exit 1 }
  }
} catch { }

New-Item -ItemType Directory -Force models | Out-Null
Paso uv @('venv', '--python', '3.12', '--allow-existing', '.venv')
# --torch-backend=auto elige solo el PyTorch con CUDA si hay GPU NVIDIA, o el de CPU si no
Paso uv @('pip', 'install', '--python', '.venv\Scripts\python.exe', '--torch-backend=auto', '-r', 'requisitos.txt')
Paso '.venv\Scripts\python.exe' @('-c', "import torch; print('PyTorch', torch.__version__, '| GPU NVIDIA:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'no, se usara la CPU')")
Write-Host 'Descargando pesos (unos 5 GB, solo la primera vez)...'
Paso '.venv\Scripts\hf.exe' @('download', 'carlofkl/DreamLite-mobile', '--revision', 'diffusers', '--local-dir', 'models\dreamlite-mobile-diffusers', '--exclude', 'README.md', '--exclude', '.gitattributes')
Write-Host 'Listo. Ahora abre iniciar.bat'
