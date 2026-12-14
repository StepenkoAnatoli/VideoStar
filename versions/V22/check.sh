set -eu
blender -b "work/$1/$1.blend" -t 3 --python-exit-code 1 -P kinematics.py
