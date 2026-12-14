set -eu
bash render.sh "$1"
python film.py "$1"
python audit.py "$1-V23.mp4"
python stability.py "$1-V23.mp4"
if [ "$1" != Glaze ];then python hear.py "$1-V23.mp4";fi
