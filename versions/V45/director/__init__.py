"""VideoStar V41: a director in front of V40's studio.

V40 can tell whether a film is correct. V41 asks first what the film is for, who pays for it and
what it sounds like: a brief and storyboard the owner approves, a spending guard, and a narrator
whose words are checked in the finished mix.

V40's `studio` and V38's `videostar` packages are reused by path, as V40 reuses V38.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V40 = os.path.join(os.path.dirname(ROOT), "V40")
# Appended, not prepended: V40 also has `tests` and `productions`, which must not shadow V41's.
if V40 not in sys.path:
    sys.path.append(V40)
import studio  # noqa: E402,F401  puts V38's videostar package on the path
