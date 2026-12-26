#!/bin/sh
V=/tmp/rv/engine/versions/V46-engine-test; . $V/.venv/bin/activate; export BLENDER_USER_RESOURCES=$V/work/blender_user; cd /home/claude/x/mocap; exec nice -n 5 python "$@"
