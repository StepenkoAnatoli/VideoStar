"""Controlled language plus editable overrides, no remote generation."""

import hashlib, json, re
from pathlib import Path


def direct(prompt, **changes):
    def choose(options, default=None):
        matches = [
            k
            for k, v in options.items()
            if re.search(r"\b(" + v + r")\b", prompt.lower())
        ]
        if len(matches) > 1 or not matches and not default:
            raise ValueError(f"choose one of {list(options)}")
        return matches[0] if matches else default

    animal = choose(dict(fox="fox|vixen", rabbit="rabbit|bunny|hare", bear="bear|cub"))
    setting = choose(
        dict(
            forest="forest|snow|snowy|woods",
            garden="garden|greenhouse|jungle",
            dome="observatory|dome|tower",
        ),
        "forest",
    )
    prop = choose(
        dict(star="star|meteor", butterfly="moth|butterfly", bee="bee|bumblebee"),
        "star",
    )
    mood = choose(
        dict(
            nervous="nervous|startled|anxious",
            sleepy="sleepy|tired|drowsy",
            shy="shy|timid|gentle",
        ),
        "nervous",
    )
    action = choose(
        dict(
            catch="catch|catches|grab|grabs",
            shelter="shelters|shelter|protects|protect",
            wake="wakes|wake|awaken",
        ),
        "catch",
    )
    end = choose(
        dict(
            perch="head|perch|perches",
            keep="keeps|keep|stays",
            free="releases|release|flies|away",
        ),
        "free",
    )
    coat = choose(
        {k: k for k in ["teal", "crimson", "mustard", "violet", "navy"]},
        {"fox": "teal", "rabbit": "crimson", "bear": "mustard"}[animal],
    )
    seed = int(hashlib.sha256(prompt.encode()).hexdigest()[:8], 16)
    name = {"fox": "Kit", "rabbit": "Mina", "bear": "Bram"}[animal]
    named = re.search(r"\bnamed\s+([a-zA-Z]{2,16})\b", prompt, re.I)
    if named:
        name = named[1].title()
    accessory = choose(
        dict(
            goggles="goggles",
            flower="blossom|hair flower",
            cap="cap|spectacles|glasses",
        ),
        dict(fox="goggles", rabbit="flower", bear="cap")[animal],
    )
    pigment = re.search(
        r"\b(silver|cinnamon|cream|chocolate|ginger)\s+(?:fur|fox|rabbit|bear|bunny|cub)\b",
        prompt.lower(),
    )
    obj = {"star": "star", "bee": "clockwork bee", "butterfly": "butterfly"}[prop]
    first = {
        "catch": f"A {obj} was falling.",
        "shelter": f"The little {obj} could barely move.",
        "wake": f"The {obj} had gone quiet.",
    }[action]
    mid = {
        "catch": f"{name} caught it just in time.",
        "shelter": f"{name} kept it warm.",
        "wake": f"{name} gave it one last nudge.",
    }[action]
    last = {
        "free": "And let it go.",
        "perch": "It chose a very funny place to land.",
        "keep": "This time, it stayed.",
    }[end]
    p = dict(
        prompt=prompt,
        name=name,
        accessory=accessory,
        fur=dict(
            silver="878a9c",
            cream="ffe4c5",
            chocolate="774836",
            ginger="ed7529",
            cinnamon="b25838",
        )[pigment[1]]
        if pigment
        else None,
        identity=int(hashlib.sha256((animal + name).encode()).hexdigest()[:8], 16)
        if named
        else seed,
        animal=animal,
        setting=setting,
        prop=prop,
        mood=mood,
        action=action,
        end=end,
        coat=coat,
        seed=seed,
        voice="am_michael" if animal == "bear" else "af_heart",
        speed=0.95,
        length=12,
        lines=[[t, s, s] for t, s in zip([0.2, 4.28, 8.68], [first, mid, last])],
        shots=[
            [0, -12, 6, 5.9, 1.52, 49],
            [2.95, 4, 4, 5.18, 1.54, 47],
            [3, 22, 12, 4.46, 1.44, 46],
            [5.95, 10, 9, 4.05, 1.42, 46],
            [6, -9, 7, 3.35, 1.61, 46],
            [8.95, -17, 8, 4.28, 1.57, 46],
            [9, 4, 3, 5.73, 1.59, 50],
            [12, 13, 2, 6.54, 1.68, 51],
        ],
    )
    if mood == "sleepy":
        for row in p["shots"]:
            row[1] *= -1
    if end == "perch":
        p["shots"][-2:] = [[9, -6, 4, 5.13, 1.7, 48], [12, 6, 3, 3.62, 1.89, 48]]
    cues = re.findall(
        r"\b(nod|wave|wink|flinch|shake|tilt|bow|blink)s?\s+at\s+(\d+(?:\.\d+)?)",
        prompt.lower(),
    )
    p["gestures"] = [[float(t), g, 1] for g, t in cues]
    allowed = {
        "bones",
        "flight",
        "voice",
        "speed",
        "lines",
        "shots",
        "gestures",
        "blinks",
        "ember",
        "fur",
        "identity",
        "accessory",
        "coat",
        "seed",
    }
    if changes.keys() - allowed:
        raise ValueError(f"unknown plan fields {changes.keys() - allowed}")
    p.update(changes)
    if p["fur"] and not re.fullmatch("[0-9a-fA-F]{6}", p["fur"]):
        raise ValueError("fur color")
    if p["accessory"] not in {"cap", "flower", "goggles", "none"}:
        raise ValueError("accessory")
    if p.get("ember") and prop != "star":
        raise ValueError("ember requires a star")
    for t, g, strength in p["gestures"]:
        if (
            g not in ("nod", "wave", "wink", "flinch", "shake", "tilt", "bow", "blink")
            or not 0 <= t < 12
            or not 0 < strength <= 2
        ):
            raise ValueError("invalid performance cue")
    if len(p["shots"]) != 8:
        raise ValueError("four camera pairs")
    for j, (t, az, el, r, y, fov) in enumerate(p["shots"]):
        if (
            abs(t - (j // 2 * 3 + (3 if j % 2 else 0))) > 0.051
            or not -85 < el < 85
            or not 0.6 < r < 30
            or not 10 < fov < 110
        ):
            raise ValueError("invalid shot")
    if not p["lines"] or any(
        not 0 <= a[0] < b[0] for a, b in zip(p["lines"], p["lines"][1:] + [[12]])
    ):
        raise ValueError("voice timing")

    return p


def make():
    plans = {
        k: direct(v) for k, v in json.loads(Path("stories.json").read_text()).items()
    }
    for f in sorted(Path("plans").glob("*.json")):
        p = json.loads(f.read_text())
        plans[f.stem] = direct(**p)
    Path("scripts.json").write_text(json.dumps(plans, indent=2))
    return plans


if __name__ == "__main__":
    make()
