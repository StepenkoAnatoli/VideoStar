#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
if [ -e work ]; then echo "Use a fresh copy without a work directory"; exit 1; fi
rm -f pickup.json
python models.py
python voices.py Glow Fold Snow GlowPlus
for n in Glow Fold Snow GlowPlus; do
    python score.py "$n"
    bash scene.sh "$n"
    if [ "$n" = GlowPlus ]; then python repair.py; fi
    bash pre.sh "$n"
    if [ "$n" = GlowPlus ]; then
        blender -b -t 5 --python-exit-code 1 work/GlowPlus/GlowPlus.blend -P close.py
        python plates.py GlowPlus
        bash correct.sh
        bash final.sh
    else
        python plates.py "$n"
        bash finish.sh "$n"
    fi
done
python audition.py
python hear.py work/Listening/A.wav work/Listening/B.wav work/GlowPlus/mix.wav
python delivery.py
python comparison.py
python -m unittest test_studio
python guide.py
