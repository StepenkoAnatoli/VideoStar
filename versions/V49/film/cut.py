"""The cut: the chosen parts one after the other, a shake on every blow, glow, grade, grain, and the sound."""
import os, subprocess, tempfile
import cv2
import numpy as np
from . import hand, look, make, plan, sound

W, H = 1920, 1080


def finished(film, k, folder):
    """The enlarged clip is there: made for this very part of this very take, or put there by hand."""
    return make.there(plan.finish_job(film["cut"][k], film), folder, make.notes(folder))


def clip(film, k, folder):
    """The pictures of one entry of the cut: the enlarged clip, or else the take itself, a free preview."""
    c = film["cut"][k]; n = plan.length(c); name = plan.finish_job(c, film)["out"]; p = os.path.join(folder, name)
    if finished(film, k, folder):
        F = look.frames(p)
        if len(F) != n: raise ValueError(f"{name} was put there by hand and has {len(F)} pictures, the plan needs {n}")
        return F
    p = os.path.join(folder, plan.take(c["shot"], c["take"])); F = look.frames(p) if os.path.exists(p) else []
    if len(F) <= c["to"]: raise ValueError(f"{p}: {len(F)} pictures, the cut needs {c['to'] + 1}")
    if plan.anime(film): return [F[i] for i in plan.held(c)]
    return [F[c["from"] + min(int(i * c.get("fps", plan.FPS) / plan.OUT + 1e-9), c["to"] - c["from"])] for i in range(n)]


class Finish:
    """What is the same for every picture. Made once."""
    def __init__(s, size=(W, H), seed=4):
        s.w, s.h = size; s.g = np.random.default_rng(seed); u = np.arange(256) / 255; c = u ** .93; c = np.clip(c + .03 * (c - .5) * c * (1 - c) * 4, 0, 1)
        s.lut = (np.stack([c * .985 + .012 * (1 - c) ** 4, c * .995 + .004 * (1 - c) ** 4, np.clip(c * 1.01, 0, 1)], 1) * 255).clip(0, 255).astype(np.uint8)[None]
        y, x = np.mgrid[0:s.h, 0:s.w].astype(np.float32); v = 255 * (1 - .17 * np.clip(((x / s.w - .5) ** 2 * 1.5 + (y / s.h - .5) ** 2 * 1.6) * 2, 0, 1)); s.dark = cv2.merge([v.astype(np.uint8)] * 3); s.grain = []
        for _ in range(4): q = cv2.GaussianBlur(s.g.normal(0, 1, (s.h + 64, s.w + 64)).astype(np.float32), (0, 0), .8) * 4.5; s.grain.append((q.clip(0, 60).astype(np.uint8), (-q).clip(0, 60).astype(np.uint8)))

    def __call__(s, im, n, hits):
        im = cv2.LUT(hand.place(im, s.w, s.h, *hand.shake(n, hits, 1.02)), s.lut)
        br = cv2.subtract(cv2.resize(im, (s.w // 4, s.h // 4), interpolation=cv2.INTER_AREA), (135, 135, 135, 0)); gl = cv2.addWeighted(cv2.GaussianBlur(br, (0, 0), 4), .16, cv2.GaussianBlur(br, (0, 0), 19), .19, 0)
        im = cv2.multiply(cv2.add(im, cv2.resize(gl, (s.w, s.h))), s.dark, scale=1 / 255); x, y = s.g.integers(0, 64, 2); a, b = (q[y:y + s.h, x:x + s.w] for q in s.grain[n % 4])
        return cv2.subtract(cv2.add(im, cv2.merge([a] * 3)), cv2.merge([b] * 3))


def film(film, folder, out, size=(W, H)):
    """Writes the film and says how long it is, when each part begins and how much moves."""
    if not film.get("cut"): raise ValueError("the plan has no cut yet")
    if not out.lower().endswith(".mp4"): raise ValueError(f"{out}: the film's name ends in .mp4")
    if not os.path.isdir(os.path.dirname(out) or "."): raise ValueError(f"{out}: there is no folder {os.path.dirname(out)}")
    own = {j["out"] for q in ("start", "takes", "finish") for j in plan.jobs(film, q)} | {make.NOTE}
    if os.path.basename(out).lower() in own and os.path.realpath(os.path.dirname(out) or ".") == os.path.realpath(folder): raise ValueError(f"{out} is a file of the plan: give the film another name")
    hits = [(at, sound.WHAT[what][3]) for at, what, *_ in sound.cues(film) if sound.WHAT[what][3]]; T = plan.starts(film); rough = [k + 1 for k in range(len(film["cut"])) if not finished(film, k, folder)]; late = make.behind(film, folder); old = [k + 1 for k, c in enumerate(film["cut"]) if plan.take(c["shot"], c["take"]) in late]; half = out + ".part.mp4"
    try: N = render(film, folder, half, size, hits); os.replace(half, out)
    finally:
        if os.path.exists(half): os.remove(half)
    return dict(seconds=round(N / plan.OUT, 2), starts=[round(x, 2) for x in T[:-1]], **{"not finished": rough, "from an earlier plan": old}, **look.moving(out))


def render(film, folder, half, size, hits):
    with tempfile.TemporaryDirectory() as d:
        L = sound.mix(film, d + "/s.wav"); N = round(L * plan.OUT); fin = hand.Cel(size) if plan.anime(film) else Finish(size); n = 0; B = [(round(t * plan.OUT), at) for t, at in plan.blows(film)]
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", str(plan.OUT), "-i", "-", "-i", d + "/s.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", half], stdin=subprocess.PIPE)
        try:
            for k in range(len(film["cut"])):
                l = film["cut"][k].get("lines"); P = plan.held(film["cut"][k]) if l else []; ink = None
                for i, im in enumerate(clip(film, k, folder)):
                    if l and l.get("from", 0) <= P[i] <= l.get("to", 81):
                        if ink is None: ink = hand.PAPER if im.mean() < 100 else hand.INK                                # ink does not show at night
                        im = hand.spikes(im, l["at"], P[i], ink=ink)                                                    # new lines with every drawing
                    im = fin(im, n, hits)
                    for b, at in B:
                        if b <= n < b + plan.BLOW: im = hand.blow(im, n - b, at, b)
                    p.stdin.write(im.tobytes()); n += 1
            for _ in range(N - n): p.stdin.write(bytes(size[0] * size[1] * 3))
        finally: p.stdin.close(); bad = p.wait()
    if bad: raise ValueError("ffmpeg failed")
    return N
