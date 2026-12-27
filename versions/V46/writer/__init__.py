"""The script writer: from one sentence of the owner to a few finished scripts to choose from.

It exists because two films in a row were well made and about the wrong thing. The writer therefore
starts from what the owner said about the subject (subjects/NAME.json), says the request back in one
sentence, looks for true moments of the audience, finds ideas of different kinds, writes the best three
in full, and lets a reader who knows nothing say what each one is about. Pictures come later.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_V45 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "V45")
if _V45 not in sys.path:
    sys.path.append(_V45)
