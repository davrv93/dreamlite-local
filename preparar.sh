#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then echo 'Se requiere Mac Apple Silicon para esta version MLX.'; exit 1; fi
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then echo 'Instala uv: brew install uv (o https://docs.astral.sh/uv/getting-started/installation/)'; exit 1; fi
uv tool install --upgrade mflux
if ! command -v mflux-generate-dreamlite >/dev/null; then
  uv tool install --force 'git+https://github.com/mflux-community/mflux.git'
fi
mkdir -p models
if [[ ! -d models/dreamlite-mobile-q4 ]]; then
  echo 'Primera descarga: unos 5 GB. Se guardara una copia Q4.'
  mflux-save --model dreamlite-mobile -q 4 --path "$PWD/models/dreamlite-mobile-q4"
else echo 'El directorio de pesos existe. Si la preparacion anterior fallo, renombralo y vuelve a ejecutar.'; fi
