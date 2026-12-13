#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
if [ -e work ]; then echo "Use a fresh copy without the production work folder"; exit 1; fi
python models.py
python voices.py Tram Star Scoop StarPlus
for n in Tram Star Scoop StarPlus; do
    python score.py "$n"
    bash scene.sh "$n"
    blender -b "work/$n/$n.blend" -t 3 --python-exit-code 1 -P contact.py
    python board.py "$n"
    python preview.py "$n"
    bash light.sh "$n"
    python plates.py "$n"
    if [ "$n" = StarPlus ]; then
        blender -b work/StarPlus/StarPlus.blend -t 5 --python-exit-code 1 -P close.py
        bash finish.sh
    else
        python film.py "$n"
        python audit.py "$n-V21.mp4"
        python stability.py "$n-V21.mp4"
        if [ "$n" != Scoop ]; then python hear.py "$n-V21.mp4"; fi
    fi
    python verify.py "$n"
done
python -m unittest test_studio
python guide.py
