"""python -m attention COMMAND   (run in versions/V46)

  film FILM.mp4 [--cues SHEET.json] [--stems DIR] [--out REPORT.md]   check a finished film
  plan SHEET.json [--out REPORT.md]                                   check a shot list before it is drawn
  notes hook|shots|sound|editing|posting                              what to tell the director at that step

Exit code: 0 no faults, 1 faults, 2 the command or its files are wrong.
"""
from __future__ import annotations
import argparse
import os
import subprocess
import sys


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m attention", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f, p, n = sub.add_parser("film"), sub.add_parser("plan"), sub.add_parser("notes")
    f.add_argument("path"); f.add_argument("--cues"); f.add_argument("--stems"); f.add_argument("--out")
    p.add_argument("path"); p.add_argument("--out")
    n.add_argument("step")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "notes":
            from .notes import notes
            print(notes(a.step))
            return 0
        if a.cmd == "film":
            from .measure import film
            rep = film(a.path, a.cues, a.stems)
        else:
            from .plan import check
            rep = check(a.path)
        text = rep.markdown(os.path.basename(a.path))
        if a.out:
            with open(a.out, "w", encoding="utf-8") as g:
                g.write(text)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print(f"attention: {e}", file=sys.stderr)
        return 2
    print(text)
    return 1 if rep.faults else 0


if __name__ == "__main__":
    sys.exit(main())
