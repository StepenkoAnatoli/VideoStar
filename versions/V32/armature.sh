set -eu
python export.py "$1"
blender -b -t 5 --factory-startup --python-exit-code 1 -P blender.py -- "$@"
