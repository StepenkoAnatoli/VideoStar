"""The rules (rules.json), the sheet that describes a film, and the report every check writes to.

A sheet is one JSON file. The same file is the shot list before the film is drawn and the cue sheet
after it: the README lists its fields. An unknown field, or a value a field cannot hold, is an error, so
a slip cannot turn a check off in silence.
"""
from __future__ import annotations
import json
import math
import os
import re

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.json"), encoding="utf-8") as _f:
    RULES: dict[str, dict] = {r["id"]: r for r in json.load(_f)}

MOST = 6                # passes or reasons shown for one rule in the report
JOBS = {"attention", "information", "emotion"}
JOINS = {"therefore", "but", "meanwhile"}
FIELDS = {
    "sheet": {"title", "size", "premise", "questions", "payoff", "peak", "loud_at", "shots", "lines", "texts", "sounds", "exceptions", "posting"},
    "shots": {"id", "from", "to", "seconds", "job", "viewer_now", "look_at", "joins_by", "new", "face", "cut"},
    "lines": {"id", "text", "from", "to", "key", "face"},
    "texts": {"text", "from", "to", "box", "kind", "line", "lines", "large", "color"},
    "sounds": {"id", "at", "job", "viewer_now", "look_at", "joins_by", "hit", "picture_at"},
    "questions": {"q", "open", "close"},
    "exceptions": {"rule", "why", "from", "to"},
}
TIMES = {"shots": ("from", "to"), "lines": ("from", "to"), "texts": ("from", "to"), "sounds": ("at",), "questions": ("open",)}


def fill(rule: dict, field: str) -> str:
    """A rule's sentence with its numbers put in from its limits: the one place they are written."""
    return rule.get(field, "").format(**rule["limits"])


def number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def filled(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def box(v) -> list | None:
    """[x, y, width, height] as shares of the frame; also from {"what": ..., "box": [...]}. Words alone give None."""
    v = v.get("box") if isinstance(v, dict) else v
    return v if isinstance(v, list) else None


def _words(v) -> bool:
    return isinstance(v, str)


def _name(v) -> bool:
    return isinstance(v, str) or number(v)


def _yes_no(v) -> bool:
    return isinstance(v, bool)


def _box(v) -> bool:
    return isinstance(v, list) and len(v) == 4 and all(number(x) and -1 <= x <= 2 for x in v) and v[2] > 0 and v[3] > 0


def _place(v) -> bool:
    return isinstance(v, str) or _box(v) or isinstance(v, dict) and bool(v) and not v.keys() - {"what", "box"} and \
        (v.get("what") is None or isinstance(v["what"], str)) and (v.get("box") is None or _box(v["box"]))


def _record(v) -> bool:
    return isinstance(v, dict) and not v.keys() - {"ai_label", "recordings"} and (not isinstance(v.get("recordings"), list) or all(isinstance(r, dict) for r in v["recordings"]))


SHARES = "[x, y, width, height], as shares of the frame"
HOLDS = {               # what a field may hold, wherever it stands; null says the same as leaving it out, but for the two in ANSWERS
    "id": (_name, "words or a number"), "line": (_name, "the id of a line"), "text": (_words, "words"), "viewer_now": (_words, "words"),
    "job": (_words, "one of the words " + ", ".join(sorted(JOBS))), "joins_by": (_words, "one of the words " + ", ".join(sorted(JOINS))),
    "look_at": (_place, f'words, a box or {{"what", "box"}}; a box is {SHARES}'), "face": (_box, SHARES), "box": (_box, SHARES),
    "cut": (lambda v: v in ("continue", "new"), "continue or new"), "kind": (lambda v: v in ("caption", "title"), "caption or title"),
    "lines": (lambda v: number(v) and v >= 1, "how many lines, 1 or more"), "color": (lambda v: _words(v) and re.fullmatch("#[0-9a-fA-F]{6}", v), "a colour as #rrggbb"),
    "large": (_yes_no, "true or false"), "key": (_yes_no, "true or false"), "hit": (_yes_no, "true or false"),
    "seconds": (lambda v: number(v) and v > 0, "seconds, more than 0"), "picture_at": (lambda v: number(v) and v >= 0, "seconds, 0 or more, or null if nothing is seen"),
}
ANSWERS = ("face", "picture_at")                   # here null says something: there is no face, nothing is seen
HOLDS_SHEET = {
    "title": (_words, "words"), "size": (lambda v: isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in v), "[width, height] in pixels"),
    "premise": (lambda v: _words(v) or isinstance(v, dict) and not v.keys() - {"text", "by"}, '{"text", "by"}'),
    "posting": (_record, '{"ai_label": {...}, "recordings": [{...}]}'),
}


def _wrong(x: dict, holds: dict) -> list[str]:
    return [f"{k} must be {says}" for k, (ok, says) in holds.items() if x.get(k) is not None and not ok(x[k])]


def _events(shot: dict) -> str | None:
    """What is wrong with a shot's "new": words, or a list of events, each inside the shot itself."""
    new = shot.get("new")
    if new is None or isinstance(new, str):
        return None
    if not isinstance(new, list) or not all(isinstance(n, dict) and n.keys() == {"at", "what"} and number(n["at"]) and filled(n["what"]) for n in new):
        return 'new must be words, or a list of {"at": film seconds, "what": words}'
    if number(shot.get("from")) and number(shot.get("to")):
        out = [f"{n['at']:g} s" for n in new if not shot["from"] - 1e-6 <= n["at"] <= shot["to"] + 1e-6]
        if out:
            return f"new names {', '.join(out)}, and the shot runs from {shot['from']:g} to {shot['to']:g} s of the film"
    return None


def late(sheet: dict, end: float, slack: float = 1e-6) -> list[str]:
    """The times in a sheet that come after the film's end, by more than the slack. Where a line or a text stops is left out: the comic's cue
    sheet has to guess how long an unspoken line lasts."""
    at = [(k, sheet.get(k)) for k in ("payoff", "peak", "loud_at")]
    for kind, keys in (("shots", ("from",)), ("questions", ("open", "close")), ("lines", ("from",)), ("texts", ("from",)), ("sounds", ("at", "picture_at"))):
        at += [(f"{kind} {x.get('id', i)}: {k}", x.get(k)) for i, x in enumerate(sheet.get(kind, []), 1) for k in keys]
    at += [(f"shots {s.get('id', i)}: new", n.get("at")) for i, s in enumerate(sheet.get("shots", []), 1) if isinstance(s.get("new"), list) for n in s["new"] if isinstance(n, dict)]
    return [f"{name} {v:g} s is after the film's end, {end:g} s" for name, v in at if number(v) and v > end + slack]


def load(sheet: str | dict) -> dict:
    """Read a sheet and check its form. Shots given as "seconds" get their "from" and "to"."""
    if isinstance(sheet, str):
        with open(sheet, encoding="utf-8") as f:
            sheet = json.load(f)
    if not isinstance(sheet, dict):
        raise ValueError("sheet: one JSON object is expected")
    errs = [f"unknown field {k!r}" for k in sheet if k not in FIELDS["sheet"]] + _wrong(sheet, HOLDS_SHEET)
    sheet = {**sheet}
    for kind in (k for k in FIELDS if k in sheet):
        if not isinstance(sheet[kind], list) or not all(isinstance(x, dict) for x in sheet[kind]):
            errs.append(f"{kind} must be a list of objects")
            sheet[kind] = []
        sheet[kind] = [{**x} for x in sheet[kind]]
    t = 0.0
    for s in sheet.get("shots", []):
        if "seconds" in s and "from" not in s and number(s["seconds"]):
            s["from"], s["to"] = t, t + s["seconds"]
        t = s["to"] if number(s.get("to")) else t
    for kind in (k for k in FIELDS if k in sheet):
        for i, x in enumerate(sheet[kind], 1):
            name = f"{kind} {x.get('id', i)}"
            errs += [f"{name}: unknown field {k!r}" for k in x if k not in FIELDS[kind]]
            errs += [f"{name}: {k} must be seconds, 0 or more" for k in TIMES.get(kind, ()) if not number(x.get(k)) or x[k] < 0]
            errs += [f"{name}: {e}" for e in _wrong(x, HOLDS)]
            if kind == "questions" and not filled(x.get("q")):
                errs.append(f"{name}: q must be the question, in words")
            if kind == "questions" and not ("close" in x and (x["close"] is None or number(x["close"]) and x["close"] > (x["open"] if number(x.get("open")) else 0))):
                errs.append(f"{name}: close must be seconds, later than open, or null if it stays open")
            if _events(x):
                errs.append(f"{name}: {_events(x)}")
            if number(x.get("from")) and number(x.get("to")) and x["to"] <= x["from"]:
                errs.append(f"{name}: to must come after from")
    for k in ("payoff", "peak", "loud_at"):
        if k in sheet and not (number(sheet[k]) and sheet[k] >= 0):
            errs.append(f"{k} must be seconds, 0 or more")
    ends = [s["to"] for s in sheet.get("shots", []) if number(s.get("to"))]
    if ends:
        errs += late(sheet, max(ends))
    for i, x in enumerate(sheet.get("exceptions", []), 1):
        if not isinstance(x.get("rule"), str) or x["rule"] not in RULES:
            errs.append(f"exception {i}: name the rule it breaks, R01 to R{len(RULES)}")
        elif RULES[x["rule"]].get("no_exceptions"):
            errs.append(f"exception {i}: {x['rule']} has no exceptions")
        if not filled(x.get("why")):
            errs.append(f"exception {i}: say why the rule is broken")
        if ("from" in x or "to" in x) and not (number(x.get("from")) and number(x.get("to"))):
            errs.append(f"exception {i}: give both from and to, in seconds, or neither")
    if errs:
        raise ValueError("sheet: " + "; ".join(errs))
    for kind in FIELDS:                             # a field that is null is a field that was left out
        if isinstance(sheet.get(kind), list):
            sheet[kind] = [{k: v for k, v in x.items() if v is not None or k not in HOLDS or k in ANSWERS} for x in sheet[kind]]
    sheet.get("shots", []).sort(key=lambda s: s["from"])
    return sheet


class Report:
    """What each check found. Every rule ends as a fault, a warning, an exception, a pass or "not checked"."""

    def __init__(self, rules: dict | None = None):
        self.rules, self.found, self.facts, self.idle = rules or RULES, [], [], []

    def limits(self, rule: str) -> dict:
        return self.rules[rule]["limits"]

    def _add(self, rule: str, status: str, text: str, at: float | None = None, to: float | None = None) -> None:
        self.found.append({"rule": rule, "status": status, "text": text, "at": at, "to": at if to is None else to})

    def test(self, good: bool, rule: str, text: str, at: float | None = None, to: float | None = None, level: str | None = None) -> bool:
        """A measured result: a pass, or a finding at the rule's own level (or another, where the rule says so)."""
        self._add(rule, "pass" if good else level or self.rules[rule]["level"], text, at, to)
        return good

    def skip(self, rule: str, why: str) -> None:
        self._add(rule, "not checked", why)

    def finish(self, sheet: dict) -> "Report":
        """Set apart what the sheet names as an exception, and add every rule nothing was said about."""
        for x in sheet.get("exceptions", []):
            hit = [f for f in self.found if f["rule"] == x["rule"] and f["status"] in ("fault", "warning")
                   and ("from" not in x or (f["at"] is not None and x["from"] - 1e-6 <= f["at"] and f["to"] <= x["to"] + 1e-6))]
            for f in hit:
                f.update(status="exception", why=x["why"])
            if not hit:
                self.idle.append(x)
        seen = {f["rule"] for f in self.found}
        for r in self.rules:
            if r not in seen:
                self.skip(r, "no check ran for it")
        return self

    def of(self, status: str) -> list[dict]:
        return [f for f in self.found if f["status"] == status]

    @property
    def faults(self) -> list[dict]:
        return self.of("fault")

    def markdown(self, title: str) -> str:
        names = (("fault", "Faults"), ("warning", "Warnings"), ("exception", "Exceptions"), ("not checked", "Not checked"), ("pass", "Passed"))
        out = [f"# Attention check: {title}", "", ", ".join(f"{len(self.of(k))} {n.lower()}" for k, n in names) + ".",
               "The limits marked *guess* have not been tuned on real viewers. A pass does not mean that anyone keeps watching.", ""]
        for k, n in names:
            if self.of(k):
                out += [f"## {n}", ""]
            for i in (i for i in self.rules if any(f["rule"] == i for f in self.of(k))):
                r, mine = self.rules[i], [f for f in self.of(k) if f["rule"] == i]
                if k in ("not checked", "pass"):
                    out.append(f"- {i} ({fill(r, 'rule').rstrip('.')}): " + ("; ".join(f["text"] for f in mine[:MOST]) + (f"; and {len(mine) - MOST} more" if len(mine) > MOST else "")) + ".")
                    continue
                out.append(f"- **{i} {fill(r, 'rule')}**" + (f" Limit: {fill(r, 'threshold')}{' (*guess*)' if r['guess'] else ''}." if k in ("fault", "warning") else ""))
                for f in mine:
                    when = "" if f["at"] is None else f"{f['at']:.2f} s: " if f["to"] - f["at"] < 0.005 else f"{f['at']:.2f}–{f['to']:.2f} s: "
                    out.append(f"  - {when}{f['text']}" + (f" Meant: {f['why']}" if k == "exception" else ""))
            if self.of(k):
                out.append("")
        if self.idle:
            out += ["## Exceptions that cover nothing: take them out", ""] + [f"- {x['rule']}: {x['why']}" for x in self.idle] + [""]
        if self.facts:
            out += ["## Facts, with no rule behind them", ""] + [f"- {x}" for x in self.facts] + [""]
        return "\n".join(out)
