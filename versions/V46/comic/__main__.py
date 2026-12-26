"""python -m comic COMMAND STORY.json [...]   (run in versions/V46)

  still STORY SHOT SECONDS OUT.jpg   one frame of a shot, to look at before a render
  shot  STORY SHOT [SHOT ...]        render shots to out/shots/ (all of them with no SHOT named)
  page  STORY                        the comic page: out/page.png, out/panels/
  voice STORY                        speak the lines: out/voice/
  sound STORY                        effects, music, mix and master: out/sound/master.wav, and listen to it
  film  STORY                        join shots and sound: out/film.mp4
  check STORY                        flashes, loudness, length, the attention rules: out/checks.json; exit code 1 if anything is at fault
  sheet STORY                        the frame sheet: out/sheet.jpg
"""
from __future__ import annotations
import os
import sys
import cv2
from . import art, film, fx, spec as specs

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("COMIC_OUT", os.path.join(HERE, "out"))


def load(path: str) -> dict:
    from . import soundfx
    return specs.load(path, painters=art.PAINTERS, layers=fx.LAYERS, posts=fx.POST, sounds=soundfx.SOUNDS)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, story, rest = argv[0], load(argv[1]), argv[2:]
    if cmd == "still":
        shot = next(s for s in specs.timeline(story) if s["id"] == rest[0])
        cv2.imwrite(rest[2], film.frame(story, shot, float(rest[1]), talk=film.mouths(OUT), words=film.captions(story, OUT)))
    elif cmd == "shot":
        for name in rest or [s["id"] for s in story["shots"]]:
            print(film.render_shot(story, name, OUT), flush=True)
    elif cmd == "page":
        from . import page
        print(page.make(story, OUT))
    elif cmd == "voice":
        from . import voices
        print(voices.make(story, OUT))
    elif cmd == "sound":
        from . import mixdown
        print(mixdown.make(story, OUT))
    elif cmd == "film":
        wav = os.path.join(OUT, "sound", "master.wav")
        print(film.assemble(story, OUT, wav if os.path.exists(wav) else None, os.path.join(OUT, "film.mp4")))
    elif cmd == "check":
        from . import review
        rep = review.check(story, OUT)
        print(rep)
        return 1 if rep["faults"] or rep["rules"]["faults"] else 0
    elif cmd == "sheet":
        from . import review
        print(review.sheet(story, OUT))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
