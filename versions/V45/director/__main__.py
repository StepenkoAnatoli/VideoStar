"""VideoStar V45 command line. Run from versions/V45.

  python -m director brief check|board|approve BRIEF     the story, before any picture
  python -m director spend BOOK quote PLAN | approve | reserve JOB | settle JOB | release JOB |
                                accept-test | show       the money, before any paid job
  python -m director sound SOUND --out DIR               narrator, score, mix and the listening check
  python -m director shots prompts|plan SHOTS            prompts for a video model, and what they cost
  python -m director receive MEDIA TAKE FILE             take a finished clip into the film
  python -m director stills FILM                         one full-size frame of every shot, first
  python -m director cut FILM --tier preview|draft|final the film, with its checks
  python -m director watch pack VIDEO DIR | tally DIR BRIEF   would anyone keep watching?
"""
from __future__ import annotations
import argparse, json, os, sys
from . import brief, checks, cut, soundtrack, spend, takes, voice, watch
from .files import load, publish


def _yes(p) -> None:
    p.add_argument("--by", required=True, help="who said yes")
    p.add_argument("--words", required=True, help="what they said, word for word")


def _voice(p) -> None:
    p.add_argument("--models", default=os.environ.get("VOICE_MODELS", "models"), help="the folder with the voice's files")
    p.add_argument("--voice-engine", choices=["kokoro", "edge"], default="kokoro", help="TTS engine for spoken scripts")
    p.add_argument("--no-listen", action="store_true", help="skip the recogniser; the report will say so")


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m director")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("brief").add_subparsers(dest="do", required=True)
    b.add_parser("check").add_argument("brief")
    p = b.add_parser("board"); p.add_argument("brief"); p.add_argument("-o", "--out")
    p = b.add_parser("approve"); p.add_argument("brief"); _yes(p)
    p.add_argument("--board", required=True, help="the storyboard's code, from the page the owner saw")
    s = sub.add_parser("spend"); s.add_argument("book")
    s = s.add_subparsers(dest="do", required=True)
    s.add_parser("quote").add_argument("plan")
    p = s.add_parser("approve"); p.add_argument("limit"); _yes(p)
    s.add_parser("reserve").add_argument("job")
    p = s.add_parser("settle"); p.add_argument("job"); p.add_argument("charged")
    p = s.add_parser("release"); p.add_argument("job"); p.add_argument("--why", required=True)
    s.add_parser("accept-test").add_argument("--why", required=True)
    s.add_parser("show")
    p = sub.add_parser("sound"); p.add_argument("sound"); p.add_argument("--out", default="work/sound"); _voice(p)
    p = sub.add_parser("shots"); p.add_argument("do", choices=["prompts", "plan"]); p.add_argument("shots")
    p = sub.add_parser("receive"); p.add_argument("media"); p.add_argument("take"); p.add_argument("file")
    p.add_argument("--seconds", type=float, help="the length that was ordered")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--book", help="the spending book the job is in"); g.add_argument("--source", help="where a clip nobody paid for is from")
    p = sub.add_parser("stills"); p.add_argument("film"); p.add_argument("--out", default="work/stills")
    p = sub.add_parser("cut"); p.add_argument("film"); p.add_argument("--tier", choices=["preview", "draft", "final"], default="preview")
    p.add_argument("--deliver", choices=["mobile_9x16", "social_long", "youtube_4k", "cinema", "archive"], default=None, help="delivery bitrate preset")
    p.add_argument("--work", default="work"); _voice(p)
    w = sub.add_parser("watch").add_subparsers(dest="do", required=True)
    p = w.add_parser("pack"); p.add_argument("video"); p.add_argument("dir")
    p = w.add_parser("tally"); p.add_argument("dir"); p.add_argument("brief"); p.add_argument("--least", type=int, default=3)
    return ap


def _brief(a) -> int:
    if a.do == "approve":
        rec = brief.approve(a.brief, a.by, a.words, a.board)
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
        print(f"{out}: storyboard {brief.code(b)}")
        return 0
    why = brief.approved(a.brief)
    print("brief OK" + (f"; {why}" if why else "; approved"))
    return 0


def _spend(a) -> int:
    book, stopped = spend.Book(a.book), None
    if a.do == "quote":
        q = book.quote(load(a.plan))
        print(f"{q['total']} {q['currency']} for {len(q['jobs'])} jobs, at prices from {q['price_source']} on {q['priced_on']}"
              + (f"; already sent, and left as they are: {', '.join(q['sent'])}" if q["sent"] else "")
              + (f"; released, so not in this quote until they have a new id: {', '.join(q['released'])}" if q["released"] else ""))
        if q["limit_needed"] != q["total"]:
            print(f"The limit is for the whole book: {q['limit_needed']} covers the {q['used']} used already and every job not sent yet ({', '.join(q['waiting'])})")
        return 0
    if a.do == "approve":
        book.approve(a.limit, a.by, a.words)
    elif a.do == "reserve":
        book.reserve(a.job)
    elif a.do == "settle":
        stopped = book.settle(a.job, a.charged)
    elif a.do == "release":
        book.release(a.job, a.why)
    elif a.do == "accept-test":
        book.accept_test(a.why)
    print(json.dumps(book.summary(), indent=1))
    if stopped:
        print(f"STOPPED: {stopped}", file=sys.stderr)
    return 1 if stopped else 0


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


def _shots(a) -> int:
    shots = load(a.shots)
    print(json.dumps(takes.compile_(shots) if a.do == "prompts" else takes.plan(shots), indent=1, ensure_ascii=False))
    return 0


def _receive(a) -> int:
    rec = takes.receive(a.media, a.take, a.file, a.seconds, spend.Book(a.book) if a.book else None, a.source or "")
    print(f"{a.take}: {rec['width']}x{rec['height']}, {rec['fps']:g} fps, {rec['seconds']:g} s{'' if rec['sound'] else ', silent'}")
    return 0


def _stills(a) -> int:
    print("\n".join(cut.stills(a.film, a.out)))
    return 0


def _cut(a) -> int:
    film = load(a.film)
    script = film.get("sound") and load(cut.films.at(film["sound"])).get("script")
    spk = (voice.edge_tts() if a.voice_engine == "edge" else voice.kokoro(a.models)) if script else None
    out = cut.make(a.film, a.tier, a.work, spk, voice.whisper() if script and not a.no_listen else None, deliver=a.deliver)
    print(f"{out['master']}: {out['seconds']:g} s, {out['frames']} frames")
    print(checks.markdown(out["checks"], film["title"]))
    return 1 if any(f["severity"] == 3 for f in out["checks"]["faults"]) else 0


def _watch(a) -> int:
    if a.do == "pack":
        watch.pack(a.video, a.dir)
        print(f"{a.dir}: give each viewer this folder and QUESTIONS.md, and nothing else")
        return 0
    print(json.dumps(watch.tally(a.dir, load(a.brief), a.least), indent=1, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        return {"brief": _brief, "spend": _spend, "sound": _sound, "shots": _shots, "receive": _receive, "stills": _stills,
                "cut": _cut, "watch": _watch}[a.cmd](a)
    except (ValueError, spend.Refused, FileNotFoundError) as e:
        print(f"{a.cmd}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
