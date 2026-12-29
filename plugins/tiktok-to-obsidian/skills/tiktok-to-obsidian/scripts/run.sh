#!/bin/bash
# Usage: run.sh <script.py> <vault> [args...]
# Runs a script in a throwaway uv environment with everything it needs.
# With an NVIDIA GPU (whisper.device = cuda or auto), CUDA 12 libraries are added so faster-whisper can use it;
# without one, everything runs on the CPU.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
command -v uv >/dev/null || { echo "Install uv first: https://docs.astral.sh/uv/"; exit 1; }
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first"; exit 1; }

PKGS=(--with 'yt-dlp[default,curl-cffi]' --with secretstorage --with faster-whisper --with rapidocr_onnxruntime --with numpy)
if command -v nvidia-smi >/dev/null 2>&1; then
  PKGS+=(--with nvidia-cublas-cu12 --with 'nvidia-cudnn-cu12==9.*')
fi

VAULT="$2"
[ -d "$VAULT" ] || { echo "Usage: run.sh <script.py> <vault> [args...] (no such vault: $VAULT)"; exit 1; }
VAULT="$(cd "$VAULT" && pwd)"
SCRIPT="$DIR/$1"
shift 2

exec uv run --quiet "${PKGS[@]}" bash -c '
LIBS=$(python -c "
try:
    import nvidia, os
    print(\":\".join(os.path.join(p, s, \"lib\") for p in nvidia.__path__ for s in (\"cublas\", \"cudnn\") if os.path.isdir(os.path.join(p, s))))
except ImportError:
    print(\"\")
")
export LD_LIBRARY_PATH="$LIBS${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec python -I "$@"' run.sh "$SCRIPT" "$VAULT" "$@"
