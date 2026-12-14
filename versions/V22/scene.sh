set -eu
blender -b -t 6 --python-exit-code 1 -P stage.py -- "$1"
blender -b "work/$1/$1.blend" -t 4 --python-exit-code 1 -P inspect_scene.py
