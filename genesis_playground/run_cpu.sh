#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
D="${GENESIS_PLAYGROUND_HOME:-$HOME/.venvs/genesis-playground}"
export UV_PYTHON_INSTALL_DIR="$D/python" UV_CACHE_DIR="$D/cache" UV_CONCURRENT_DOWNLOADS=2 UV_CONCURRENT_INSTALLS=2
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMBA_NUM_THREADS=2 CUDA_VISIBLE_DEVICES="" PYTHONNOUSERSITE=1
uv="$D/tools/bin/uv"
py="$D/venv/bin/python"
if [ ! -x "$uv" ]; then
    mkdir -p "$D"
    python3 -m pip install --no-cache-dir --target "$D/tools" uv
fi
if [ ! -x "$py" ]; then
    "$uv" venv --python 3.12 "$D/venv"
fi
# Explicitly install the tested CPU-only list rather than the Linux batch-renderer dependencies.
"$uv" pip install --python "$py" --no-deps --index-url https://download.pytorch.org/whl/cpu "$(grep '^torch==' requirements-cpu.txt)"
"$uv" pip install --python "$py" --no-deps -r requirements-cpu.txt
case "${1:-drop}" in
    drop) exec "$py" -u drop.py ;;
    pilot) exec "$py" -u simulate.py --pilot ;;
    viewer) exec "$py" -u viewer.py ;;
    impact) exec "$py" -u simulate.py ;;
    *) echo "Usage: bash run_cpu.sh [drop|pilot|impact|viewer]" >&2; exit 2 ;;
esac
