"""Checks on the shot list, before anything is drawn: is there a premise, an open question, something
new, a job for every shot and sound? They read what the list says; whether it is true takes a reader."""
from __future__ import annotations
from .rules import JOBS, JOINS, Report, box, filled, load, number


def end(sheet: dict) -> float:
    return sheet["shots"][-1]["to"]


def premise(sheet: dict, rep: Report) -> None:
    p, by = sheet.get("premise"), rep.limits("R01")["by_s"]
    if not filled(p.get("text") if isinstance(p, dict) else p):
        rep.test(False, "R01", "no premise: write who is there and what is wrong, in one sentence")
    elif not isinstance(p, dict) or not number(p.get("by")) or p["by"] < 0:
        rep.test(False, "R01", 'the premise does not say when it is clear: {"text": ..., "by": seconds}')
    else:
        rep.test(p["by"] <= by, "R01", f"the premise is clear by {p['by']:g} s")
    rep.skip("R01", "whether a stranger really gets it: show someone 12 frames of the first seconds, with no sound or title, and compare")


def questions(sheet: dict, rep: Report) -> None:
    L, qs, total = rep.limits("R03"), sheet.get("questions") or [], end(sheet)
    if total < L["exempt_under_s"]:
        return rep.skip("R03", f"the film is under {L['exempt_under_s']} s")
    if not qs:
        rep.test(False, "R03", "no question is listed")
        return
    qs = sorted(qs, key=lambda q: q["open"])
    rep.test(qs[0]["open"] <= L["open_by_s"], "R03", f"the first question opens at {qs[0]['open']:g} s: {qs[0].get('q')}", qs[0]["open"])
    closes = [q["close"] for q in qs if number(q.get("close"))]
    until = sheet.get("payoff", max(closes) if len(closes) == len(qs) else total)
    if until <= qs[0]["open"]:
        rep.test(False, "R03", f"the payoff, at {until:g} s, comes before any question is open", until)
        return
    t, gap = qs[0]["open"], False
    for q in qs:
        if q["open"] > t + 1e-6 and t < until - 1e-6:
            gap = True
            rep.test(False, "R03", "no question is open", t, min(q["open"], until))
        t = max(t, q["close"] if number(q.get("close")) else total)
    if t < until - 1e-6:
        gap = True
        rep.test(False, "R03", "no question is open before the payoff", t, until)
    if not gap:
        rep.test(True, "R03", f"a question is open from {qs[0]['open']:g} s to {until:g} s")


def twins(sheet: dict, rep: Report, fps: float = 24) -> None:
    """Rule 4's second half: a sound that carries the plot is also seen. picture_at: null says that nothing is."""
    plot = [(x.get("id", f"a sound at {x['at']:.2f} s"), x) for x in sheet.get("sounds", []) if x.get("job") == "information"]
    for name, x in plot:
        if x.get("picture_at", 0) is None:
            rep.test(False, "R04", f"{name} carries the plot and nothing is seen with it", x["at"])
        elif "picture_at" in x:
            rep.test(abs(x["at"] - x["picture_at"]) <= rep.limits("R04")["twin_frames"] / fps + 1e-6, "R04", f"{name} is seen at {x['picture_at']:.2f} s", x["at"])
    unknown = [name for name, x in plot if "picture_at" not in x]
    if unknown or not plot:
        rep.skip("R04", f"the sheet does not say when these are seen (picture_at): {', '.join(unknown)}" if plot else "no sound in the sheet carries the plot (job: information)")


def something_new(sheet: dict, rep: Report) -> None:
    """A shot's "new" says what changed at its start; a longer shot may list more: [{"at": film seconds, "what": ...}]."""
    at, limit = [], rep.limits("R09")["gap_s"]
    for s in sheet["shots"]:
        at += [s["from"]] if filled(s.get("new")) else [n["at"] for n in (s["new"] if isinstance(s.get("new"), list) else ()) if filled(n.get("what"))]
    marks = [0.0, *sorted(at), end(sheet)]
    gaps = [(a, b) for a, b in zip(marks, marks[1:]) if b - a > limit + 1e-6]
    for a, b in gaps:
        rep.test(False, "R09", f"nothing new for {b - a:.1f} s", a, b)
    if not gaps:
        rep.test(True, "R09", f"the longest wait for something new is {max(b - a for a, b in zip(marks, marks[1:])):.1f} s")


def eye(sheet: dict, rep: Report) -> None:
    pairs = [(a, b) for a, b in zip(sheet["shots"], sheet["shots"][1:]) if b.get("cut") == "continue"]
    known = [(a, b) for a, b in pairs if box(a.get("look_at")) and box(b.get("look_at"))]
    for a, b in known:
        p, q = box(a["look_at"]), box(b["look_at"])
        move = abs(p[0] + p[2] / 2 - q[0] - q[2] / 2)
        rep.test(move < rep.limits("R13")["move_max"], "R13", f"into {b.get('id', 'the next shot')} the eye has to move {move:.0%} of the frame's width", b["from"])
    if len(known) < len(pairs) or not pairs:
        rep.skip("R13", f"{len(pairs) - len(known)} of {len(pairs)} `continue` cuts have no look_at box on both sides" if pairs else "no cut is tagged `continue`")


def shape(sheet: dict, rep: Report) -> None:
    L, total = rep.limits("R14"), end(sheet)
    if "peak" in sheet:
        rep.test(sheet["peak"] >= L["peak_from"] * total, "R14", f"the peak comes at {sheet['peak'] / total:.0%} of the film", sheet["peak"])
    else:
        rep.skip("R14", "the sheet does not say when the strongest beat is (peak)")
    if "payoff" in sheet:
        rep.test((total - sheet["payoff"]) / total <= L["after_max"] + 1e-6, "R14", f"{(total - sheet['payoff']) / total:.0%} of the film comes after the payoff", sheet["payoff"])
    else:
        rep.skip("R14", "the sheet does not say when the payoff is")


def cuts(sheet: dict, rep: Report) -> None:
    for s in sheet["shots"][1:]:
        if s.get("cut") is None:
            rep.test(False, "R15", f"the cut into {s.get('id', 'a shot')} is tagged neither continue nor new", s["from"])
    if len(sheet["shots"]) > 1 and all(s.get("cut") for s in sheet["shots"][1:]):
        rep.test(True, "R15", "every cut is tagged")


def jobs(sheet: dict, rep: Report) -> None:
    """Every shot and sound names its job, what the viewer learns, where to look and how it joins the next. A sound
    that does not say where to look or how it joins takes both from the shot it sounds in."""
    shots, blank = sheet["shots"], False
    for kind in ("shots", "sounds"):
        for x in sheet.get(kind, []):
            t = x["from"] if kind == "shots" else x["at"]
            home = {} if kind == "shots" else next((s for s in shots if s["from"] - 1e-6 <= t < s["to"]), {})
            last = x is shots[-1] or home is shots[-1]
            look = x.get("look_at") or home.get("look_at")
            lacks = [k for k, ok in (("job", x.get("job") in JOBS), ("viewer_now", filled(x.get("viewer_now"))),
                                     ("look_at", filled(look.get("what")) or bool(box(look)) if isinstance(look, dict) else bool(look)),
                                     ("joins_by", last or (x.get("joins_by") or home.get("joins_by")) in JOINS)) if not ok]
            if lacks:
                blank = True
                rep.test(False, "R19", f"{kind[:-1]} {x.get('id', '?')}: {', '.join(lacks)} missing or not one of the allowed words", t)
    if not blank:
        rep.test(True, "R19", "every shot and sound states its job")
    rep.skip("R19", "whether each shot is needed: give a reader the script without it and ask what was lost")


def check(sheet: str | dict, rules: dict | None = None) -> Report:
    sheet, rep = load(sheet), Report(rules)
    if not sheet.get("shots"):
        raise ValueError("sheet: a plan needs shots")
    for f in (premise, questions, twins, something_new, eye, shape, cuts, jobs):
        f(sheet, rep)
    rep.skip("R10", "a reader who does not know the story must guess the ending")
    done = {f["rule"] for f in rep.found}
    for r in rep.rules:
        if r not in done:
            rep.skip(r, "needs the finished film or its views (python -m attention film)")
    return rep.finish(sheet)
