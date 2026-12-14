#!/bin/bash
set -eu
mkdir -p work
export VOICE_DIR=${VOICE_DIR:-models}
# Set CEL_PY to a Python with pycairo and Pillow.
cel=${CEL_PY:-python}
case "$1" in
 train|final|clay)
    python models.py
    python voices.py "$1"
    ;;
 watch) ;;
 *) echo 'Use train, watch, clay or final'; exit 1;;
esac
case "$1" in
 train) for mode in opening prev full;do "$cel" shoot.py train "$mode";done;;
 final) DIRECTOR=1 "$cel" shoot.py train plus;;
 watch) for mode in opening prev full;do python shoot.py watch "$mode";done;;
 clay)
    bash mini.sh preview
    ffmpeg -y -loglevel error -framerate 2 -pattern_type glob -i 'work/clay/preview*.png' -vf scale=320:180 -pix_fmt yuv420p work/clayprev.mp4
    bash mini.sh save
    bash mini.sh full;;
esac
python sound.py "$1"
bash finish.sh "$1"
if [ "$1" = final ];then python review.py Final Clean;else python review.py "${1^}";fi
