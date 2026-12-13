"""Classify a short English brief and prepare an editable, named production."""

import argparse, json, re
from pathlib import Path

KEYS = {
    "Invisible": {"invoice", "invoices", "payable", "duplicate", "resend", "payment"},
    "FieldOne": {
        "offline",
        "camp",
        "navigation",
        "trail",
        "hardware",
        "hiking",
        "map",
        "dial",
        "pocket",
    },
    "Holdshort": {
        "holdshort",
        "verification",
        "routing",
        "budget",
        "agent",
        "coding",
        "model",
    },
}


def prepare(prompt, cta, plans):
    words = set(re.findall("[a-z]+", prompt.lower()))
    counts = {key: len(words & group) for key, group in KEYS.items()}
    best = max(counts.values())
    if not best or list(counts.values()).count(best) != 1:
        raise ValueError(
            "Choose one topic: invoice review, offline trail map, or coding budget"
        )
    key = max(counts, key=counts.get)
    if not re.fullmatch(r"[A-Za-z][A-Za-z ,'.!?-]{3,29}", cta) or len(cta.split()) > 7:
        raise ValueError(
            "Use a short English close, up to 30 characters and seven words"
        )
    lines = plans[key]["lines"][:5] + [[20.02, cta, cta]]
    return dict(plans[key], lines=lines, close=cta)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("prompt")
    parser.add_argument("--close", required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = Path("scripts.json")
    plans = json.loads(path.read_text())
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", args.name) or args.name in plans:
        parser.error("Choose a new alphanumeric production name")
    plan = prepare(args.prompt, args.close, plans)
    print(json.dumps(plan, indent=2))
    if args.write:
        plans[args.name] = plan
        path.write_text(json.dumps(plans, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
