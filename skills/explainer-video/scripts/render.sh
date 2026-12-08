#!/usr/bin/env bash
# Usage: render.sh <project_dir> [l|m|h]  -> <project_dir>/<slug>.mp4 and frames/grid.png contact sheet.
set -euo pipefail
ROOT="${EXPLAINER_ROOT:-$HOME/Work/explainer-videos}"
DIR="$(cd "${1:?usage: render.sh <project_dir> [l|m|h]}" && pwd)"
QUALITY="${2:-h}"
SLUG="$(basename "$DIR")"
cd "$DIR"
PYTHONPATH="$(cd "$(dirname "$0")" && pwd)" "$ROOT/.venv/bin/manim" "-q$QUALITY" --disable_caching scene.py Explainer \
  > render.log 2>&1 || { tail -30 render.log >&2; exit 1; }
OUT="$(ls -t media/videos/scene/*/Explainer.mp4 | head -1)"
cp "$OUT" "$SLUG.mp4"
DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SLUG.mp4")"
rm -rf frames && mkdir frames
inputs=()
for i in 0 1 2 3 4 5 6 7; do
  t="$(python3 -c "print(round($DUR*($i+0.5)/8,2))")"
  ffmpeg -v error -y -ss "$t" -i "$SLUG.mp4" -frames:v 1 -vf scale=960:-1 "frames/f$i.png"
  inputs+=(-i "frames/f$i.png")
done
ffmpeg -v error -y "${inputs[@]}" -filter_complex \
  "[0][1]hstack[a];[2][3]hstack[b];[4][5]hstack[c];[6][7]hstack[d];[a][b][c][d]vstack=inputs=4" frames/grid.png
echo "video=$DIR/$SLUG.mp4 seconds=$DUR contact_sheet=$DIR/frames/grid.png"
