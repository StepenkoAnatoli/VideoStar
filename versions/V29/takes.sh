set -eu
bash shoot.sh "$1" "$2" 432 3 0 95
python finish.py "$2" 0 95
