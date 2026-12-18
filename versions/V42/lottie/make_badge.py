"""Write check-badge.json, a small Lottie animation authored for VideoStar's tool trial.

A red disc grows in (frames 0-15), turns green (30-40) and a white check draws on (40-55).
Written by hand here, so it carries no third-party asset licence.
"""
import json
import sys

FR, OP, W, H = 30, 75, 200, 200


def static(v):
    return {"a": 0, "k": v}


def keys(*frames, ease_in=(0.4, 1.0), ease_out=(0.6, 0.0)):
    """frames: (t, value) pairs; every key but the last carries one ease for all dimensions."""
    out = []
    for i, (t, v) in enumerate(frames):
        k = {"t": t, "s": v}
        if i < len(frames) - 1:
            n = len(v)
            k["i"] = {"x": [ease_in[0]] * n, "y": [ease_in[1]] * n}
            k["o"] = {"x": [ease_out[0]] * n, "y": [ease_out[1]] * n}
        out.append(k)
    return {"a": 1, "k": out}


def transform(scale=None):
    return {"o": static(100), "r": static(0), "p": static([W / 2, H / 2, 0]),
            "a": static([0, 0, 0]), "s": scale or static([100, 100, 100])}


def group_tr():
    return {"ty": "tr", "p": static([0, 0]), "a": static([0, 0]), "s": static([100, 100]),
            "r": static(0), "o": static(100)}


def layer(ind, name, shapes, ks):
    return {"ddd": 0, "ind": ind, "ty": 4, "nm": name, "sr": 1, "ks": ks, "ao": 0,
            "shapes": shapes, "ip": 0, "op": OP, "st": 0, "bm": 0}


RED, GREEN = [0.898, 0.224, 0.208, 1], [0.263, 0.627, 0.278, 1]

check = layer(1, "check", [
    {"ty": "gr", "nm": "tick", "it": [
        {"ty": "sh", "ks": static({"i": [[0, 0]] * 3, "o": [[0, 0]] * 3,
                                   "v": [[-40, 2], [-12, 30], [42, -28]], "c": False})},
        {"ty": "st", "c": static([1, 1, 1, 1]), "o": static(100), "w": static(16), "lc": 2, "lj": 2},
        group_tr()]},
    {"ty": "tm", "s": static(0), "e": keys((40, [0]), (55, [100])), "o": static(0), "m": 1},
], transform())

disc = layer(2, "disc", [
    {"ty": "gr", "nm": "disc", "it": [
        {"ty": "el", "p": static([0, 0]), "s": static([160, 160])},
        {"ty": "fl", "c": keys((30, RED), (40, GREEN), ease_in=(0.5, 1.0), ease_out=(0.5, 0.0)),
         "o": static(100), "r": 1},
        group_tr()]},
], transform(keys((0, [0, 0, 100]), (15, [100, 100, 100]), ease_in=(0.3, 1.0))))

doc = {"v": "5.7.0", "fr": FR, "ip": 0, "op": OP, "w": W, "h": H, "nm": "check-badge",
       "ddd": 0, "assets": [], "layers": [check, disc]}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "check-badge.json"
    with open(out, "w") as f:
        json.dump(doc, f, separators=(",", ":"))
