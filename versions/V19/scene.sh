set -eu
python speech.py "$1"
blender -b -t 5 --python-exit-code 1 -P stage.py -- "$1"
blender -b -t 5 --python-exit-code 1 "work/$1/$1.blend" -P inspect_scene.py
