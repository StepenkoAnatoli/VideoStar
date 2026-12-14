set -eu
blender -b --factory-startup -Y -t 7 --python-exit-code 1 -P V16/set.py -- "$1"
blender -b -Y "V16/work/$1/$1.blend" --python-exit-code 1 -P V16/inspect_scene.py
