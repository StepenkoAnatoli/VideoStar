import re, json, hashlib
from pathlib import Path


def direct(prompt, **opts):
    quotes = re.findall(r'["“]([^"”]+)["”]', prompt)
    w = re.sub(r'["“][^"”]+["”]', " ", prompt.lower())
    animals = re.findall(r"\b(fox|rabbit|bear)\b", w)
    if len(animals) != 2:
        raise ValueError("name two performers in speaking order")

    def one(terms):
        found = [k for k, v in terms.items() if re.search(r"\b(" + v + r")\b", w)]
        if len(found) != 1:
            raise ValueError("choose one of " + str(list(terms)))
        return found[0]

    prop = one(dict(lantern="light|lantern", flower="flower|seed", star="star|comet"))
    setting = one(
        dict(
            forest="forest|snowy|snow",
            garden="garden|greenhouse",
            dome="observatory|dome",
        )
    )
    script = {
        "lantern": [
            "I brought a light.",
            "Is it for me?",
            "For both of us.",
            "Then stay beside me.",
        ],
        "flower": [
            "Will it ever bloom?",
            "Try singing to it.",
            "La la la!",
            "It worked!",
        ],
        "star": [
            "I found a star.",
            "It belongs up there.",
            "Ready to let go?",
            "Off you go!",
        ],
    }[prop]
    voices = [
        {"fox": "af_heart", "rabbit": "af_bella", "bear": "am_michael"}[a]
        for a in animals
    ]
    if voices[0] == voices[1]:
        voices[1] = "am_michael" if voices[0] != "am_michael" else "af_heart"
    p = dict(
        prompt=prompt,
        animals=animals,
        voices=voices,
        prop=prop,
        setting=setting,
        seed=int(hashlib.sha256(w.encode()).hexdigest()[:8], 16),
        lines=[[0.25 + 3 * i, i % 2, line] for i, line in enumerate(script)],
    )
    if quotes:
        if len(quotes) != 4:
            raise ValueError("use four alternating quoted lines")
        p["lines"] = [[0.25 + 3 * i, i % 2, line] for i, line in enumerate(quotes)]
    p["gestures"] = [
        [float(t), 0 if who == "first" else 1, g]
        for who, g, t in re.findall(
            r"\b(first|second) (nod|shake|wink|bow|smile|flinch|tilt)s? at ([0-9]+(?:[.][0-9]+)?)",
            w,
        )
    ]
    allowed = {
        "seed",
        "voices",
        "coats",
        "lines",
        "pace",
        "gestures",
        "shots",
        "brighten",
        "snow",
        "names",
        "fur",
        "accessories",
    }
    if opts.keys() - allowed:
        raise ValueError(f"unknown direction {opts.keys() - allowed}")
    p.update(opts)
    if not 0.33 <= p.get("pace", 0.43) <= 0.46:
        raise ValueError("step length in seconds")
    for k in ["names", "coats", "fur", "voices", "accessories"]:
        if k in p and len(p[k]) != 2:
            raise ValueError(k)
    if any(
        c not in {"teal", "navy", "crimson", "mustard", "violet"}
        for c in p.get("coats", [])
    ):
        raise ValueError("coat palette")
    if any(
        c not in {"cap", "flower", "goggles", "none"} for c in p.get("accessories", [])
    ):
        raise ValueError("accessory")
    if any(not re.fullmatch("[0-9a-fA-F]{6}", c) for c in p.get("fur", [])):
        raise ValueError("fur palette")
    for t, i, g in p["gestures"]:
        if (
            i not in (0, 1)
            or g not in ["nod", "shake", "wink", "bow", "smile", "flinch", "tilt"]
            or not 0 <= t < 12
        ):
            raise ValueError("gesture")
    if "shots" in p:
        if len(p["shots"]) != 4:
            raise ValueError("four camera pairs")
        for pair in p["shots"]:
            if len(pair) != 2 or any(
                len(key) != 6 or key[4] < 1 or not 18 <= key[5] <= 84 for key in pair
            ):
                raise ValueError("camera pose")
    if len(p["lines"]) != 4:
        raise ValueError("four lines")

    for i, (t, s, words) in enumerate(p["lines"]):
        if (
            s not in [0, 1]
            or not 0 <= t < 11.5
            or not 1 <= len(words.strip()) <= 56
            or (i and t - p["lines"][i - 1][0] < 0.6)
        ):
            raise ValueError("invalid dialogue")
    return p


def make():
    p = {
        name: direct(**r)
        for name, r in json.loads(Path("stories.json").read_text()).items()
    }
    for path in sorted(Path("plans").glob("*.json")):
        if path.stem in p:
            raise ValueError("use a fresh name for custom plans")
        p[path.stem] = direct(**json.loads(path.read_text()))
    Path("scripts.json").write_text(json.dumps(p, indent=2))
    return p


if __name__ == "__main__":
    make()
