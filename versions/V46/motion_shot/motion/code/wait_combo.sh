#!/bin/sh
# Waits for the painted key frames, then runs the strike test and the combined (depth + painted keys + reference) clip.
cd /home/claude/x/motion
while [ ! -s paint/walk_first.png ] || [ ! -s paint/walk_last.png ]; do sleep 10; done
sleep 5
/home/claude/x/draw/bin/python - <<'PY'
import json, os
j = json.load(open("jobs/t5_combo.json"))
if os.path.exists("paint/walk_mid.png"):
    j[0]["keys"] = {"32": "/home/claude/x/motion/paint/walk_mid.png"}
json.dump(j, open("jobs/t5_combo.json", "w"), indent=1)
PY
/home/claude/x/draw/bin/python code/wan.py jobs/t5_combo.json > out/t5.log 2>&1
/home/claude/x/draw/bin/python code/wan.py jobs/t4_strike.json > out/t4.log 2>&1
