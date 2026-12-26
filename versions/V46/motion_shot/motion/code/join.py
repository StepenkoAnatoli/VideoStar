"""Join clips saved by wan.py (their .npy frames) into one; the first frame of each later clip repeats the last of the one before and is dropped.
    python join.py out.mp4 a.npy b.npy ...
"""
import sys, numpy as np
sys.path.insert(0, "/home/claude/x/motion/code")
import wan
parts = [np.load(p) for p in sys.argv[2:]]
wan.save(np.concatenate([parts[0]] + [p[1:] for p in parts[1:]]), sys.argv[1]); print(sys.argv[1], sum(len(p) for p in parts) - len(parts) + 1, "frames")
