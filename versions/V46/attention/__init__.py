"""Attention rules as working code: checks on a finished film, checks on a shot list before anything is
drawn, and short notes for whoever directs. All three read rules.json, so advice and checks agree.

V45's director (its flash check, sound files) is used by path, as V46's comic package uses it.
"""
import os
import sys

V45 = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "V45")
if V45 not in sys.path:
    sys.path.append(V45)
