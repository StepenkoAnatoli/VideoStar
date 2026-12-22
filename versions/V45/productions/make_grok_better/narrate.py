"""Speak this film's lines into vo/, where sound.py looks for them.

  python productions/make_grok_better/narrate.py MODELS      (from versions/V45; MODELS holds the Kokoro files)
"""
import os, sys
sys.path.insert(0, os.getcwd())
from director import sound, voice

LINES = [("elon", "Eelon.", 0.78), ("gpt", "Buy GPT.", 0.80), ("claude", "Or, Claude.", 0.80),
         ("learn", "Let Grok learn everything it knows.", 0.82), ("give", "Give it.", 0.78), ("millions", "Millions... of chips.", 0.80),
         ("review", "Then, have it reviewed.", 0.80), ("indep", "Independently.", 0.76), ("better", "Make Grok better.", 0.76),
         ("happen", "Make it happen.", 0.78)]
speak = voice.kokoro(sys.argv[1])
for name, text, speed in LINES:
    x, rate = speak(text, {"blend": {"am_onyx": 0.6, "bm_george": 0.4}, "speed": speed})
    x = sound.resample(voice.trim(x), rate * 2 ** (-2 / 12), sound.SR)
    sound.write(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vo", name + ".wav"), x / abs(x).max() * 0.9)
