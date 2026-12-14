from geometry import *


def mat(c, rough=0.79, metal=0, e=0):
    return paint(c, metal, rough, e)


ink = mat("21152a", 0.3)
ivory = mat("fff1ce")
gold = mat("ffb343", 0.25, 0.76)
leather = mat("532437", 0.49)
white = mat("fffbed", 0.21, 0, 0.74)


def ball(g, p, size, c, rot=0, n=28):
    if np.isscalar(size):
        size = (size,) * 3
    g.append((globe(1, n), move(*p) @ turn(rot, 2) @ scale(*size), c))


def hoop(g, p, r, t, c, axis=0):
    g.append((ring(r, t, 48), move(*p) @ turn(axis, 0), c))


def bar(g, a, b, r, c):
    g.append((*rod(a, b, r), c))


def disk(g, p, r, h, c):
    g.append((cylinder(r, h, 0.02, 40), move(*p), c))


def ease(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def pulse(t, a, d):
    return np.exp(-(((t - a) / d) ** 2))


class Rig:
    def __init__(self, p):
        self.p = p
        self.nodes = {}
        self.parents = {}
        self.rest = {}
        self.design()
        for label, keys in [
            *p.get("bones", {}).items(),
            ("flight", p.get("flight", [[0, 0, 0, 0]])),
        ]:
            if label != "flight" and label not in self.nodes:
                raise ValueError("unknown bone " + label)
            if (
                not keys
                or any(
                    len(row) != 4 or not np.isfinite(row).all() or not 0 <= row[0] <= 12
                    for row in keys
                )
                or any(a[0] >= b[0] for a, b in zip(keys, keys[1:]))
            ):
                raise ValueError("invalid keyframe sequence")

    @staticmethod
    def track(keys, t):
        if t <= keys[0][0]:
            return np.asarray(keys[0][1:])
        for a, b in zip(keys, keys[1:]):
            if t <= b[0]:
                u = ease(t, a[0], b[0])
                return (1 - u) * np.asarray(a[1:]) + u * np.asarray(b[1:])
        return np.asarray(keys[-1][1:])

    def bone(self, name, parent, pos):
        self.parents[name] = parent
        self.rest[name] = move(*pos)
        self.nodes[name] = []
        return self.nodes[name]

    def design(self):
        p = self.p
        fox = p["animal"] == "fox"
        bun = p["animal"] == "rabbit"
        fur = mat(p.get("fur") or ("e66121" if fox else "f4d9bb" if bun else "8e4931"))
        patch = ivory if fox else mat("fff4da" if bun else "e9ab6e")
        jacket = mat(
            dict(
                teal="037c86",
                crimson="b32148",
                mustard="e99619",
                navy="293973",
                violet="8e439b",
            )[p["coat"]]
        )
        scarf = mat("ffac28" if fox else "3b8982" if bun else "88243e")
        rng = np.random.default_rng(p["identity"])
        self.width = rng.uniform(0.96, 1.055)
        root = self.bone("hips", None, (0, 0.43, 0))
        ball(root, (0, 0, 0), (0.313, 0.202, 0.243), leather)
        for s in [-1, 1]:
            hip = self.bone(f"leg{s}", "hips", (s * 0.179, 0, 0))
            ball(hip, (0, -0.133, 0), (0.136, 0.2, 0.14), leather)
            foot = self.bone(f"boot{s}", f"leg{s}", (0, -0.28, 0))
            ball(foot, (0, -0.018, 0.065), (0.165, 0.134, 0.234), mat("402638", 0.4))
            hoop(foot, (0, 0.071, 0), 0.14, 0.025, gold)
        torso = self.bone("chest", "hips", (0, 0.025, 0))
        ball(torso, (0, 0.289, 0), (0.382, 0.427, 0.301), jacket, n=44)
        for i in range(3):
            ball(torso, (0, 0.141 + 0.125 * i, 0.292), (0.036, 0.036, 0.021), gold)
        for k in range(3):
            hoop(torso, (0, 0.58 + 0.053 * k, 0), 0.337 - 0.018 * k, 0.067, scarf)
        for s in [-1, 1]:
            arm = self.bone(f"arm{s}", "chest", (s * 0.312, 0.48, 0))
            ball(arm, (0, -0.124, 0), (0.137, 0.212, 0.137), jacket)
            fore = self.bone(f"elbow{s}", f"arm{s}", (0, -0.271, 0))
            ball(fore, (0, -0.112, 0), (0.12, 0.198, 0.12), jacket)
            hoop(fore, (0, -0.229, 0), 0.097, 0.025, scarf)
            paw = self.bone(f"paw{s}", f"elbow{s}", (0, -0.31, 0))
            ball(paw, (0, -0.021, 0), (0.107, 0.129, 0.107), fur)
            ball(paw, (-s * 0.089, -0.016, 0.046), (0.061, 0.063, 0.059), patch)
        tail = self.bone("tail", "hips", (-0.213, 0.065, -0.137))
        if fox:
            ball(tail, (-0.32, 0.15, -0.17), (0.365, 0.163, 0.163), fur, -0.46)
            ball(tail, (-0.607, 0.31, -0.17), (0.179, 0.108, 0.125), ivory, -0.68)
        else:
            ball(tail, (-0.11, 0.065, -0.16), 0.156, patch)
        head = self.bone("head", "chest", (0, 1.059, 0.035))
        ball(head, (0, 0.009, 0), (0.584 * self.width, 0.513, 0.484), fur, n=64)
        for s in [-1, 1]:
            if fox:
                ball(
                    head,
                    (s * 0.302, -0.176, 0.208),
                    (0.319, 0.195, 0.229),
                    patch,
                    s * 0.25,
                    40,
                )
                ball(
                    head, (s * 0.466, -0.11, 0.157), (0.21, 0.084, 0.133), fur, s * 0.38
                )
            ball(head, (s * 0.112, -0.162, 0.415), (0.165, 0.134, 0.128), patch, n=40)
            ball(
                head,
                (s * 0.367, -0.13, 0.382),
                (0.081, 0.043, 0.028),
                mat("f4896c" if not bun else "f99494"),
                s * 0.12,
            )
            ear = self.bone(f"ear{s}", "head", (s * 0.343, 0.306, 0))
            if fox:
                for off, c, r in [(0, fur, 1), (0.078, mat("7b3341"), 0.66)]:
                    ear.append(
                        (
                            profile(
                                [
                                    (0.015, 0),
                                    (0.211, 0.112),
                                    (0.202, 0.21),
                                    (0.152, 0.32),
                                    (0.045, 0.497),
                                    (0.002, 0.518),
                                ],
                                36,
                            ),
                            move(0, 0.039, off) @ scale(r, r, 0.57 * r),
                            c,
                        )
                    )
            else:
                h = 0.397 if bun else 0.203
                ball(ear, (0, h * 0.59, 0), (0.155 if bun else 0.227, h, 0.119), fur)
                ball(
                    ear,
                    (0, h * 0.625, 0.076),
                    (0.092 if bun else 0.14, h * 0.73, 0.064),
                    mat("e6918d" if bun else "552f35"),
                )
            eye = self.bone(f"eye{s}", "head", (s * 0.224, 0.023, 0.433))
            ball(eye, (0, 0, 0), (0.109, 0.137, 0.056), mat("ffecd5", 0.32), n=36)
            pupil = self.bone(f"pupil{s}", f"eye{s}", (0, 0, 0.032))
            ball(pupil, (0, 0, 0.005), (0.09, 0.115, 0.051), ink, n=36)
            ball(pupil, (0, -0.032, 0.044), (0.062, 0.049, 0.011), mat("784022", 0.32))
            ball(pupil, (0, 0.006, 0.025), (0.068, 0.089, 0.039), mat("130e20", 0.13))
            ball(pupil, (-0.031, 0.045, 0.06), 0.023, white)
            ball(pupil, (0.037, -0.032, 0.06), 0.01, white)
            brow = self.bone(f"brow{s}", "head", (s * 0.232, 0.21, 0.409))
            ball(brow, (0, 0, 0), (0.096, 0.025, 0.025), mat("452030"))
        ball(
            head,
            (0, -0.114, 0.54),
            (0.088, 0.059, 0.048),
            mat("69333f" if bun else "301926", 0.3),
        )
        mouth = self.bone("mouth", "head", (0, -0.255, 0.48))
        ball(mouth, (0, 0, 0), (0.074, 0.044, 0.026), ink)
        ball(mouth, (0, -0.022, 0.019), (0.041, 0.015, 0.009), mat("f38c82"))
        if p["accessory"] == "goggles":
            for s in [-1, 1]:
                hoop(head, (s * 0.158, 0.377, 0.267), 0.142, 0.028, gold, pi / 2)
                ball(
                    head,
                    (s * 0.158, 0.377, 0.265),
                    (0.138, 0.138, 0.033),
                    mat("163b51", 0.19, 0.55),
                )
            bar(head, (-0.054, 0.39, 0.28), (0.054, 0.39, 0.28), 0.025, leather)
        elif p["accessory"] == "flower":
            for a in np.arange(5) * 2 * pi / 5:
                ball(
                    head,
                    (-0.333 + 0.085 * cos(a), 0.32 + 0.085 * sin(a), 0.256),
                    (0.066, 0.06, 0.045),
                    mat("ed5379"),
                )
            ball(head, (-0.333, 0.32, 0.29), 0.063, mat("ffc83d"))
        elif p["accessory"] == "cap":
            for s in [-1, 1]:
                hoop(head, (s * 0.222, 0.012, 0.496), 0.166, 0.012, gold, pi / 2)
            bar(head, (-0.06, 0.015, 0.497), (0.06, 0.015, 0.497), 0.014, gold)
            ball(head, (0, 0.428, -0.012), (0.417, 0.166, 0.378), scarf)
            ball(head, (0, 0.581, 0), 0.077, gold)

    @lru_cache(3)
    def pose(self, t):
        p = self.p
        d = {}
        sleep = p["mood"] == "sleepy"
        shy = p["mood"] == "shy"
        hold = ease(t, 2.38, 3.96) * (1 - ease(t, 8.39, 9.7))
        if p["action"] == "shelter":
            hold = 1 - ease(t, 8.42, 10)
        if p["action"] == "wake":
            hold = 0.66 + 0.34 * pulse(t, 4.46, 0.27) - 0.65 * ease(t, 7.6, 9)
        startle = pulse(t, 1.05, 0.34) if not sleep else pulse(t, 6.83, 0.34)
        lift = pulse(t, 8.67, 0.38)
        if p["end"] == "keep":
            hold = max(hold, ease(t, 6.5, 7.5))
            lift = 0
        recoil = pulse(t, 4.17, 0.34)
        look = (
            0.46 * sin(t * 2.2) * (1 - ease(t, 2.5, 3.9)) if not shy else -0.13
        ) + 0.29 * sin(3 * t) * ease(t, 8.8, 9.54)
        if p.get("ember"):
            look = (
                0.43 * cos((t - 0.09) * 2.6) * (1 - ease(t, 2.2, 3.68))
                - 0.51 * ease(t, 8.34, 9.48)
                + 0.42 * ease(t, 9.75, 11.78)
            )
        if p["end"] == "perch":
            look *= 1 - ease(t, 9.2, 10.6)
        bow = (
            0.135 * hold
            + 0.07 * recoil
            + 0.06 * sin(3 * t) * shy
            - 0.26 * startle
            - 0.33 * ease(t, 8.4, 9.9)
        )
        if sleep:
            bow += 0.31 * (1 - ease(t, 1, 2.8))
        if p["action"] == "catch":
            bow -= 0.34 * (1 - ease(t, 1.2, 3.4))
        d["chest"] = (
            move(0, 0.016 * sin(t * 3.7) + 0.06 * lift - 0.06 * recoil, 0)
            @ turn(0.065 * hold + 0.07 * recoil, 0)
            @ turn(0.21 * look)
        )
        d["head"] = (
            turn(look)
            @ turn(bow, 0)
            @ turn(
                0.09 * sin(2.28 * t)
                + (0.24 * shy - 0.24 * sleep) * pulse(t, 6.22, 1.2),
                2,
            )
        )
        d["tail"] = turn(0.37 * sin(4 * t), 2)
        shut = max(
            pulse(t, k, 0.064)
            for k in p.get(
                "blinks",
                (
                    [0.33, 2.35, 4.19, 7.52, 10.58]
                    if not sleep
                    else [1.78, 3.62, 6.47, 10.31]
                ),
            )
        )
        openeye = max(
            0.055,
            1
            - 0.99 * shut
            - 0.85 * sleep * (1 - ease(t, 0.95, 2.25))
            - 0.4 * shy * pulse(t, 5.44, 0.53),
        )
        d["mouth"] = scale(
            0.82 + 0.47 * ease(t, 6, 8),
            0.27 + 1.2 * startle + 0.58 * lift + 0.48 * ease(t, 8, 10),
            1,
        )
        for s in [-1, 1]:
            d[f"ear{s}"] = turn(
                -s
                * (
                    0.36
                    + 0.092 * sin(3.69 * t + s)
                    + 0.46 * recoil
                    - 0.22 * startle
                    + 0.51 * shy * hold
                    + 0.25 * pulse(t, 7.1 + s * 0.15, 0.15)
                ),
                2,
            )
            d[f"eye{s}"] = scale(1, openeye, 1)
            d[f"pupil{s}"] = move(
                0.036 * np.clip(look * 2 + 0.41 * sin(4 * t) * pulse(t, 2, 0.8), -1, 1),
                -0.024 * hold + 0.026 * (startle + ease(t, 8.4, 9.1)),
                0,
            )
            d[f"brow{s}"] = move(
                0, 0.039 * startle - 0.019 * hold + 0.024 * s * sin(t * 3.9), 0
            ) @ turn(-s * (0.21 + 0.26 * hold - 0.53 * lift), 2)
            w = hold if not sleep or s == 1 else hold * 0.55
            d[f"arm{s}"] = turn(
                s * (0.21 - 0.55 * w + 0.068 * sin(t * 4 + s)), 2
            ) @ turn(-0.19 - 0.77 * w - 0.28 * lift - 0.54 * startle, 0)
            d[f"elbow{s}"] = turn(-0.22 - 0.84 * w - 0.05 * lift, 0) @ turn(
                -s * 0.43 * w, 2
            )
            d[f"paw{s}"] = turn(0.15 * sin(t * 6), 0)
        for at, gesture, strength in p.get("gestures", []):
            dt = t - at
            k = strength * pulse(dt, 0, 0.39)
            if gesture == "nod":
                d["head"] = d["head"] @ turn(0.28 * k * cos(10 * dt), 0)
            if gesture == "shake":
                d["head"] = d["head"] @ turn(0.39 * k * sin(12 * dt))
            if gesture == "tilt":
                d["head"] = d["head"] @ turn(0.34 * k, 2)
            if gesture == "bow":
                d["chest"] = d["chest"] @ turn(0.36 * k, 0)
            if gesture == "flinch":
                d["chest"] = d["chest"] @ turn(-0.21 * strength * pulse(dt, 0, 0.17), 0)
            if gesture in ("blink", "wink"):
                for side in [1] if gesture == "wink" else [-1, 1]:
                    d[f"eye{side}"] = d[f"eye{side}"] @ scale(
                        1, max(0.06, 1 - strength * pulse(dt, 0, 0.094)), 1
                    )
            if gesture == "wave":
                amt = strength * ease(dt, -0.94, -0.43) * (1 - ease(dt, 0.49, 0.92))
                d["arm1"] = turn(1.44 * amt, 2) @ d["arm1"]
                d["elbow1"] = turn((0.93 + 0.49 * sin(dt * 15)) * amt, 2) @ d["elbow1"]
        for label, keys in p.get("bones", {}).items():
            x, y, z = np.radians(self.track(keys, t))
            d[label] = d.get(label, I) @ turn(y) @ turn(x, 0) @ turn(z, 2)
        out = {}
        for k, parent in self.parents.items():
            out[k] = out.get(parent, I) @ self.rest[k] @ d.get(k, I)
        return out

    def target(self, t):
        pose = self.pose(t)
        palms = np.mean([pose[f"paw{s}"][:3, 3] for s in [-1, 1]], 0)
        if self.p["action"] == "wake":
            palms = pose["paw1"][:3, 3]
        return palms + [0, 0.078, 0.129]

    def visitor(self, t):
        p = self.p
        if "flight" in p:
            return self.track(p["flight"], t)
        target = self.target(t)
        if p["action"] == "catch":
            a = np.array(
                [0.59 * cos(t * 2.6), 2.63 - 0.285 * t + 0.19 * sin(t * 3), 0.71]
            )
            target = a + (target - a) * ease(t, 2.24, 4)
        if p["action"] == "wake":
            a = np.array([0.36, 1.02 + 0.055 * sin(t * 3), 0.71])
            target = a + (target - a) * pulse(t, 4.46, 0.48)
        if p["end"] == "keep" and p["action"] == "wake":
            return target + (self.target(t) - target) * ease(t, 6, 7.5)
        a = self.target(8.56)
        if p["action"] == "wake":
            a = np.array([0.36, 1.02 + 0.055 * sin(8.56 * 3), 0.71])
        if t > 8.56 and p["end"] != "keep":
            k = ease(t, 8.56, 10.18)
            high = np.array(
                [0.57 * sin(3.45 * (t - 8.56)), 2.72 + 0.31 * sin(t * 4.5), 0.83]
            )
            target = a + (high - a) * k
            if p.get("ember"):
                target[0] = (
                    a[0] - 0.69 * ease(t, 8.56, 9.21) + 0.67 * ease(t, 9.8, 11.64)
                )
                target[1] = a[1] + 1.85 * ease(t, 8.56, 10.72)
            if p["end"] == "perch":
                end = (pose := self.pose(t))["head"] @ np.array([0, 0.799, 0.03, 1])
                target += (end[:3] - target) * ease(t, 10.22, 11.37)
            else:
                target[1] += ease(t, 10.4, 12) * (0.94 if p.get("ember") else 1.64)
        return np.array(target)

    def scene(self):
        parts = [(g, lambda t, k=k: self.pose(t)[k]) for k, g in self.nodes.items()]
        g = []
        prop = self.p["prop"]
        glow = mat("ffb829", 0.32, 0.14, 2.34)
        if prop == "star":
            for i in range(5):
                a = i * 2 * pi / 5
                g.append(
                    (
                        profile(
                            [
                                (0.096, 0),
                                (0.075, 0.074),
                                (0.014, 0.198),
                                (0.001, 0.204),
                            ],
                            20,
                        ),
                        turn(a, 2) @ scale(1, 1, 0.59),
                        glow,
                    )
                )
            ball(g, (0, 0, 0), (0.11, 0.11, 0.082), glow)
        else:
            ball(g, (0, 0, 0), (0.089, 0.126, 0.085), ink)
            for y in [-0.063, 0, 0.057]:
                hoop(g, (0, y, 0), 0.084 - abs(y) * 0.26, 0.019, gold)
            ball(g, (0, 0.107, 0.021), 0.075, leather)
            for s in [-1, 1]:
                ball(g, (s * 0.029, 0.121, 0.081), 0.014, white)
                bar(g, (0, 0.14, 0.03), (s * 0.068, 0.208, 0.023), 0.007, ink)
                wing = []
                for i in range(2 if prop == "butterfly" else 1):
                    col = (
                        mat("00cee3" if not i else "3c87fd", 0.37, 0.21, 0.69)
                        if prop == "butterfly"
                        else ivory
                    )
                    y = 0.102 - i * 0.166
                    ball(
                        wing,
                        (s * 0.147, y, 0),
                        (0.158 - i * 0.044, 0.095, 0.027),
                        col,
                        s * (0.57 - 1.01 * i),
                    )
                    for m in range(3):
                        ball(
                            wing,
                            (
                                s * (0.119 + 0.044 * m),
                                y + 0.044 * (m - 1) * (1 - 2 * i),
                                0.024,
                            ),
                            0.014,
                            white,
                        )

                def flap(t, s=s):
                    active = 0.19 + 0.81 * ease(t, 5.12, 7.55)
                    return move(*self.visitor(t)) @ turn(
                        s * (0.34 + 0.84 * sin(26 * t) * active), 1
                    )

                parts.append((wing, flap))
        parts.append(
            (
                g,
                lambda t: (
                    move(*self.visitor(t))
                    @ turn(t * 1.65 if prop == "star" else 0.1 * sin(t * 4), 2)
                ),
            )
        )
        if self.p.get("ember"):
            for i in range(11):
                motes = []
                ball(
                    motes,
                    (0, 0, 0),
                    0.014 + 0.004 * (i % 3),
                    mat("ffce6a", 0.39, 0, 3),
                    n=10,
                )

                def drift(t, i=i):
                    v = max(0, t - 7.24 - 0.075 * i)
                    radius = 0.34 + 0.15 * sin(i)
                    return move(
                        *(
                            self.visitor(max(t - 0.045 * i, 0))
                            + np.array(
                                [
                                    radius * sin(4 * v + i),
                                    0.19 * cos(i + v * 3),
                                    radius * cos(4 * v + i),
                                ]
                            )
                        )
                    ) @ scale(
                        *(
                            [max(0.0001, ease(v, 0, 0.26) * (1 - ease(v, 2.2, 3.15)))]
                            * 3
                        )
                    )

                parts.append((motes, drift))
        return parts
