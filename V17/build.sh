#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ -d work ]; then echo "Use a fresh working copy or move work/ to preserve plates." >&2; exit 1; fi
for n in Factory Pip Vault; do
  blender -b -t 8 --python-exit-code 1 -P stage.py -- "$n"
  python board.py "$n"
  python preview.py "$n"
  python geometry.py "$n"
  python score.py "$n"
done
python revise.py
for n in Factory Pip Vault PipPlus; do
  python plates.py "$n"
  bash encode.sh "$n"
done
python audit.py *-V17.mp4
