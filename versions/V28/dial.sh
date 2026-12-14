set -eu
bash shot.sh pocket 900 7 1 15 detents detents
python finish.py detents 1 15
