#!/bin/bash
# Run from any directory in a checkout with V18/fonts.
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
if [ -e work ]; then echo "Existing work folder. Use a fresh copy." >&2; exit 1; fi
for n in Wish Comet Reef WishPlus; do
    bash scene.sh "$n"
    blender -b "work/$n/$n.blend" -t 2 --python-exit-code 1 -P performance.py
    python boards.py "$n"
    python score.py "$n"
    python preview.py "$n"
    bash light.sh "$n"
    python plates.py "$n"
    if [ "$n" = WishPlus ]; then
        blender -b work/WishPlus/WishPlus.blend -t 5 --python-exit-code 1 -P close.py
        bash final.sh
    else
        bash finish.sh "$n"
        python verify.py "$n"
    fi
done
python -m unittest test_direction
python comparison.py
python guide.py
