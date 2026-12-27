#!/bin/sh
# Figure-only layer on green: waits for the coordinator's OK file, then 65 frames at 320x576 (all five painted keys),
# then the last step again at 480x864 in two halves that share the middle key, then one joined clip.
cd /home/claude/x/motion
while [ ! -e /home/claude/x/street/keys/OK ]; do sleep 10; done
for i in 0001 0017 0033 0049 0065; do [ -s /home/claude/x/street/keys/k_$i.png ] || { echo "missing key $i"; exit 1; }; done
[ "$(ls /home/claude/x/street/fig | grep -c '^dc_')" -ge 65 ] || { echo "fewer than 65 dc_ frames"; exit 1; }
[ -s w/emb/doha_green.pt ] || { echo "prompt not encoded"; exit 1; }
/home/claude/x/draw/bin/python code/wan.py jobs/f1_small.json > out/f1.log 2>&1 || exit 1
/home/claude/x/draw/bin/python code/wan.py jobs/f2_refine.json > out/f2.log 2>&1 || exit 1
/home/claude/x/draw/bin/python code/join.py out/f2_doha_figure_480.mp4 out/f2a_480.npy out/f2b_480.npy >> out/f2.log 2>&1
