"""Learning from productions: defects become reusable prompt rules (lessons).

lessons.jsonl holds {"category", "trigger", "rule", "source"}. A lesson applies when its
trigger words appear in the plan, so a fix learned on one perch shot also helps
any later shot where a small creature lands on a hand.
"""
from __future__ import annotations
import json, os


def load(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def add(path: str, category: str, trigger: list[str], rule: str, source: str) -> dict:
    item = {"category": category, "trigger": trigger, "rule": rule, "source": source}
    existing = load(path)
    if any(e["rule"] == rule for e in existing):
        return item
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return item


def applicable(lessons: list[dict], text: str) -> list[str]:
    t = text.lower()
    return [l["rule"] for l in lessons if not l["trigger"] or any(w in t for w in l["trigger"])]
