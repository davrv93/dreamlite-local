#!/usr/bin/env bash
# Prepara DreamLite Studio en Mac o Linux (en Windows usa preparar.bat).
#  - Mac Apple Silicon: MFLUX/MLX, copia Q4 de unos 1,5 GB.
#  - Linux: PyTorch + diffusers en .venv (GPU NVIDIA si hay, si no CPU), unos 5 GB de pesos.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH" HF_HUB_DISABLE_TELEMETRY=1

if ! command -v uv >/dev/null; then
  echo 'Instalando uv (gestor de Python de Astral, https://docs.astral.sh/uv/)...'
  if command -v curl >/dev/null; then curl -LsSf https://astral.sh/uv/install.sh | sh
  else wget -qO- https://astral.sh/uv/install.sh | sh; fi
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

libre_gb() { df -Pk . | awk 'NR==2 {printf "%d", $4/1048576}'; }
mkdir -p models

if [[ $(uname -s) == Darwin && $(uname -m) == arm64 && "${DREAMLITE_MOTOR:-mlx}" == mlx ]]; then
  uv tool install --upgrade mflux
  if ! command -v mflux-generate-dreamlite >/dev/null; then
    uv tool install --force 'git+https://github.com/mflux-community/mflux.git'
  fi
  if [[ ! -d models/dreamlite-mobile-q4 ]]; then
    echo 'Primera descarga: unos 5 GB. Se guardara una copia Q4.'
    mflux-save --model dreamlite-mobile -q 4 --path "$PWD/models/dreamlite-mobile-q4"
  else echo 'El directorio de pesos existe. Si la preparacion anterior fallo, renombralo y vuelve a ejecutar.'; fi
  echo 'Listo. Ahora: bash iniciar.sh'
  exit 0
fi

if [[ $(uname -s) == Darwin && $(uname -m) != arm64 ]]; then
  echo 'Mac Intel no esta soportado: PyTorch ya no publica versiones para Mac Intel. Usa un Mac Apple Silicon, Windows o Linux.'
  exit 1
fi

# Linux: PyTorch
if [[ $(libre_gb) -lt 9 ]]; then
  echo "Aviso: quedan $(libre_gb) GB libres. Hacen falta unos 9 GB (5 GB de pesos y PyTorch)."
  read -r -p '¿Seguir de todos modos? (s/n) ' ok; [[ $ok == s ]] || exit 1
fi
uv venv --python 3.12 --allow-existing .venv
# --torch-backend=auto elige solo el PyTorch con CUDA si hay GPU NVIDIA, o el de CPU (mas liviano) si no
uv pip install --python .venv/bin/python --torch-backend=auto -r requisitos.txt
.venv/bin/python -c "import torch; print('PyTorch', torch.__version__, '| GPU NVIDIA:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'no, se usara la CPU')"
echo 'Descargando pesos (unos 5 GB, solo la primera vez)...'
.venv/bin/hf download carlofkl/DreamLite-mobile --revision diffusers \
  --local-dir models/dreamlite-mobile-diffusers --exclude README.md --exclude .gitattributes
echo 'Listo. Ahora: bash iniciar.sh'
