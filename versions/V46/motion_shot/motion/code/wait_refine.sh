#!/bin/sh
# After the strike test is written, runs the second-pass test (last step at 480x832 over the 320x576 King clip).
cd /home/claude/x/motion
while [ ! -s out/t4_king_strike_320_sheet.jpg ]; do sleep 10; done
sleep 3
/home/claude/x/draw/bin/python code/wan.py jobs/t6_refine.json > out/t6.log 2>&1
