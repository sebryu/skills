#!/usr/bin/env bash
# Creates the shared output root, the manim and Kokoro TTS venvs, and the Kokoro model files once; safe to re-run.
set -euo pipefail
ROOT="${EXPLAINER_ROOT:-$HOME/Work/explainer-videos}"
for tool in ffmpeg ffprobe; do
  command -v "$tool" >/dev/null || { echo "$tool is required. On macOS, run: brew install ffmpeg" >&2; exit 1; }
done
mkdir -p "$ROOT"
if [ ! -x "$ROOT/.venv/bin/manim" ] || [ ! -x "$ROOT/.venv-tts/bin/python" ] ||
   ! "$ROOT/.venv-tts/bin/python" -c 'import kokoro_onnx, soundfile' >/dev/null 2>&1; then
  command -v uv >/dev/null || { echo "uv is required for setup. On macOS, run: brew install uv" >&2; exit 1; }
fi
if [ ! -x "$ROOT/.venv/bin/python" ]; then
  uv venv -q -p 3.12 "$ROOT/.venv"
fi
if [ ! -x "$ROOT/.venv/bin/manim" ]; then
  uv pip install -q -p "$ROOT/.venv/bin/python" 'manim==0.22.0'
fi
if [ ! -x "$ROOT/.venv-tts/bin/python" ]; then
  uv venv -q -p 3.12 "$ROOT/.venv-tts"
fi
if ! "$ROOT/.venv-tts/bin/python" -c 'import kokoro_onnx, soundfile' >/dev/null 2>&1; then
  uv pip install -q -p "$ROOT/.venv-tts/bin/python" 'kokoro-onnx==0.6.1' 'soundfile==0.14.0'
fi
MODELS="${KOKORO_MODELS:-$ROOT/.models/kokoro}"
mkdir -p "$MODELS"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  if [ ! -s "$MODELS/$f" ]; then
    (
      download="$(mktemp "$MODELS/$f.XXXXXX")"
      trap 'rm -f "$download"' EXIT
      curl -fsSL -o "$download" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"
      mv "$download" "$MODELS/$f"
    )
  fi
done
echo "root=$ROOT manim=$("$ROOT/.venv/bin/python" -c 'import manim;print(manim.__version__)')"
