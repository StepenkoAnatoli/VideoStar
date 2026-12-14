import re, math, json, hashlib
from pathlib import Path


def number(words, unit, default):
    m = re.search(
        r"(\d+|three|four|five|six|seven|eight|nine|ten|twelve)\s+(?:[a-z]+\s+){0,3}"
        + unit,
        words,
    )
    if not m:
        return default
    val = m[1]
    return (
        int(val)
        if val.isdigit()
        else dict(
            three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10, twelve=12
        )[val]
    )


def compile_plan(p):
    if "shots" in p:
        shots = p["shots"]
        if len(shots) != 6 or any(len(pair) != 2 for pair in shots):
            raise ValueError("six camera pairs required")
        for pair in shots:
            for v in pair:
                if (
                    len(v) != 6
                    or not all(math.isfinite(x) for x in v)
                    or abs(v[1]) >= 90
                    or v[2] <= 0.1
                    or not 1 < v[4] < 150
                ):
                    raise ValueError("invalid camera")
    if not 0 <= p.get("opening", 5.6) <= 9:
        raise ValueError("opening outside timeline")
    w = p["brief"].lower()
    kinds = [
        k
        for k, pattern in [
            ("bloom", "flower|lamp|petal"),
            ("gauge", "tide|clock|dial"),
            ("pendulum", "cradle|pendulum|newton"),
        ]
        if re.search(pattern, w)
    ]
    if p.get("objects"):
        kinds = ["assembly"]
    if len(kinds) != 1:
        raise ValueError("Give a single supported mechanism, or author a new assembly")
    k = kinds[0]
    n = (
        number(w, "petal", 9)
        if k == "bloom"
        else number(w, "ball", 5)
        if k == "pendulum"
        else number(w, "mark", 60)
    )
    lo, hi = {
        "bloom": (5, 16),
        "gauge": (12, 120),
        "pendulum": (3, 9),
        "assembly": (1, 120),
    }[k]
    if not lo <= n <= hi:
        raise ValueError("part count outside supported range")
    colors = {
        "navy": "112c4c",
        "ivory": "ffe7c1",
        "red": "622130",
        "teal": "095254",
        "jade": "166059",
        "black": "111620",
        "white": "f6f0e7",
        "amber": "f79b31",
        "blue": "154385",
    }
    hue = next(
        (c for word, c in colors.items() if re.search(r"\b" + word + r"\b", w)),
        "244553",
    )
    style = {
        "bloom": "field",
        "gauge": "cost",
        "pendulum": "paper",
        "assembly": "field",
    }[k]
    times = p.get("offsets", [0.18, 4.19, 8.14, 12.27, 16.18, 20.22])
    if (
        len(p["script"]) != 6
        or len(times) != 6
        or not all(4 * i <= t < 4 * i + 2 for i, t in enumerate(times))
    ):
        raise ValueError("six timed beats")
    if any(not 2 <= len(a) <= 62 or not 1 <= len(b) <= 32 for a, b in p["script"]):
        raise ValueError("tighten the copy")
    return dict(
        p,
        kind=k,
        n=n,
        paint=hue,
        seed=int(hashlib.sha256(w.encode()).hexdigest()[:8], 16),
        lines=[[t, a, a] for t, (a, b) in zip(times, p["script"])],
        voice=p.get("voice", "af_heart"),
        speed=p.get("speed", 0.97),
        length=24,
        theme=style,
        scene=k,
        wood="walnut" in w,
        copper="copper" in w,
        reverse="reverse" in w,
    )


def compile_all(extra=None):

    d = {
        name: compile_plan(p)
        for name, p in json.loads(Path("briefs.json").read_text()).items()
    }
    for name in ("FirstLight", "Bottle"):
        d[name] = compile_plan(json.loads(Path(name + ".json").read_text()))
    if extra is not None:
        if extra.stem in d:
            raise ValueError("choose a fresh project name")
        d[extra.stem] = compile_plan(json.loads(extra.read_text()))
    Path("scripts.json").write_text(json.dumps(d, indent=2))
    return d


if __name__ == "__main__":
    compile_all()
