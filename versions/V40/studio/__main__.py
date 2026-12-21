"""VideoStar V40 command line. Run from versions/V40.

  python -m studio concepts BOARD                     validate a concept board
  python -m studio openings BOARD [--tier T]          render each shortlisted opening
  python -m studio pack OUT NAME=VIDEO ... [--judges 3] [--question TEXT]
  python -m studio tally OUT --commitment ID [--legacy | --unanchored]
                                                      unblind the judges' ballots
  python -m studio cut FILM [--tier preview|draft|final] [--work DIR]
                                                      render (cached), join, sound, master, check
  python -m studio watch VIDEO                        picture checks on any video
  python -m studio reference VIDEO [-o CARD]          break a reference clip into techniques
  python -m studio ledger WORK                        what was rendered, reused and spent
"""
from __future__ import annotations
import argparse, json, os, signal, sys
from . import ROOT, checks, concepts, cut, film as filmlib, perception, physics, reference, render, review
from .ledger import Ledger


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m studio")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("concepts"); p.add_argument("board")
    p = sub.add_parser("openings"); p.add_argument("board"); p.add_argument("--tier", default="preview"); p.add_argument("--work", default="work")
    p.add_argument("--fps", type=int, default=30); p.add_argument("--format", default="short")
    p = sub.add_parser("pack"); p.add_argument("out"); p.add_argument("candidates", nargs="+")
    p.add_argument("--judges", type=int, default=3); p.add_argument("--question", default=""); p.add_argument("--frames", type=int, default=6)
    p = sub.add_parser("tally"); p.add_argument("out")
    p.add_argument("--commitment", help="the pack id or commitment recorded when the pack was made")
    p.add_argument("--legacy", action="store_true", help="tally a pack made before version 2")
    p.add_argument("--unanchored", action="store_true", help="tally a version 2 pack with no recorded commitment, against itself only")
    p = sub.add_parser("cut"); p.add_argument("film"); p.add_argument("--tier", default="preview"); p.add_argument("--work", default="work")
    p = sub.add_parser("watch"); p.add_argument("video")
    p = sub.add_parser("reference"); p.add_argument("video"); p.add_argument("-o", "--out")
    p = sub.add_parser("ledger"); p.add_argument("work")
    a = ap.parse_args(argv)

    if a.cmd == "concepts":
        errs = concepts.validate(concepts.load(a.board), ROOT)
        print("\n".join(errs) or "concept board OK")
        return 1 if errs else 0
    if a.cmd == "openings":
        board = concepts.load(a.board)
        errs = concepts.validate(board, ROOT)
        if errs:
            print("\n".join(errs)); return 1
        # The board's budget bounds the openings as a film's budget bounds its cut.
        ledger = Ledger(os.path.join(a.work, "openings", "ledger.json"), board.get("budget"))
        out = {}
        for cid, o in board["openings"].items():
            f = {"title": cid, "format": a.format, "fps": a.fps,
                 "shots": [{"id": cid, "scene": o["scene"], "duration": o["duration"], "params": o.get("params", {})}]}
            r = render.render_shot(ROOT, f, f["shots"][0], a.tier, os.path.join(a.work, "openings"), ledger)
            # Watch each opening before anyone judges it: a flicker or stall found here is a
            # render fault to fix, not a matter of taste for the judges.
            tel = render.load_telemetry(r["telemetry"])
            fw, fh = filmlib.size(f, a.tier)
            seen = perception.watch(r["video"], moving=physics.moving_flags(tel, aspect=fw / fh, width_px=perception.ANALYSIS_WIDTH),
                                    flashes=physics.flash_frames(tel))
            faults = {"pops": len(seen["pops"]), "stalls": len(seen["stalls"]), "flicker": seen["flicker"],
                      "stutter_windows": len(seen["cadence"])}
            out[cid] = {"video": r["video"], "faults": faults}
            took = "reused" if r["cached"] else f"{r['seconds']}s"
            print(f"{cid}: {r['video']} ({took}) {faults}")
        with open(os.path.join(a.work, "openings", "openings.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        return 0
    if a.cmd == "pack":
        cands = dict(c.split("=", 1) for c in a.candidates)
        pub = review.pack(cands, a.out, judges=a.judges, question=a.question, frames=a.frames)
        print(json.dumps(pub, indent=1))
        return 0
    if a.cmd == "tally":
        try:
            res = review.tally(a.out, commitment=a.commitment, legacy=a.legacy, unanchored=a.unanchored)
        except ValueError as e:
            print(f"tally: {e}", file=sys.stderr)
            return 1
        if not a.commitment:
            print("no --commitment given: the pack is checked against itself only", file=sys.stderr)
        print(json.dumps(res, indent=1))
        return 0
    if a.cmd == "cut":
        # One lock from the render to the report, so another cut of the tier cannot replace
        # the master while this one is being checked. The spec is read once the lock is held,
        # and the cut, its telemetry and its check all use that one reading.
        with cut.tier_lock(a.work, a.tier):
            f = cut.load(a.film)
            res = cut.make(f, a.tier, a.work, lock=False)
            tel = cut.film_telemetry(f, res["shots"])
            rep = checks.run(f, res, tel)
            j, m = checks.save(rep, os.path.join(a.work, a.tier), f["title"])
            Ledger(os.path.join(a.work, "ledger.json")).record("check", tier=a.tier, defects=len(rep["defects"]),
                                                              worst=[d["check"] for d in rep["worst"]])
        L = res["loudness"]
        sound = (f"{L['integrated_lufs']} LUFS, range {L['lra_lu']} LU, true peak {L['true_peak_dbtp']} dBTP" if L
                 else "no sound")
        print(f"master: {res['master']}\nrendered: {res['rendered']}  reused: {res['reused']}\nsound: {sound}")
        print(f"{checks.count(len(rep['defects']), 'problem')} ({m})" + ("; fix first:" if rep["worst"] else ""))
        for d in rep["worst"]:
            print(f"  [{d['severity']}] {d['t']:.2f}s {d['shot']} {d['check']}: {d['message']}")
        return 0
    if a.cmd == "watch":
        print(json.dumps(perception.watch(a.video), indent=1))
        return 0
    if a.cmd == "reference":
        card = reference.decompose(a.video)
        text = json.dumps(card, indent=1)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        print(text)
        return 0
    if a.cmd == "ledger":
        L = Ledger(os.path.join(a.work, "ledger.json"))
        print(json.dumps(L.summary(), indent=1))
        return 0
    return 2


def _exit_on_sigterm(signum, frame):
    # unwind like Ctrl+C, so a render in progress is stopped, cleaned up and recorded
    raise SystemExit(128 + signum)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _exit_on_sigterm)
    sys.exit(main())
