set -eu
blender -b "work/$1/$1.blend" -t 4 --python-exit-code 1 -P bounce.py
python grade.py "$1"
