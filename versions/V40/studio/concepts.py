"""Concept board: ideas before anything is built.

The board holds at least ten concepts, each as first frame, twist and last frame (a line
each), a shortlist of three with reasons, a reason for every rejection, an opening-test
scene per shortlisted concept, and, once judged, the chosen concept with its evidence.
"""
from __future__ import annotations
import json, os

FIELDS = ("first_frame", "twist", "last_frame")


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(board: dict, root: str, min_concepts: int = 10, max_len: int = 260) -> list[str]:
    errs = []
    brief = board.get("brief", {})
    for k in ("subject", "audience", "length_s", "feeling"):
        if not brief.get(k):
            errs.append(f"brief.{k} is required")
    concepts = board.get("concepts", [])
    ids = [c.get("id") for c in concepts]
    if len(concepts) < min_concepts:
        errs.append(f"{len(concepts)} concepts; at least {min_concepts} before choosing")
    if len(set(ids)) != len(ids):
        errs.append("concept ids must be unique")
    for c in concepts:
        for f in FIELDS:
            v = c.get(f, "")
            if not isinstance(v, str) or not v.strip():
                errs.append(f"{c.get('id')}: {f} is required")
            elif len(v) > max_len:
                errs.append(f"{c.get('id')}: {f} is longer than {max_len} characters (keep it to a line)")
    short = board.get("shortlist", [])
    sids = [s.get("id") for s in short]
    if len(short) != 3 or len(set(sids)) != 3:
        errs.append("shortlist must name three different concepts")
    for s in short:
        if s.get("id") not in ids:
            errs.append(f"shortlist names unknown concept {s.get('id')}")
        if not s.get("reason"):
            errs.append(f"shortlist {s.get('id')}: reason is required")
    rejected = board.get("rejected_because", {})
    for i in ids:
        if i not in sids and not rejected.get(i):
            errs.append(f"{i}: say why it was not shortlisted")
    openings = board.get("openings", {})
    for i in sids:
        o = openings.get(i)
        if not o or not os.path.isfile(os.path.join(root, o.get("scene", ""))):
            errs.append(f"{i}: opening test scene missing")
    chosen = board.get("chosen")
    if chosen:
        if chosen.get("id") not in sids:
            errs.append("chosen concept must come from the shortlist")
        if not chosen.get("why"):
            errs.append("chosen.why is required")
        ev = chosen.get("evidence")
        if not ev or not os.path.isfile(os.path.join(root, ev)):
            errs.append("chosen.evidence must point to the judges' tally")
    return errs
