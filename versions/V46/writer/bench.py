"""python -m writer.bench SUBJECT --reader MODEL SCRIPT.json ...

A stranger meets each script and the answers are printed. The two scripts in bench/ have a verdict from the owner:
one_number (refused: it is not about what the product does) and manage (approved as words, found too weak once it was a
film). A reader that finds nothing wrong with the first is no use for the others."""
import argparse
import json
import os
import sys
from . import __main__ as command, checks, prompts, room

MUST = ["It is an AI.", "It is for someone who runs a business, and helps to manage it.", "It is still being built: it cannot be used yet."]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m writer.bench", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("subject"); p.add_argument("scripts", nargs="+"); p.add_argument("--reader", required=True); p.add_argument("--folder", default="work/bench")
    p.add_argument("--must", action="append", help="what a stranger must be able to say; may be given several times")
    a = p.parse_args(argv)
    a.key_env = a.price_in = a.price_out = None
    s = room.subject(a.subject)
    r = room.Room(a.folder, "bench", s, command.model("hand", "brain", a, p), command.model(a.reader, "reader", a, p))
    for path in a.scripts:
        with open(path, encoding="utf-8") as f:
            script = json.load(f)
        x = r.read(os.path.splitext(os.path.basename(path))[0], script, {"must_get": a.must or MUST})
        print(f"\n{script['title']}\n  about: {x['about']}\n  sells: {x['sells']}\n  best: {x['best']}")
        for kind, found in (("fault", checks.script(script, s)[0]), ("", r.problems(script, x))):
            [print(f"  - {kind + ': ' if kind else ''}{f}") for f in found]
    return 0


if __name__ == "__main__":
    sys.exit(main())
