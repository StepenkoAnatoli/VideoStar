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
        for side in [-1, 1]:
            self.nodes[f"arm{side}"].clear()
            self.nodes[f"elbow{side}"].pop(0)
            self.nodes[f"leg{side}"].clear()
            self.nodes[f"boot{side}"][0] = (
                globe(1, 28),
                move(0, -0.018, 0.065) @ scale(0.145, 0.134, 0.197),
                mat("402638", 0.4),
            )
        self.fleece()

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
        self.cloth = jacket
        self.fur = fur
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
        mouth = self.bone("mouth", "head", (0, -0.26, 0.48))
        ball(mouth, (0, 0, 0), (0.096, 0.063, 0.033), ink)
        ball(mouth, (0, -0.022, 0.019), (0.049, 0.019, 0.019), mat("f38c82"))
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

    def fleece(self):
        # Seed short tapered fibres on ellipsoids in bone space.
        rng = np.random.default_rng(self.p["identity"])
        for label, count in [("head", 6900), ("tail", 1700), ("chest", 2200)]:
            (_, m, col) = self.nodes[label][0]
            a = rng.normal(size=(count, 3))
            a /= np.linalg.norm(a, axis=1)[:, None]
            b = np.cross(a, rng.normal(size=a.shape))
            b /= np.linalg.norm(b, axis=1)[:, None]
            c = np.cross(a, b)
            r = rng.uniform(0.003, 0.007, (count, 1))
            length = rng.uniform(0.012, 0.047 if label == "tail" else 0.026, (count, 1))
            base = a * 0.997
            tip = a * (1 + length) + c * 0.009 + np.array([0, -0.013, 0])
            v = np.stack(
                [base - r * b, base + r * b, tip, base - r * c, base + r * c, tip], 1
            ).reshape(-1, 3)
            normals = np.repeat(a, 6, axis=0)
            self.nodes[label].append(
                ((np.column_stack([v, normals]), np.arange(len(v), dtype="i")), m, col)
            )
