#!/bin/sh
cd /home/claude/x/motion
/home/claude/x/draw/bin/python code/wan.py jobs/f1_small.json > out/f1.log 2>&1 || exit 1
/home/claude/x/draw/bin/python code/wan.py jobs/f2_refine.json > out/f2.log 2>&1 || exit 1
/home/claude/x/draw/bin/python code/join.py out/f2_doha_figure_480.mp4 out/f2a_480.npy out/f2b_480.npy >> out/f2.log 2>&1
