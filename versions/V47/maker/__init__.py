"""The maker: one tool from one sentence, or a script, to a finished film, with two stops for the owner.

    his sentence -> three scripts -> STOP 1: he chooses the words
    -> a shot list -> paintings  -> STOP 2: he says yes to the pictures
    -> voices -> times -> sound -> shots -> film -> checks -> somebody looks at it

A film is a folder anywhere on disk. Every step writes down what it was made from, so a stopped run goes
on where it stopped, and a change makes again only what depends on it (folder.py).

The script writer and the attention rules are V46's, and the music, voices and flash check V45's, used by path.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERSIONS = os.path.dirname(os.path.dirname(HERE))
FONTS = os.path.join(os.path.dirname(HERE), "fonts")
for _v in ("V46", "V45"):
    if os.path.join(VERSIONS, _v) not in sys.path:
        sys.path.append(os.path.join(VERSIONS, _v))
import director  # noqa: E402,F401  (V45: puts V40's studio and V38's videostar on the path)
