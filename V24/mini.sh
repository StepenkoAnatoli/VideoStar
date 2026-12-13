set -eu
blender -b -t 8 --python-exit-code 1 -P miniature.py -- "$1"
