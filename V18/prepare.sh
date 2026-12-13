set -eu
n=$1
blender -b -t 7 --python-exit-code 1 -P stage.py -- "$n"
blender -b work/$n/$n.blend -t 7 --python-exit-code 1 -P bounce.py
python board.py "$n"
python preview.py "$n"
