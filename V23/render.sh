set -eu
bash light.sh "$1"
python plates.py "$1"
