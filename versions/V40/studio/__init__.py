"""VideoStar V40: a code-first studio.

Scenes are code (Three.js and HTML in headless Chromium), rendered frame by frame on a
virtual clock with per-frame telemetry. The studio watches the result, checks motion and
physics, and re-renders only the shots that changed.

V38's `videostar` package (probe, frame decoding, procedural audio, mastering) is reused
from ../V38, following the repository rule that later versions reach earlier ones by path.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V38 = os.path.join(os.path.dirname(ROOT), "V38")
# Appended, not prepended: V38 also has a `tests` package, which must not shadow V40's.
if V38 not in sys.path:
    sys.path.append(V38)
