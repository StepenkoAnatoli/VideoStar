"""VideoStar V41 command line. Run from versions/V41.

  python -m director brief check|board|approve BRIEF     the story, before any picture
  python -m director spend BOOK quote PLAN | approve | reserve JOB | settle JOB | release JOB |
                                accept-test | show       the money, before any paid job
  python -m director sound SOUND --out DIR               narrator, score, mix and the listening check
"""
from __future__ import annotations
import argparse, json, os, sys
from . import brief, soundtrack, spend, voice
from .files import load, publish


def _yes(p) -> None:
    p.add_argument("--by", required=True, help="who said yes")
    p.add_argument("--words", required=True, help="what they said, word for word")


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m director")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("brief").add_subparsers(dest="do", required=True)
    b.add_parser("check").add_argument("brief")
    p = b.add_parser("board"); p.add_argument("brief"); p.add_argument("-o", "--out")
    p = b.add_parser("approve"); p.add_argument("brief"); _yes(p)
    s = sub.add_parser("spend"); s.add_argument("book")
    s = s.add_subparsers(dest="do", required=True)
    s.add_parser("quote").add_argument("plan")
    p = s.add_parser("approve"); p.add_argument("limit"); _yes(p)
    s.add_parser("reserve").add_argument("job")
    p = s.add_parser("settle"); p.add_argument("job"); p.add_argument("charged")
    p = s.add_parser("release"); p.add_argument("job"); p.add_argument("--why", required=True)
    s.add_parser("accept-test").add_argument("--why", required=True)
    s.add_parser("show")
    p = sub.add_parser("sound"); p.add_argument("sound"); p.add_argument("--out", default="work/sound")
    p.add_argument("--models", default=os.environ.get("VOICE_MODELS", "models"), help="the folder with the voice's files")
    p.add_argument("--no-listen", action="store_true", help="skip the recogniser; the report will say so")
    return ap


def _brief(a) -> int:
    if a.do == "approve":
        rec = brief.approve(a.brief, a.by, a.words)
        print(f"approved by {rec['by']}: {rec['brief_sha256'][:12]}")
        return 0
    b = load(a.brief)
    errs = brief.validate(b)
    if errs:
        print("\n".join(errs))
        return 1
    if a.do == "board":
        out = a.out or os.path.splitext(a.brief)[0] + ".board.html"
        publish(out, brief.board(b))
        print(out)
        return 0
    why = brief.approved(a.brief)
    print("brief OK" + (f"; {why}" if why else "; approved"))
    return 0


def _spend(a) -> int:
    book = spend.Book(a.book)
    if a.do == "quote":
        q = book.quote(load(a.plan))
        print(f"{q['total']} {q['currency']} for {len(q['jobs'])} jobs, at prices from {q['price_source']} on {q['priced_on']}")
        return 0
    if a.do == "approve":
        book.approve(a.limit, a.by, a.words)
    elif a.do == "reserve":
        book.reserve(a.job)
    elif a.do == "settle":
        book.settle(a.job, a.charged)
    elif a.do == "release":
        book.release(a.job, a.why)
    elif a.do == "accept-test":
        book.accept_test(a.why)
    print(json.dumps(book.summary(), indent=1))
    return 0


def _sound(a) -> int:
    spec = load(a.sound)
    script = spec.get("script")
    rep = soundtrack.make(spec, a.out, voice.kokoro(a.models) if script else None,
                          voice.whisper() if script and not a.no_listen else None)
    print(f"{rep['master']}: {rep['duration']:g} s, {len(rep['lines'])} lines spoken")
    if not rep["listened"]:
        print("the mix was NOT listened to: nothing says its words can be heard")
    for p in rep["lost"]:
        print(f"  {p['t']:.2f}s {p['line']}: said {p['said']!r}, heard {p['heard']!r}")
    return 1 if rep["lost"] else 0


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        return {"brief": _brief, "spend": _spend, "sound": _sound}[a.cmd](a)
    except (ValueError, spend.Refused, FileNotFoundError) as e:
        print(f"{a.cmd}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
