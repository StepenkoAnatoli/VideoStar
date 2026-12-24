"""The rules (rules.json), the sheet that describes a film, and the report every check writes to.

A sheet is one JSON file. The same file is the shot list before the film is drawn and the cue sheet
after it: the README lists its fields. An unknown field is an error, so a misspelt one cannot turn a
check off in silence.
"""
from __future__ import annotations
import json
import math
import os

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


def load(sheet: str | dict) -> dict:
    """Read a sheet and check its form. Shots given as "seconds" get their "from" and "to"."""
    if isinstance(sheet, str):
        with open(sheet, encoding="utf-8") as f:
            sheet = json.load(f)
    errs = [f"unknown field {k!r}" for k in sheet if k not in FIELDS["sheet"]]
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
            if kind == "questions" and not ("close" in x and (x["close"] is None or number(x["close"]) and x["close"] > (x["open"] if number(x.get("open")) else 0))):
                errs.append(f"{name}: close must be seconds, later than open, or null if it stays open")
            if x.get("picture_at") is not None and not (number(x["picture_at"]) and x["picture_at"] >= 0):
                errs.append(f"{name}: picture_at must be seconds, 0 or more, or null if nothing is seen")
            if isinstance(x.get("new"), list) and not all(isinstance(n, dict) and number(n.get("at")) and n["at"] >= 0 for n in x["new"]):
                errs.append(f'{name}: new is words, or a list of {{"at": seconds, "what": words}}')
            if number(x.get("from")) and number(x.get("to")) and x["to"] <= x["from"]:
                errs.append(f"{name}: to must come after from")
            for k in ("look_at", "face", "box"):
                b = box(x.get(k))
                if b is not None and not (len(b) == 4 and all(number(v) and -1 <= v <= 2 for v in b) and b[2] > 0 and b[3] > 0):
                    errs.append(f"{name}: {k} is [x, y, width, height], as shares of the frame")
            if x.get("cut") not in (None, "continue", "new"):
                errs.append(f"{name}: cut is continue or new")
    for k in ("payoff", "peak", "loud_at"):
        if k in sheet and not (number(sheet[k]) and sheet[k] >= 0):
            errs.append(f"{k} must be seconds, 0 or more")
    for i, x in enumerate(sheet.get("exceptions", []), 1):
        if x.get("rule") not in RULES:
            errs.append(f"exception {i}: name the rule it breaks, R01 to R{len(RULES)}")
        elif RULES[x["rule"]].get("no_exceptions"):
            errs.append(f"exception {i}: {x['rule']} has no exceptions")
        if not filled(x.get("why")):
            errs.append(f"exception {i}: say why the rule is broken")
        if ("from" in x or "to" in x) and not (number(x.get("from")) and number(x.get("to"))):
            errs.append(f"exception {i}: give both from and to, in seconds, or neither")
    if errs:
        raise ValueError("sheet: " + "; ".join(errs))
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
