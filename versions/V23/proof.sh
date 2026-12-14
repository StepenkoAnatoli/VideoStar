set -eu
bash scene.sh "$1"
python board.py "$1"
python preview.py "$1"
