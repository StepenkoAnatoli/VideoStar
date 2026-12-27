"""Short notes for the director model, a few for the step it is on. They are made from rules.json, with the
same limits the checks use. The idea of handing out only the notes a step needs is from the brain test's
knowledge.py (cards by step); these cards differ in that each has a check behind it."""
from __future__ import annotations
from .rules import RULES, fill

STEPS = ("hook", "shots", "sound", "editing", "posting")


def notes(step: str, rules: dict | None = None) -> str:
    """One line for each rule of the step, faults first. Must: the check fails the film. Should: it warns."""
    if step not in STEPS:
        raise ValueError(f"step must be one of {', '.join(STEPS)}")
    out = []
    for r in sorted((r for r in (rules or RULES).values() if step in r["steps"]), key=lambda r: r["level"] != "fault"):
        free = "No exceptions." if r.get("no_exceptions") else f"Exception: {fill(r, 'break_when')}"
        out.append(f"- {'Must' if r['level'] == 'fault' else 'Should'} ({r['id']}): {fill(r, 'note')} {free}")
    return "\n".join(out + ["To use an exception, name the rule and say why."])
