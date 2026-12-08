#!/usr/bin/env bash
# Usage: new_project.sh <slug>  -> scaffolds $ROOT/<slug> from the templates.
set -euo pipefail
ROOT="${EXPLAINER_ROOT:-$HOME/Work/explainer-videos}"
SLUG="${1:?usage: new_project.sh <slug>}"
DIR="$ROOT/$SLUG"
[ -e "$DIR" ] && { echo "error=exists dir=$DIR" >&2; exit 1; }
TPL="$(cd "$(dirname "$0")/../templates" && pwd)"
mkdir -p "$DIR/audio"
cp "$TPL/narration.json" "$TPL/scene.py" "$DIR/"
echo "dir=$DIR"
