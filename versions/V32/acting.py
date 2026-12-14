from puppet import *


def speech(cues, speaker, t):
    # Two-frame coarticulation window, strongest weight at the phone center.
    shapes = []
    intensity = 0.0
    for cue in cues:
        if cue["speaker"] != speaker or not cue["start"] <= t < cue["end"]:
            continue
        for a, b, q in cue["phones"]:
            w = max(0, 1 - max(a - t, t - b, 0) / 0.036)
            if not w:
                continue
            if q in "bmp .,!?":
                shape = (1, 0.075)
            elif q in "uʊoɔOw":
                shape = (0.59, 0.94)
            elif q in "aɑæɐʌIWA":
                shape = (1.08, 1.27)
            elif q in "iɪɛejsz":
                shape = (1.19, 0.46)
            elif q in "fvθð":
                shape = (0.88, 0.22)
            elif q in "ˈˌː":
                continue
            else:
                shape = (0.89, 0.62)
            shapes.append(np.array(shape) * w)
            intensity += w
    return sum(shapes) / intensity if intensity else np.array([1.0, 0.12])


def stride(t, start, steps, period, length, side):
    phase = np.clip((t - start) / period, 0, steps)
    u = phase % 1
    distances = 0.0
    height = 0.0
    for i in range(steps):
        if side != (-1) ** i:
            continue
        before = max(0, i - 1)
        after = min(i + 1, steps - 1)
        distances += (after - before) * length * ease(phase, i + 0.06, i + 0.94)
        if i <= phase < i + 1:
            height = 0.092 * sin(pi * float(ease(u, 0.06, 0.94)))
    return float(distances), float(height)


def walk(p, actor, t):
    x = (-1 if actor == 0 else 1) * 0.655
    steps = 6
    period = p.get("pace", 0.43)
    windows = [] if actor else [(0, steps, period, 0.292)]
    if p["prop"] == "lantern":
        windows.append((9.46 + actor * 0.12, 5, 0.451, 0.248))
    offsets = {s: np.zeros(2) for s in [-1, 1]}
    sway = swing = bounce = 0.0
    for start, n, dt, length in windows:
        for s in offsets:
            offsets[s] += stride(t, start, n, dt, length, s)
        phase = (t - start) / dt
        if 0 < phase < n:
            swing = sin(pi * phase)
            bounce = 0.032 * swing * swing
            sway = -0.033 * swing
    z0 = 0 if actor else -(steps - 1) * 0.292
    mid = (offsets[-1][0] + offsets[1][0]) / 2
    base = np.array([x + sway, 0.484 + bounce, z0 + mid])
    feet = {
        s: np.array([x + 0.162 * s, 0.152 + v[1], z0 + v[0]])
        for s, v in offsets.items()
    }
    return base, feet, swing


def link(a, b):
    down = np.asarray(a) - b
    y = down / np.linalg.norm(down)
    x = np.cross(y, [0, 0, 1])
    if np.linalg.norm(x) < 1e-5:
        x = np.cross(y, [1, 0, 0])
    x /= np.linalg.norm(x)
    m = move(*a)
    m[:3, :3] = np.stack((x, y, np.cross(x, y)), 1)
    return m


def knee(a, b):
    d = b - a
    axis = d / np.linalg.norm(d)
    v = np.array([0.0, 0.0, 1.0]) - axis * axis[2]
    h = np.sqrt(max(0.0001, 0.211**2 - np.dot(d, d) / 4))
    return (a + b) * 0.5 + v / np.linalg.norm(v) * h


class Skin:
    """Blend two local transforms around an elbow or knee."""

    def __init__(self, rig, side, arm):
        self.rig = rig
        self.side = side
        self.arm = arm
        self.length = 0.271 if arm else 0.211
        y = np.linspace(-self.length * 2, 0.026, 23)
        points = [((0.116 if arm else 0.124) * (1 + 0.055 * cos(61 * h)), h) for h in y]
        self.verts, self.index = bake(
            [(profile(points, 24), I, rig.cloth if arm else leather)]
        )
        self.weight = ease(
            -self.verts[:, 1:2], self.length - 0.115, self.length + 0.115
        )

    def mesh(self, t):
        pose = self.rig.pose(t)
        a, b = ("arm", "elbow") if self.arm else ("leg", "knee")
        u = pose[a + str(self.side)]
        v = pose[b + str(self.side)] @ move(0, self.length, 0)
        out = self.verts.copy()
        for j in (0, 3):
            xyz = self.verts[:, j : j + 3]

            def apply(m):
                return xyz @ m[:3, :3].T + (m[:3, 3] if j == 0 else 0)

            out[:, j : j + 3] = apply(u) * (1 - self.weight) + apply(v) * self.weight
        return out


class Actor(Rig):
    def __init__(self, plan, actor, cues):
        self.plan = plan
        self.actor = actor
        self.cues = cues
        kind = plan["animals"][actor]
        super().__init__(
            dict(
                animal=kind,
                identity=[2913, 7314][actor],
                coat=plan.get("coats", [])[actor]
                if plan.get("coats")
                else dict(fox="teal", bear="mustard", rabbit="crimson")[kind],
                accessory=dict(fox="goggles", bear="cap", rabbit="flower")[kind],
            )
        )
        if plan.get("accessories") or plan.get("fur"):
            o = self.p.copy()
            if "accessories" in plan:
                o["accessory"] = plan["accessories"][actor]
            if "fur" in plan:
                o["fur"] = plan["fur"][actor]
            super().__init__(o)
        if plan.get("gestures"):
            for side in [-1, 1]:
                label = f"corner{side}"
                piece = self.bone(label, "head", (side * 0.071, -0.259, 0.53))
                ball(piece, (0, 0, 0), (0.042, 0.011, 0.011), ink, 0.43 * side)
        self.skins = [Skin(self, s, arm) for s in [-1, 1] for arm in [True, False]]

    @lru_cache(6)
    def pose(self, t):
        p = self.plan
        i = self.actor
        sgn = 1 - 2 * i
        pos, feet, swing = walk(p, i, t)
        share = ease(t, 2.1, 4.2)
        moveon = ease(t, 8.69, 9.76)
        lantern = p["prop"] == "lantern"
        star = p["prop"] == "star"
        listen = 0
        talk = 0
        for cue in self.cues:
            if cue["speaker"] == i:
                talk += ease(t, cue["start"] - 0.13, cue["start"] + 0.05) * (
                    1 - ease(t, cue["end"], cue["end"] + 0.19)
                )
            else:
                listen += pulse(t, cue["end"] + 0.15, 0.26)
        gaze = ease(t, 1.53, 2.53) if not i else 1 - 0.32 * ease(t, 1.3, 2.7)
        close = ease(t, 4.45, 5.62) * (1 - ease(t, 7.85, 9.42))
        look = (
            sgn
            * (0.78 * gaze + 0.15 * listen + 0.08 * sin(t * 2.7))
            * (1 - 0.87 * moveon)
        )
        bow = 0.04 + 0.24 * close + 0.052 * talk * sin(10 * t) + 0.116 * listen
        if star:
            bow -= 0.44 * moveon
        elif lantern:
            bow -= 0.115 * moveon
        else:
            bow += 0.092 * moveon
        surprise = pulse(t, 8.61 + i * 0.3, 0.47)
        headtilt = sgn * (0.055 * sin(2 * t + i) + 0.175 * listen - 0.18 * surprise)
        smile = wink = 0.0
        for at, actor, g in p.get("gestures", []):
            if actor != i:
                continue
            dt = t - at
            w = pulse(dt, 0, 0.38)
            if g == "smile":
                smile = max(smile, pulse(dt, 0, 1.31))
            if g == "nod":
                bow += 0.21 * cos(10 * dt) * w
            if g == "shake":
                look += 0.28 * sin(11 * dt) * w
            if g == "bow":
                bow += 0.32 * w
            if g == "flinch":
                bow -= 0.22 * pulse(dt, 0, 0.14)
            if g == "tilt":
                headtilt += sgn * 0.23 * w
            if g == "wink":
                wink = pulse(dt, 0, 0.13)
        bodyyaw = sgn * (0.32 * share * (1 - 0.89 * moveon) + 0.045 * swing)
        d = {"hips": move(*pos)}
        d["chest"] = (
            d["hips"]
            @ move(0, 0.025 + 0.012 * sin(t * 3 + i), 0)
            @ turn(bodyyaw)
            @ turn(0.04 * close - 0.067 * surprise, 0)
            @ turn(0.054 * swing, 2)
        )
        d["tail"] = d["hips"] @ self.rest["tail"] @ turn(0.24 * sin(5 * t), 2)
        d["head"] = (
            d["chest"]
            @ self.rest["head"]
            @ turn(look - bodyyaw)
            @ turn(bow, 0)
            @ turn(headtilt, 2)
        )
        blink = max(
            pulse(t, k + i * 0.51, 0.067) for k in [0.94, 2.48, 4.89, 7.55, 10.73]
        )
        width, opening = speech(self.cues, i, t)
        d["mouth"] = (
            d["head"]
            @ self.rest["mouth"]
            @ move(0, -0.022 * opening, 0.045)
            @ scale(width, opening + 0.2 * surprise, 1)
        )
        for s in [-1, 1]:
            if p.get("gestures"):
                k = "corner" + str(s)
                d[k] = (
                    d["head"]
                    @ self.rest[k]
                    @ move(0, 0.009 * smile, 0.018)
                    @ scale(max(0.005, smile * (1 - talk)), 1, 1)
                )
            a = d["hips"][:3, 3] + [0.162 * s, 0, 0]
            b = feet[s]
            mid = knee(a, b)
            d[f"leg{s}"] = link(a, mid)
            d[f"knee{s}"] = link(mid, b)
            d[f"boot{s}"] = move(*b) @ turn(-b[1] + 0.152, 0)
            w = 0
            if s == sgn:
                w = 1 if i == 0 else ease(t, 3.44, 5.27)
                if not lantern:
                    w *= 1 - 0.91 * ease(t, 8.26, 10.37) if star else 1
            if i and s == -sgn:
                w = 0.55 * pulse(t, 3.8, 0.69) + 0.36 * surprise
            d[f"arm{s}"] = (
                d["chest"]
                @ self.rest[f"arm{s}"]
                @ turn(s * (0.16 - 0.07 * w), 2)
                @ turn(-0.06 - 0.96 * w + 0.56 * s * swing * (1 - w) - 0.09 * talk, 0)
            )
            d[f"elbow{s}"] = (
                d[f"arm{s}"]
                @ self.rest[f"elbow{s}"]
                @ turn(-0.25 - 0.76 * w - 0.082 * talk * sin(t * 6), 0)
                @ turn(-0.19 * s * w, 2)
            )
            d[f"paw{s}"] = d[f"elbow{s}"] @ self.rest[f"paw{s}"]
            d[f"ear{s}"] = (
                d["head"]
                @ self.rest[f"ear{s}"]
                @ turn(
                    -s
                    * (
                        0.33
                        + 0.092 * sin(t * 4 + s)
                        + 0.26 * close
                        - 0.25 * surprise
                        + 0.18 * listen
                    ),
                    2,
                )
            )
            d[f"eye{s}"] = (
                d["head"]
                @ self.rest[f"eye{s}"]
                @ scale(
                    1,
                    max(
                        0.053,
                        1
                        - 0.96 * blink
                        + 0.061 * surprise
                        - 0.22 * smile
                        - (0.98 * wink if s == 1 else 0),
                    ),
                    1,
                )
            )
            d[f"pupil{s}"] = (
                d[f"eye{s}"]
                @ self.rest[f"pupil{s}"]
                @ move(
                    0.033 * sgn * (1 - moveon),
                    -0.022 * close + 0.027 * moveon * star,
                    0,
                )
            )
            d[f"brow{s}"] = (
                d["head"]
                @ self.rest[f"brow{s}"]
                @ move(0, 0.046 * surprise + 0.025 * talk + 0.026 * s * listen, 0)
                @ turn(-s * (0.14 + 0.27 * close - 0.27 * surprise), 2)
            )
        return d

    def parts(self):
        return [
            (g, lambda t, k=k: self.pose(t)[k]) for k, g in self.nodes.items() if g
        ] + [(skin, lambda t: I) for skin in self.skins]
