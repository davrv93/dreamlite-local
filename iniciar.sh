#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
# Mac Apple Silicon usa MFLUX con el python3 del sistema; Linux, el .venv de PyTorch
if [[ -x .venv/bin/python && ! ( $(uname -s) == Darwin && $(uname -m) == arm64 && "${DREAMLITE_MOTOR:-mlx}" == mlx ) ]]; then
  exec .venv/bin/python server.py
fi
exec python3 server.py
