"""Style registry. Styles live in styles.json so new looks need no code."""
from __future__ import annotations
import json, os

_PATH = os.path.join(os.path.dirname(__file__), "styles.json")


def load_styles(path: str = _PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_style(name: str, path: str = _PATH) -> dict:
    styles = load_styles(path)
    if name not in styles:
        raise KeyError(f"unknown style {name!r}; known: {', '.join(sorted(styles))}")
    return styles[name]


def match_style(prompt: str, path: str = _PATH, default: str = "photoreal") -> str:
    """Pick the style whose keywords appear most often in the prompt."""
    p = prompt.lower()
    best, hits = default, 0
    for name, s in load_styles(path).items():
        n = sum(p.count(k) for k in s.get("keywords", []))
        if n > hits:
            best, hits = name, n
    return best
