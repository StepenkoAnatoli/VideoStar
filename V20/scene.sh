set -eu
blender -b -t 5 --python-exit-code 1 -P stage.py -- "$1"
for file in inspect_scene performance; do
 blender -b -t 3 --python-exit-code 1 "work/$1/$1.blend" -P "$file.py"
done
python boards.py "$1"
