"""Unit tests for the V40 studio. Run from versions/V40: python -m unittest -v

Pure tests run anywhere with numpy and Pillow; tests that decode or write media skip
without FFmpeg, and the JS maths test skips without Node.
"""
import copy, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, threading, time, unittest
import urllib.parse
import numpy as np

from studio import ROOT, physics, perception, checks, concepts, render
from studio import film as filmlib, imports
from studio import cut, review, reference
from studio.ledger import Ledger, BudgetExceeded

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
HAVE_NODE = shutil.which("node") is not None


def chromium_launches() -> bool:
    """Playwright launches a Chromium here as the renderer does: a stylesheet that is not UTF-8,
    with bytes past ASCII, is decoded by it (GPT's review R28-F2)."""
    if not HAVE_NODE:
        return False
    if not hasattr(chromium_launches, "got"):
        from tests.test_render import _launches
        chromium_launches.got = _launches(os.environ.get("VS_CHROMIUM"))
    return chromium_launches.got
FILM = os.path.join(ROOT, "productions", "holdshort", "film.json")
BOARD = os.path.join(ROOT, "productions", "holdshort", "concepts.json")


def drift(n=90, fps=30, step_fps=None, size=64):
    """A sine grating drifting right; with step_fps its position updates at that rate only."""
    x = np.arange(size)[None, :]
    out = []
    for k in range(n):
        t = k / fps
        if step_fps:
            t = math.floor(t * step_fps + 1e-9) / step_fps
        out.append(np.repeat(0.5 + 0.4 * np.sin(2 * np.pi * (x - 16 * t) / 16), size, axis=0))
    return np.array(out, dtype=np.float32)


def x264(path, frames, fps=30):
    """8-bit RGB frames encoded as the renderer encodes them, then decoded as the checks decode."""
    h, w = frames[0].shape[:2]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
                    "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-r", str(fps), path],
                   input=np.stack(frames).tobytes(), check=True)
    return perception.frames(path)


class TestPerception(unittest.TestCase):
    def test_smooth_motion_has_no_cadence_fault(self):
        self.assertEqual(perception.cadence(drift(), 30), [])

    def test_24fps_motion_in_30fps_video_is_found(self):
        found = perception.cadence(drift(step_fps=24), 30)
        self.assertTrue(found)
        self.assertTrue(all(abs(c["effective_fps"] - 24) <= 1 for c in found), found)
        self.assertGreaterEqual(max(c["tiles"] for c in found), 32)

    def test_low_update_rates_in_high_frame_rate_video_are_found(self):
        # GPT review R10-F1: a hold counted only with motion within two frames on both sides,
        # and a tile was judged only where a quarter of its frames moved, so motion updated on
        # 15 of 60 frames read about 31 fps, and on 12 of 60 or 24 of 120 was not found at all
        for fps, step in ((60, 15), (60, 12), (60, 10), (60, 6), (120, 24), (120, 12)):
            found = perception.cadence(drift(n=2 * fps, fps=fps, step_fps=step), fps)
            self.assertEqual([c["tiles"] for c in found], [64, 64], (fps, step))
            self.assertTrue(all(abs(c["effective_fps"] - step) <= 0.5 for c in found), (fps, step, found))
        # moving on every frame, with one pause of a tenth of a second, or two in the same
        # second, is not stepping: it takes three moves and holds in a second
        smooth = drift(n=200, fps=60)
        for pauses in ((30,), (20, 45)):
            seq = [k for k in range(120) for _ in range(7 if k in pauses else 1)][:120]
            self.assertEqual(perception.cadence(smooth[seq], 60), [], pauses)

    @unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
    def test_12fps_motion_in_60fps_video_is_found_as_encoded(self):
        # GPT review R10-F1, as GPT made it: the left half a checkerboard updating on every fifth
        # frame, the right half moving on every frame, encoded as the renderer encodes
        W = 320
        yy, xx = np.mgrid[0:W, 0:W]
        def frame(i):
            k = i // 5 * 5
            g = np.where(xx < W // 2, ((xx + 2 * k) // 16 + yy // 16) % 2, ((xx + 2 * i) // 16 + yy // 16) % 2)
            return np.repeat((g * 200 + 28)[..., None], 3, 2).astype(np.uint8)
        with tempfile.TemporaryDirectory() as d:
            found = perception.cadence(x264(os.path.join(d, "v.mp4"), [frame(i) for i in range(120)], 60), 60)
        self.assertEqual([c["tiles"] for c in found], [32, 32])
        self.assertTrue(all(abs(c["effective_fps"] - 12) <= 0.5 for c in found), found)
        self.assertTrue(all(x < 4 for c in found for x, _ in c["where"]), found)

    def test_colour_moving_on_every_frame_does_not_hide_stepping(self):
        # GPT review R9-F1: the cadence took, in each tile, the largest of the planes' changes
        # before it looked for held frames, so colour moving on every frame filled in the frames
        # where the brightness held, and brightness stepping at 15 fps read as smooth; colour
        # stepping under smooth brightness was hidden the same way. Planes as frames() gives them,
        # at the 160 px analysis width of a preview in each format
        def planes(w, h, luma_step, colour_step, n=60):
            """Y: vertical stripes moving 2 px a frame on average; U: horizontal stripes moving 1 px
            a frame on average; V flat. A step of k moves every k-th frame; 0 never moves."""
            x, yc = np.arange(w)[None, :], np.arange((h + 1) // 2)[:, None]
            q = lambda a: (np.round(a * 255) / 255).astype(np.float32)
            at = lambda k, step, speed: (k // step) * step * speed if step else 0
            Y = [np.repeat(q(0.5 + 0.39 * np.sin(2 * np.pi * (x - at(k, luma_step, 2)) / 32)), h, axis=0) for k in range(n)]
            U = [np.repeat(q(0.5 + 0.31 * np.sin(2 * np.pi * (yc - at(k, colour_step, 1)) / 16)), (w + 1) // 2, axis=1)
                 for k in range(n)]
            return np.array(Y), np.array(U), np.full((n, (h + 1) // 2, (w + 1) // 2), 0.5, np.float32)
        for fmt, (w, h), tiles in (("short", (160, 284), 112), ("portrait", (160, 200), 80),
                                   ("square", (160, 160), 64), ("cinematic", (160, 90), 32)):
            for name, luma_step, colour_step, steps in (("brightness steps under smooth colour", 2, 1, True),
                                                        ("colour steps under smooth brightness", 1, 2, True),
                                                        ("colour steps alone", 0, 2, True),
                                                        ("colour moves smoothly alone", 0, 1, False),
                                                        ("both move smoothly", 1, 1, False)):
                found = perception.cadence(planes(w, h, luma_step, colour_step), 30)
                if not steps:
                    self.assertEqual(found, [], (fmt, name))
                    continue
                self.assertEqual([c["tiles"] for c in found], [tiles, tiles], (fmt, name))
                self.assertTrue(all(abs(c["effective_fps"] - 15) <= 1 for c in found), (fmt, name, found))

    def test_stepping_in_the_last_rows_of_the_picture_is_found(self):
        # GPT review R10-F5: the tiles were whole multiples of the grid, and the rows left over were
        # not watched: 4 of a short preview's 284 rows (2 of its colour's 142), 2 of a cinematic
        # preview's 90. Stripes moving 2 px a frame, held every other frame, in those rows alone
        # of a still grey picture, as frames() gives the planes at the 160 px analysis width
        def planes(h, rows, colour=False, n=60):
            x = np.arange(160)[None, :]
            Y = np.full((n, h, 160), 0.5, np.float32)
            U = np.full((n, (h + 1) // 2, 80), 0.5, np.float32)
            for k in range(n):
                at = k // 2 * 2 * 2
                if colour:
                    U[k, -(rows // 2):] = (np.round((0.5 + 0.3 * np.sin(2 * np.pi * (x[:, :80] - at / 2) / 8)) * 255) / 255)
                else:
                    Y[k, -rows:] = (np.round((0.5 + 0.4 * np.sin(2 * np.pi * (x - at) / 16)) * 255) / 255)
            return Y, U, np.full_like(U, 0.5)
        for fmt, h, rows, colour in (("short", 284, 4, False), ("short colour", 284, 4, True),
                                     ("cinematic", 90, 2, False)):
            found = perception.cadence(planes(h, rows, colour), 30)
            gy = max(1, int(round(8 * h / 160)))
            self.assertEqual([c["tiles"] for c in found], [8, 8], fmt)
            self.assertTrue(all(abs(c["effective_fps"] - 15) <= 0.5 for c in found), (fmt, found))
            self.assertTrue(all(y == gy - 1 for c in found for _, y in c["where"]), (fmt, found))

    @unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
    def test_a_slow_8bit_fade_is_not_stepping(self):
        # The breaker's review of the per-plane cadence: a fade or a dip to a colour, drawn in
        # 8-bit and encoded as the renderer encodes, changes the plain parts of the picture by
        # less than one level a frame, so U, V (and Y in a half dip) change a level on some frames
        # and not on others. Judged in each plane on its own, that read as stepping in most of the
        # picture. A moving texture over a plain wall, dipping over 2 s; held every third frame,
        # the texture's tiles must still step at 20 fps
        W, H, n, band = 270, 480, 60, 186        # a short-format preview; texture in rows 0-185
        x = np.arange(W)[None, :]
        def clip(path, dip, hold_every=0):
            frames = []
            for i in range(n):
                k = i - 1 if hold_every and i % hold_every == hold_every - 1 else i
                a = k / (n - 1)
                f = np.empty((H, W, 3))
                f[:] = (0.45, 0.45, 0.5)
                f[:band] = np.repeat(0.5 + 0.35 * np.sin(2 * np.pi * (x - 1.5 * k) / 24), band, axis=0)[..., None]
                frames.append(np.clip(np.round((f * (1 - a) + np.array(dip) * a) * 255), 0, 255).astype(np.uint8))
            return x264(path, frames)
        with tempfile.TemporaryDirectory() as d:
            for name, dip in (("warm", (0.6, 0.35, 0.15)), ("blue", (0.2, 0.35, 0.6)),
                              ("half way to warm", (0.525, 0.4, 0.325))):
                self.assertEqual(perception.cadence(clip(os.path.join(d, "smooth.mp4"), dip), 30), [], name)
                held = perception.cadence(clip(os.path.join(d, "held.mp4"), dip, hold_every=3), 30)
                # the texture ends half way down tile row 5 of 14 (its edge is not on a tile's
                # edge, where the scaling and the half-size colour spread it into the next row): 48 tiles
                self.assertEqual([c["tiles"] for c in held], [48, 48], name)
                self.assertTrue(all(abs(c["effective_fps"] - 20) <= 1 for c in held), (name, held))
                self.assertTrue(all(y <= 5 for c in held for _, y in c["where"]), (name, held))

    @unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
    def test_small_lights_moving_over_a_fade_are_not_stepping(self):
        # The breaker's review of the 3-level floor: a plain wall dipping to a colour steps a
        # level at a time, and where a small light moves smoothly over it, a tile changed by the
        # wall's step on some frames and by the light alone on the others. The light lifted the
        # tile's largest pixel change past the floor, so the tile was judged, and stepped
        W, H, n = 270, 480, 60
        yy, xx = np.mgrid[0:H, 0:W]
        def clip(path, k, dip):
            spots = [(30 + (37 * i) % 210, 40 + (83 * i) % 400) for i in range(k)]
            frames = []
            for i in range(n):
                a = i / (n - 1)
                f = np.empty((H, W, 3))
                f[:] = (0.45, 0.45, 0.5)
                for x0, y0 in spots:       # a light a pixel wide, half a pixel a frame
                    f += 0.3 * np.exp(-((xx - x0 - 0.5 * i) ** 2 + (yy - y0) ** 2) / 2)[..., None]
                if dip:
                    f = f * (1 - a) + np.array(dip) * a
                frames.append(np.clip(np.round(f * 255), 0, 255).astype(np.uint8))
            return x264(path, frames)
        with tempfile.TemporaryDirectory() as d:
            for k in (6, 40):
                for dip in ((0.6, 0.35, 0.15), (0.0, 0.0, 0.0), None):
                    self.assertEqual(perception.cadence(clip(os.path.join(d, "v.mp4"), k, dip), 30), [], (k, dip))

    @unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
    def test_a_faint_texture_held_on_some_frames_is_found(self):
        # The breaker's review of the 3-level floor: a soft texture 20 levels from dark to light,
        # panning slowly, moves no pixel more than about 3 levels a frame, so the floor took it
        # for a fade: held on every fifth frame it was found in 1 tile of 112, and at 60 fps, where
        # each frame moves half as far, in none
        W, H = 270, 480
        x = np.arange(W)[None, :]
        def clip(path, fps, hold_every):
            frames = []
            for i in range(2 * fps):
                k = i - 1 if hold_every and i % hold_every == hold_every - 1 else i
                f = np.empty((H, W, 3))
                f[:] = (0.08, 0.10, 0.18)      # night
                f += np.repeat(10 / 255 * np.sin(2 * np.pi * (x - 25 * k / fps) / 27), H, axis=0)[..., None]
                frames.append(np.clip(np.round(f * 255), 0, 255).astype(np.uint8))
            return x264(path, frames, fps)
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            for fps in (30, 60):
                self.assertEqual(perception.cadence(clip(v, fps, 0), fps), [], fps)
            held = perception.cadence(clip(v, 30, 5), 30)
            self.assertEqual([c["tiles"] for c in held], [112, 112])
            self.assertTrue(all(abs(c["effective_fps"] - 24) <= 1 for c in held), held)
            # at 60 fps the texture moves less than a level on some frames, so the rate reads
            # low (about 31 fps where 40 are shown); the stepping is found on every tile
            held = perception.cadence(clip(v, 60, 3), 60)
            self.assertEqual([c["tiles"] for c in held], [112, 112])
            self.assertTrue(all(c["effective_fps"] <= 45 for c in held), held)

    def test_a_few_holds_bunched_in_part_of_a_second_are_not_stepping(self):
        # GPT review R11-F4: x264 in FFmpeg 7.1.6 held the faint texture above, drawn on every
        # frame at 60 fps, on frames 7, 12 and 17 of a second and on none after, in some tiles;
        # counted with only the changes just before them, three holds read as one frame in six,
        # stepping in 26 tiles at 49 fps, and the test above failed there. A picture updated at a
        # lower rate holds throughout the time it moves. The same holds bunched in part of each
        # second are not stepping; held on every fifth frame throughout, it is found at 48 fps
        f = np.fft.rfft2(np.random.default_rng(5).standard_normal((160, 480)))
        f *= np.exp(-(np.fft.rfftfreq(480)[None, :] ** 2 + np.fft.fftfreq(160)[:, None] ** 2) * (4 * np.pi) ** 2 / 2)
        tex = np.fft.irfft2(f, s=(160, 480))
        tex, xs = (tex - tex.min()) / (tex.max() - tex.min()), np.arange(480)
        def clip(held):
            out, k = [], 0
            for i in range(120):
                if i % 60 not in held:
                    k = i
                out.append(np.round((0.1 + 0.8 * np.array([np.interp(np.arange(160) + 20 + 1.5 * k, xs, r)
                                                           for r in tex])) * 255) / 255)
            return np.array(out, np.float32)
        for held in ({7, 12, 17}, {3, 8, 13, 18}):
            self.assertEqual(perception.cadence(clip(held), 60), [], held)
        found = perception.cadence(clip(set(range(4, 60, 5))), 60)
        self.assertEqual([(c["tiles"], c["uncertain"]) for c in found], [(64, 0)] * 2)
        self.assertTrue(all(abs(c["effective_fps"] - 48) <= 0.5 for c in found), found)

    @unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
    def test_a_still_texture_fading_by_multiplying_is_not_stepping(self):
        # GPT review R10-F2: a still checkerboard fading by multiplying changes its light squares
        # more than its dark ones, so taking away a tile's shared change left the difference, and
        # the encoder steps it: as encoded it read as stepping in 22 tiles at about 23 fps (rate
        # 1) and in 32 at about 24 fps (rate 2). Motion held every third frame over the same
        # fade, in the whole picture or its top half, must still be found, and motion on every
        # frame over it must not
        W = 270
        yy, xx = np.mgrid[0:W, 0:W]
        def clip(path, rate, move=False, hold_every=0, rows=W):
            frames = []
            for i in range(60):
                k = i - 1 if hold_every and i % hold_every == hold_every - 1 else i
                shift = 3 * k // 2 if move else 0          # 1.5 px a frame
                m = np.where(yy < rows, ((xx + shift) // 16 + yy // 16) % 2, (xx // 16 + yy // 16) % 2)
                f = np.clip(np.round(16 + (30 + 160 * m) * (0.25 + rate * i / 190)), 0, 255).astype(np.uint8)
                frames.append(np.repeat(f[..., None], 3, 2))
            return x264(path, frames)
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            for rate in (1.0, 2.0):
                self.assertEqual(perception.cadence(clip(v, rate), 30), [], rate)
                self.assertEqual(perception.cadence(clip(v, rate, move=True), 30), [], rate)
                for rows, tiles in ((W, 64), (W // 2, 32)):
                    found = perception.cadence(clip(v, rate, move=True, hold_every=3, rows=rows), 30)
                    self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in found],
                                     [(tiles, 20.0, 0)] * 2, (rate, rows))

    def test_stepping_that_keeps_the_order_of_its_pixels_is_uncertain(self):
        # GPT review R10-F2: where the cause cannot be established, say so. A change of tone that
        # is not a gain (a curve, here, over a still picture of four levels, two of them clipping)
        # is not taken away, and stepping (the curve updated on every other frame, as an encoder
        # steps a slow change) reads as such; but a change of tone keeps the order of the
        # picture's pixels, and the tiles are said to be uncertain. The same picture moving,
        # held on every other frame, is motion
        yy, xx = np.mgrid[0:160, 0:160]
        q = lambda a: (np.round(np.clip(a, 0, 1) * 255) / 255).astype(np.float32)
        lv = ((xx // 8 + 2 * (yy // 8)) % 4) / 3.0
        curve = np.array([q(0.5 + (lv - 0.5) * (1 + 2 * a) - 2.5 * a * (lv - 0.5) ** 3) for a in np.arange(60) // 2 * 2 / 59])
        found = perception.cadence(curve, 30)
        self.assertEqual([c["tiles"] for c in found], [64, 64])
        self.assertTrue(all(c["uncertain"] == c["tiles"] for c in found), found)
        moving = np.array([q(((xx + k // 2 * 2) // 8 + 2 * (yy // 8)) % 4 / 3.0) for k in range(60)])
        found = perception.cadence(moving, 30)
        self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in found], [(64, 15.0, 0)] * 2)

    def test_a_plane_stepping_for_certain_gives_the_rate_it_steps_at(self):
        # GPT review R11-F5: the planes were merged tile by tile at the largest held fraction any
        # showed, and uncertain only where all were, so a tone curve stepped on every other frame in
        # the brightness (15 fps, uncertain) gave its rate to a texture stepping for certain at 24
        # fps in the colour, and the tiles read 15 fps for certain
        yy, xx = np.mgrid[0:160, 0:160]
        q = lambda a: (np.round(np.clip(a, 0, 1) * 255) / 255).astype(np.float32)
        lv = ((xx // 8 + 2 * (yy // 8)) % 4) / 3.0
        y = np.array([q(0.5 + (lv - 0.5) * (1 + 2 * a) - 2.5 * a * (lv - 0.5) ** 3) for a in np.arange(60) // 2 * 2 / 59])
        cy, cx = np.mgrid[0:80, 0:80]
        u = np.array([q(0.3 + 0.4 * (((cx + 2 * (k * 24 // 30)) // 8 + 2 * (cy // 8)) % 4) / 3.0) for k in range(60)])
        v = np.full_like(u, 0.5)
        self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in perception.cadence(y, 30)],
                         [(64, 15.0, 64)] * 2)
        self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in perception.cadence((u, u, v), 30)],
                         [(64, 24.0, 0)] * 2)
        found = perception.cadence((y, u, v), 30)
        self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in found], [(64, 24.0, 0)] * 2)
        # GPT review R12-F5: with the colour's texture in the top row of tiles alone, the other 56
        # tiles stepped uncertain at 15 fps, and the window took the median of all 64, and its
        # place from them: 15 fps, all six "where" tiles uncertain. The tiles that step for
        # certain give the window's rate and place; the uncertain ones are still counted
        u[:, 10:] = 0.5
        found = perception.cadence((y, u, v), 30)
        self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in found], [(64, 24.0, 56)] * 2)
        self.assertEqual([sorted({row for _, row in c["where"]}) for c in found], [[0]] * 2)
        self.assertEqual([len(c["where"]) for c in found], [6] * 2)

    def test_a_soft_edge_moving_is_not_taken_for_a_change_of_tone(self):
        # The breaker's review of 981f6d7: a soft edge moving within a tile changes each pixel by an
        # amount that follows its level, as a gain and an offset do, and taking them away left no
        # motion: a soft horizon 8 px wide, tilting 30 px a second, updated 20 or 15 times a second
        # in a 30 fps short, read as smooth, and 4 px wide as uncertain. Planes as frames() gives
        # them, at a short's analysis size
        yy = np.arange(284)[:, None] * np.ones((1, 160))
        def tilt(width, step, speed=30.0):
            times = [math.floor(k / 30 * step + 1e-9) / step if step else k / 30 for k in range(60)]
            return np.array([np.round((0.12 + 0.6 / (1 + np.exp((yy - 120 - speed * t) / width))) * 255) / 255
                             for t in times], np.float32)
        for width, speed, steps in ((4, 30.0, (20, 15)), (8, 30.0, (20, 15)), (8, 60.0, (24,))):
            self.assertEqual(perception.cadence(tilt(width, None, speed), 30), [], (width, speed))
            for step in steps:
                found = perception.cadence(tilt(width, step, speed), 30)
                self.assertEqual(len(found), 2, (width, speed, step, found))
                self.assertTrue(all(c["tiles"] >= 8 for c in found), (width, speed, step, found))

    def test_stepping_that_a_shift_gives_is_not_uncertain(self):
        # The breaker's review of 981f6d7: a sine grating drifting, updated 15 times a second in a
        # 60 fps video, read as stepping in 64 tiles, all of them uncertain, so the fault was not
        # major: within a tile it moves a fraction of its period, and keeps the order of its pixels
        # as a change of tone does. A shift of the tile gives its change, and does so for every rate
        for fps, step in ((60, 15), (30, 15), (30, 10), (30, 20), (50, 25), (25, 15), (60, 12)):
            found = perception.cadence(drift(n=2 * fps, fps=fps, step_fps=step), fps)
            self.assertEqual([(c["tiles"], c["uncertain"]) for c in found], [(64, 0)] * 2, (fps, step))
            self.assertTrue(all(abs(c["effective_fps"] - step) <= 0.5 for c in found), (fps, step, found))

    def test_smooth_motion_swinging_back_and_forth_is_not_stepping(self):
        # The breaker's review of 981f6d7: smooth motion slows to nothing where it turns, and a frame
        # or two there change by less than a fifth of the rest, so a soft texture swinging 2.5
        # times a second, drawn on every frame of a 60 fps video, read as stepping in 64 tiles at
        # 50 fps, and so at 2 to 4.25 swings a second in 24, 25, 30 and 48 fps. The same swing
        # updated on every other frame still steps
        rng = np.random.default_rng(5)
        f = np.fft.rfft2(rng.standard_normal((160, 224)))
        f *= np.exp(-(np.fft.rfftfreq(224)[None, :] ** 2 + np.fft.fftfreq(160)[:, None] ** 2) * (4 * np.pi) ** 2 / 2)
        tex = np.fft.irfft2(f, s=(160, 224))
        tex = (tex - tex.min()) / (tex.max() - tex.min())
        xs = np.arange(224)
        def swing(fps, rate, step=1):
            out = []
            for k in range(2 * fps):
                dx = 4 * (1 - math.cos(2 * math.pi * rate * (k // step * step) / fps)) / 2
                out.append(np.round((0.1 + 0.8 * np.array([np.interp(np.arange(160) + 20 + dx, xs, r) for r in tex])) * 255) / 255)
            return np.array(out, np.float32)
        for fps, rate in ((60, 2.5), (48, 2.0), (25, 3.0), (24, 2.25), (30, 4.25)):
            self.assertEqual(perception.cadence(swing(fps, rate), fps), [], (fps, rate))
        for fps, rate in ((60, 2.5), (30, 1.5)):
            found = perception.cadence(swing(fps, rate, step=2), fps)
            self.assertEqual(len(found), 2, (fps, rate, found))
            self.assertTrue(all(c["tiles"] >= 32 and abs(c["effective_fps"] - fps / 2) <= 2 for c in found),
                            (fps, rate, found))

    def test_a_stepped_shake_is_stepping(self):
        # The breaker's review of 5eb11d4: a shake or a vibration whose position is updated at a
        # lower rate reverses at nearly every hold, and the turn rule took each hold for the turn
        # of a swing: a soft texture shaking 5 times a second, updated 15 times a second in 30 fps
        # video, read as smooth, and encoded as the renderer encodes, stepped in 3 tiles of 64.
        # Smooth motion moves on two frames or more between its turns; a shake updated at half the
        # rate or less moves on one frame and holds the next
        def texture(h, w, blur):
            f = np.fft.rfft2(np.random.default_rng(5).standard_normal((h, w)))
            f *= np.exp(-(np.fft.rfftfreq(w)[None, :] ** 2 + np.fft.fftfreq(h)[:, None] ** 2) * (blur * np.pi) ** 2 / 2)
            t = np.fft.irfft2(f, s=(h, w))
            return (t - t.min()) / (t.max() - t.min())
        def shake(tex, fps, updates, rate, px):
            size, xs, out = tex.shape[0], np.arange(tex.shape[1]), []
            for k in range(2 * fps):
                t = math.floor(k / fps * updates + 1e-9) / updates if updates else k / fps
                dx = px * math.sin(2 * math.pi * rate * t + 0.3)
                out.append(0.1 + 0.8 * np.array([np.interp(np.arange(size) + size // 5 + dx, xs, r) for r in tex]))
            return out
        tex = texture(160, 224, 4)
        q = lambda frames: (np.round(np.array(frames) * 255) / 255).astype(np.float32)
        for fps, updates, rate, px in ((30, 15, 5, 2), (30, 10, 5, 4), (24, 12, 6, 4), (60, 20, 6, 2), (60, 15, 5, 2)):
            found = perception.cadence(q(shake(tex, fps, updates, rate, px)), fps)
            self.assertEqual([(c["tiles"], c["uncertain"]) for c in found], [(64, 0)] * 2, (fps, updates, rate, px))
            self.assertTrue(all(abs(c["effective_fps"] - updates) <= 0.5 for c in found), found)
            self.assertEqual(perception.cadence(q(shake(tex, fps, None, rate, px)), fps), [], (fps, rate, px))
        # twice the analysis size, 2 px of shake at it, 5 times a second in 60 fps: x264 flattens the
        # frames at each turn of the smooth shake, which still moves on two frames or more between them
        tex = texture(320, 448, 8)
        with tempfile.TemporaryDirectory() as d:
            for updates, want in ((15, [(64, 0)] * 2), (None, [])):
                frames = [np.repeat(np.clip(np.round(f * 255), 0, 255).astype(np.uint8)[..., None], 3, 2)
                          for f in shake(tex, 60, updates, 5, 4)]
                found = perception.cadence(x264(os.path.join(d, f"{updates}.mp4"), frames, 60), 60)
                self.assertEqual([(c["tiles"], c["uncertain"]) for c in found], want, (updates, found))

    def test_a_smooth_shake_is_not_stepping_wherever_its_frames_fall(self):
        # The breaker's review of bf0e98e: asking that the change slow into a hold before taking it
        # for a turn read a smooth shake of six frames a cycle as stepping, in up to 64 tiles, where
        # the frame before its turn changes as much as the one before it (5 times a second in 30
        # fps, phase 0) or more (phase 0.9). Smooth motion moves on two frames or more between its
        # turns; a picture updated at half the rate or less moves on one and holds the next
        def texture(h, w, blur):
            f = np.fft.rfft2(np.random.default_rng(5).standard_normal((h, w)))
            f *= np.exp(-(np.fft.rfftfreq(w)[None, :] ** 2 + np.fft.fftfreq(h)[:, None] ** 2) * (blur * np.pi) ** 2 / 2)
            t = np.fft.irfft2(f, s=(h, w))
            return (t - t.min()) / (t.max() - t.min())
        def shake(tex, fps, rate, px, phase):
            size, xs = tex.shape[0], np.arange(tex.shape[1])
            return [0.1 + 0.8 * np.array([np.interp(np.arange(size) + size // 5 + px * math.sin(2 * math.pi * rate * k / fps + phase), xs, r)
                                          for r in tex]) for k in range(2 * fps)]
        tex = texture(160, 224, 4)
        for fps, rate in ((30, 5), (60, 10), (24, 4)):
            for phase in (0.0, 0.3, 0.6, 0.9, 1.2, 1.5):
                fr = (np.round(np.array(shake(tex, fps, rate, 2, phase)) * 255) / 255).astype(np.float32)
                self.assertEqual(perception.cadence(fr, fps), [], (fps, rate, phase))
        tex = texture(320, 448, 8)       # twice the analysis size, encoded as the renderer encodes
        with tempfile.TemporaryDirectory() as d:
            for phase in (0.0, 0.9):
                frames = [np.repeat(np.clip(np.round(f * 255), 0, 255).astype(np.uint8)[..., None], 3, 2)
                          for f in shake(tex, 30, 5, 4, phase)]
                self.assertEqual(perception.cadence(x264(os.path.join(d, f"{phase}.mp4"), frames, 30), 30), [], phase)

    def test_a_smooth_swing_across_cuts_is_not_stepping(self):
        # The breaker's review of bf0e98e: the turn rule took a side of a hold past a cut, or past
        # the window's edge, as motion that does not slow, so the hold counted. Two shots, each a
        # soft texture swinging smoothly 3.75 times a second in 30 fps, cut together at frames 15
        # and 45, read as stepping in 64 tiles
        def texture(seed):
            f = np.fft.rfft2(np.random.default_rng(seed).standard_normal((160, 224)))
            f *= np.exp(-(np.fft.rfftfreq(224)[None, :] ** 2 + np.fft.fftfreq(160)[:, None] ** 2) * (4 * np.pi) ** 2 / 2)
            t = np.fft.irfft2(f, s=(160, 224))
            return (t - t.min()) / (t.max() - t.min())
        shots, xs = (texture(5), texture(6)), np.arange(224)
        for px in (1, 2):
            fr = []
            for k in range(60):
                dx = px * math.sin(2 * math.pi * 3.75 * k / 30 + 1.2)
                tex = shots[15 <= k < 45]
                fr.append(np.round((0.1 + 0.8 * np.array([np.interp(np.arange(160) + 32 + dx, xs, r) for r in tex])) * 255) / 255)
            self.assertEqual(perception.cadence(np.array(fr, np.float32), 30, cut_frames={15, 45}), [], px)

    def test_motion_that_eases_without_stopping_is_not_stepping(self):
        # GPT review R11-F2: a texture moving x(t) = 90 (t - 0.95 sin(10 pi t) / (10 pi)) px slows
        # five times a second to 0.14 px a frame in 60 fps video, and never stops or turns back;
        # its slowest frames change by a tenth of the rest and read as held, and it stepped in 64
        # tiles at 50 fps, encoded or not. A shift still gives those frames, in the direction the
        # motion keeps. The same motion updated 15 or 20 times a second holds, and is found.
        # GPT review R12-F3: sampled half a frame later, the slowest frames move 0.28, 0.09 and
        # 0.28 px between frames of 0.8, and x264 holds the middle one outright; it stepped in 5
        # to 64 tiles at 45 to 51 fps, the most where the easing is sharper (0.99). The motion
        # slows over frames into the run and speeds up out of it, which a picture held does not:
        # at four phases, eased by 0.95 and by 0.99, it is not stepping, and stepped it is found
        ease = lambda c: lambda t: 90 * (t - c * math.sin(10 * math.pi * t) / (10 * math.pi))
        x = ease(0.95)
        def grating(size):
            xs = np.arange(size)[None, :] * np.ones((size, 1))
            return lambda dx: 0.5 + 0.4 * np.sin(2 * np.pi * (xs + size / 160 * dx) / (size / 5))
        def texture(size):
            f = np.fft.rfft2(np.random.default_rng(5).standard_normal((size, 3 * size)))
            f *= np.exp(-(np.fft.rfftfreq(3 * size)[None, :] ** 2 + np.fft.fftfreq(size)[:, None] ** 2)
                        * (size / 40 * np.pi) ** 2 / 2)
            t = np.fft.irfft2(f, s=(size, 3 * size))
            t, xs = (t - t.min()) / (t.max() - t.min()), np.arange(3 * size)
            return lambda dx: 0.1 + 0.8 * np.array([np.interp(np.arange(size) + size / 160 * dx, xs, r) for r in t])
        def at(updates, phase=0):     # frame k shows the motion at (k + phase) / 60 s
            return [math.floor((k + phase) / 60 * updates + 1e-9) / updates if updates else (k + phase) / 60
                    for k in range(120)]
        q = lambda frames: (np.round(np.clip(np.array(frames), 0, 1) * 255) / 255).astype(np.float32)
        for picture in (grating(160), texture(160)):
            for phase in (0, 0.25, 0.5, 0.75):
                for c in (0.95, 0.99):
                    self.assertEqual(perception.cadence(q([picture(ease(c)(t)) for t in at(None, phase)]), 60), [],
                                     (phase, c))
                for updates in (15, 20):
                    found = perception.cadence(q([picture(x(t)) for t in at(updates, phase)]), 60)
                    self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in found],
                                     [(64, updates, 0)] * 2, (phase, updates))
        # twice the analysis size, encoded as the renderer encodes
        rgb = lambda f: np.repeat(np.clip(np.round(f * 255), 0, 255).astype(np.uint8)[..., None], 3, 2)
        with tempfile.TemporaryDirectory() as d:
            for name, picture in (("grating", grating(320)), ("texture", texture(320))):
                for phase in (0, 0.5):
                    for c, updates, want in ((0.95, None, []), (0.99, None, []), (0.95, 20, [(64, 20.0, 0)] * 2)):
                        fr = x264(os.path.join(d, f"{name}{updates}.mp4"),
                                  [rgb(picture(ease(c)(t))) for t in at(updates, phase)], 60)
                        found = perception.cadence(fr, 60)
                        self.assertEqual([(f["tiles"], f["effective_fps"], f["uncertain"]) for f in found], want,
                                         (name, phase, c, updates))

    def test_repeats_that_motion_eases_into_are_stepping(self):
        # GPT review R13-F1: the easing rule took a run for motion slowing from the shifts either
        # side of it alone, so a grating moved 3, 1, 0, 0, 0, 0, 1 and 3 px a frame, over and over,
        # which shows each fourth picture four times, eased into each repeat and was not found.
        # Smooth motion moves on at least half the frames of a run; a run that stands still on
        # more is held. The other half of the picture moves a pixel a frame
        x = np.arange(160)
        q = lambda frames: (np.round(np.clip(np.array(frames), 0, 1) * 255) / 255).astype(np.float32)
        for seq, want in (([3, 1, 0, 0, 0, 0, 1, 3], [28.9, 30.0]), ([3, 1, 0, 0, 0, 1, 3], [33.3, 34.3]),
                          ([3, 1, 0, 0, 1, 3], [39.3, 39.3]), ([3, 1, 0, 1, 3], [])):
            pos = np.r_[0, np.cumsum((seq * 40)[:119])]
            fr = [np.tile(np.where(x < 80, 0.5 + 0.4 * np.sin(2 * np.pi * (x - pos[k]) / 32),
                                   0.5 + 0.4 * np.sin(2 * np.pi * (x - k) / 32)), (160, 1)) for k in range(120)]
            found = perception.cadence(q(fr), 60)
            # one frame standing still is how smooth motion slowest at a frame can look once
            # encoded (GPT's review R12-F3), and is still taken for easing
            self.assertEqual([(c["t0"], c["tiles"], c["effective_fps"], c["uncertain"]) for c in found],
                             [(t, 32, r, 0) for t, r in zip((0.0, 1.0), want)], seq)

    def test_the_last_part_of_a_second_is_judged(self):
        # GPT review R13-F7: a window started only where more than half a second was left, so
        # the last 23 changes of an 84-frame clip at 60 fps were never judged: a shot of 24 frames
        # stepped at 30 fps after a cut at frame 60 was not found, where in a clip of 60 frames it
        # was. The last part is judged as any shot is, however short
        x = np.arange(160)
        grating = lambda period, off: np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - off) / period), (160, 1))
        q = lambda frames: (np.round(np.clip(np.array(frames), 0, 1) * 255) / 255).astype(np.float32)
        for n, want in ((60, [(0.6, 0.983)]), (84, [(1.0, 1.383)])):
            cut_at = n - 24
            fr = [grating(12, 0) if k < cut_at else grating(32, 2 * ((k - cut_at) // 2)) for k in range(n)]
            found = perception.cadence(q(fr), 60, cut_frames={cut_at})
            self.assertEqual([(c["t0"], c["t1"], c["tiles"], c["effective_fps"]) for c in found],
                             [(*w, 64, 30.0) for w in want], n)
        # stepped throughout, with no cut: each second, and the part of one left
        found = perception.cadence(q([grating(32, 2 * (k // 2)) for k in range(84)]), 60)
        self.assertEqual([(c["t0"], c["t1"], c["tiles"], c["effective_fps"]) for c in found],
                         [(0.0, 1.0, 64, 30.0), (1.0, 1.383, 64, 30.0)])

    def test_the_85_percent_line_wherever_the_updates_fall(self):
        # GPT review R11-F6 and R12-F7: at least 15% of a tile's moving frames must be held, and
        # near that line whether a second is found depends on where its holds fall in it: 51
        # updates in 60 frames, found at phase 0, were not with each update a frame earlier. Well
        # inside the line a picture is found at every phase, at its rate; well past it, at none
        size = 160
        f = np.fft.rfft2(np.random.default_rng(5).standard_normal((size, 3 * size)))
        f *= np.exp(-(np.fft.rfftfreq(3 * size)[None, :] ** 2 + np.fft.fftfreq(size)[:, None] ** 2)
                    * (size / 40 * np.pi) ** 2 / 2)
        t = np.fft.irfft2(f, s=(size, 3 * size))
        t, xs = (t - t.min()) / (t.max() - t.min()), np.arange(3 * size)
        picture = lambda dx: 0.1 + 0.8 * np.array([np.interp(np.arange(size) + dx, xs, r) for r in t])
        for updates, fps, found in ((24, 30, True), (25, 30, True), (42, 50, True), (48, 60, True),
                                    (24, 25, False), (52, 60, False)):
            for phase in sorted({*range(0, fps, fps // 5), fps - 1}):
                pose = (np.arange(2 * fps) * updates + phase) // fps
                fr = (np.round(np.array([picture(2.0 * p) for p in pose]) * 255) / 255).astype(np.float32)
                got = [(c["tiles"], abs(c["effective_fps"] - updates) <= 1) for c in perception.cadence(fr, fps)]
                self.assertEqual(got, [(64, True)] * 2 if found else [], (updates, fps, phase))

    def test_pauses_in_shots_cut_together_are_not_stepping(self):
        # GPT review R11-F3: a held run never crossed a cut, but the runs of different shots were
        # counted together, so three shots of a third of a second in 60 fps, each moving with one
        # pause of its own, cut together at frames 20 and 40, read as stepping in 64 tiles at 45 fps.
        # Each shot's runs are counted on their own. The same shots stepped on every other frame
        # are found in each shot, each its own finding (GPT review R13-F2)
        def texture(seed):
            f = np.fft.rfft2(np.random.default_rng(seed).standard_normal((160, 224)))
            f *= np.exp(-(np.fft.rfftfreq(224)[None, :] ** 2 + np.fft.fftfreq(160)[:, None] ** 2) * (4 * np.pi) ** 2 / 2)
            t = np.fft.irfft2(f, s=(160, 224))
            return (t - t.min()) / (t.max() - t.min())
        shots, xs = (texture(5), texture(6), texture(7)), np.arange(224)
        def film(at):
            fr = []
            for k in range(60):
                tex, j = shots[k // 20], k % 20
                fr.append(np.round((0.1 + 0.8 * np.array([np.interp(np.arange(160) + 16 + at(j), xs, r) for r in tex])) * 255) / 255)
            return np.array(fr, np.float32)
        paused = film(lambda j: 1.5 * (j - min(max(j - 8, 0), 4)))       # still from frame 8 to 12
        self.assertEqual(perception.cadence(paused, 60, cut_frames={20, 40}), [])
        found = perception.cadence(film(lambda j: 3.0 * (j // 2)), 60, cut_frames={20, 40})
        self.assertEqual([(c["t0"], c["tiles"], c["effective_fps"], c["uncertain"]) for c in found],
                         [(0.0, 64, 30.0, 0), (0.333, 64, 30.0, 0), (0.667, 64, 30.0, 0)])

    def test_motion_in_another_shot_does_not_hide_stepping(self):
        # GPT review R12-F2: the typical change, and the moving and hold lines drawn from it, were
        # worked out over the whole window, so a fast pan in one shot set them for the next shot
        # too. A grating stepped at 30 fps in 60 fps video after a cut at frame 36 was found in 64
        # tiles after a still shot and in none after a pan of 3 px a frame. Each shot is judged on
        # its own; the same shot moving on every frame after the pan is not stepping
        x = np.arange(160)
        def grating(period, off):
            return np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - off) / period), (160, 1))
        def film(first, second):
            fr = [grating(12, first(k)) if k < 36 else grating(32, second(k - 36)) for k in range(60)]
            return (np.round(np.array(fr) * 255) / 255).astype(np.float32)
        for first in (lambda k: 0, lambda k: 3 * k, lambda k: 1.5 * k):
            found = perception.cadence(film(first, lambda j: 2 * (j // 2)), 60, cut_frames={36})
            self.assertEqual([(c["tiles"], c["effective_fps"], c["uncertain"]) for c in found], [(64, 30.0, 0)])
            self.assertEqual(perception.cadence(film(first, lambda j: j), 60, cut_frames={36}), [])

    def test_a_stutter_after_a_cut_is_reported_in_its_own_shot(self):
        # GPT review R12-F4: a window's stutter was timed from the window's start, so a grating
        # stepped at 30 fps after a cut at 0.6 s was reported at 0, and checks._locate put it in
        # the shot before the cut. It is timed from the first change to the last of the shots
        # where it steps; stepped before the cut, it ends where that shot does
        x = np.arange(160)
        def grating(period, off):
            return np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - off) / period), (160, 1))
        def film(first, second):
            fr = [grating(12, first(k)) if k < 36 else grating(32, second(k - 36)) for k in range(60)]
            return (np.round(np.array(fr) * 255) / 255).astype(np.float32)
        stepped, still, pan = (lambda k: 2 * (k // 2)), (lambda k: 0), (lambda k: 3 * k)
        tl = [{"id": "a", "start_t": 0.0, "frames": 36}, {"id": "b", "start_t": 0.6, "frames": 24}]
        for first, second, want, shot in ((still, stepped, (0.6, 0.983), "b"), (pan, stepped, (0.6, 0.983), "b"),
                                          (stepped, still, (0.0, 0.583), "a"), (stepped, pan, (0.0, 0.583), "a")):
            found = perception.cadence(film(first, second), 60, cut_frames={36})
            self.assertEqual([(c["t0"], c["t1"], c["tiles"], c["effective_fps"]) for c in found], [(*want, 64, 30.0)])
            self.assertEqual(checks._locate({"check": "stutter", "t": found[0]["t0"]}, tl, 60)["shot"], shot)
        # stepped in both shots, it is found in each, in its own shot (GPT review R13-F5: each
        # shot of a window is its own finding)
        found = perception.cadence(film(stepped, stepped), 60, cut_frames={36})
        self.assertEqual([(c["t0"], c["t1"], c["tiles"]) for c in found], [(0.0, 0.583, 64), (0.6, 0.983, 64)])

    def test_a_shot_that_holds_now_and_then_does_not_water_down_one_that_steps(self):
        # GPT review R13-F2: each shot's typical change was its own, but its held fraction was
        # pooled over the shots of the window before the 15% line. Ten frames stepped at 30 fps,
        # then 50 frames moving on every frame but three, which repeat: the first shot alone is
        # found, and beside the repeats the window's fraction fell under the line
        x = np.arange(160)
        def film(repeats):
            fr = [np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - 2 * (k // 2)) / 32), (160, 1)) for k in range(10)]
            off = 0.0
            for j in range(50):
                fr.append(np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - off) / 12), (160, 1)))
                off += 0 if j + 1 in repeats else 1.5
            return (np.round(np.array(fr) * 255) / 255).astype(np.float32)
        for repeats in ((), (8, 18, 30)):
            found = perception.cadence(film(repeats), 60, cut_frames={10})
            self.assertEqual([(c["t0"], c["t1"], c["tiles"], c["effective_fps"]) for c in found],
                             [(0.0, 0.15, 64, 30.0)], repeats)

    def test_a_change_of_tone_in_one_shot_does_not_make_stepping_in_another_uncertain(self):
        # GPT review R13-F3: whether a tile's moving frames keep the order of their pixels was
        # taken over the shots of the window together, so a grating stepped at 30 fps before a cut
        # at frame 20, and a tone curve stepped over a still pattern after it, read as 64 tiles all
        # uncertain: minor. Each shot has its own certainty, and its own finding
        x = np.arange(160)
        yy, xx = np.mgrid[0:160, 0:160]
        lv = ((xx // 8 + 2 * (yy // 8)) % 4) / 3.0
        tone = lambda a: 0.5 + (lv - 0.5) * (1 + 2 * a) - 2.5 * a * (lv - 0.5) ** 3
        def film(steps, tones):
            fr = [np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - (2 * (k // 2) if steps else 0)) / 32), (160, 1))
                  for k in range(20)]
            fr += [tone((j // 2 * 2) / 59 if tones else 0) for j in range(40)]
            return (np.round(np.clip(np.array(fr), 0, 1) * 255) / 255).astype(np.float32)
        got = lambda steps, tones: [(c["t0"], c["tiles"], c["uncertain"])
                                    for c in perception.cadence(film(steps, tones), 60, cut_frames={20})]
        self.assertEqual(got(True, False), [(0.0, 64, 0)])
        self.assertEqual(got(False, True), [(0.333, 64, 64)])
        self.assertEqual(got(True, True), [(0.0, 64, 0), (0.333, 64, 64)])

    def test_planes_stepping_in_different_shots_are_both_found(self):
        # GPT review R13-F5: the planes were merged tile by tile over the whole window, so with a
        # cut at 0.5 s, the brightness stepping at 30 fps before it and the colour at 15 fps after
        # it, each tile kept one plane's finding, and the first shot's stepping was not reported
        x = np.arange(160)
        cy, cx = np.mgrid[0:80, 0:80]
        q = lambda a: (np.round(np.clip(a, 0, 1) * 255) / 255).astype(np.float32)
        y = q(np.array([np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - (2 * (k // 2) if k < 30 else 0)) / 32), (160, 1))
                        for k in range(60)]))
        u = q(np.array([np.full((80, 80), 0.5) if k < 30 else 0.5 + 0.3 * np.sin(2 * np.pi * (cx - 4 * ((k - 30) // 4)) / 16)
                        for k in range(60)]))
        v = np.full_like(u, 0.5)
        found = perception.cadence((y, u, v), 60, cut_frames={30})
        self.assertEqual([(c["t0"], c["t1"], c["tiles"], c["effective_fps"], c["uncertain"]) for c in found],
                         [(0.0, 0.483, 64, 30.0, 0), (0.5, 0.983, 64, 15.0, 0)])

    def test_a_textured_picture_fading_slowly_is_not_stepping(self):
        # The breaker's review of judging a tile's whole change where it is not plain: the encoder
        # leaves a textured block changing slowly as it was for a frame and then catches it up, as
        # it does a plain one, so a still textured wall fading, or brightening under a lamp over
        # half of it, read as stepping in nearly every tile with nothing held. The change most of
        # a tile's pixels share is taken away everywhere
        W, H = 270, 480
        noise = np.random.default_rng(7).standard_normal((H, W))
        fy, fx = np.fft.fftfreq(H)[:, None], np.fft.fftfreq(W)[None, :]
        tex = np.real(np.fft.ifft2(np.fft.fft2(noise) * np.exp(-2 * np.pi ** 2 * (fx ** 2 + fy ** 2))))
        tex = (tex - tex.mean()) / tex.std()           # a fine texture, blurred 1 px
        half = (np.arange(W)[None, :] < W // 2).astype(float)
        def clip(path, spread, rate, where):
            return x264(path, [np.clip(np.round((0.15 + (spread * tex + rate * i * where) / 255)[..., None]
                                                * np.ones(3) * 255), 0, 255).astype(np.uint8) for i in range(60)])
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            for spread, rate, where in ((7, 0.4, 1.0), (7, 0.7, 1.0), (10, 0.7, 1.0), (7, 0.4, half), (10, 0.7, half)):
                self.assertEqual(perception.cadence(clip(v, spread, rate, where), 30), [],
                                 (spread, rate, "whole wall" if np.isscalar(where) else "half the wall"))

    def test_stall_only_counts_when_something_moved(self):
        fr = drift()
        fr[11:16] = fr[10]
        self.assertEqual([s["frames"] for s in perception.stalls(fr, 30, [True] * len(fr))], [5])
        self.assertEqual(perception.stalls(fr, 30, [False] * len(fr)), [])

    def test_a_cut_ends_a_stall(self):
        # GPT review R14-F1: two still shots of one picture, 20 frames each at 60 fps, and the
        # telemetry's one move at the cut (frame 20) read as a stall of 39 frames from frame 1
        pic = np.random.default_rng(1).random((90, 160)).astype(np.float32)
        still = np.repeat(pic[None], 40, 0)
        at_cut = [k == 20 for k in range(40)]
        self.assertEqual(perception.watch_frames(still, 60, cut_frames={20}, moving=at_cut)["stalls"], [])
        # a hold inside a shot next to the cut is still found, in that shot
        fr = drift(40, fps=60)
        fr[21:27] = fr[20]
        self.assertEqual([(s["f0"], s["frames"]) for s in perception.stalls(fr, 60, [True] * 40, cut_frames={20})],
                         [(21, 6)])
        fr = drift(40, fps=60)
        fr[14:20] = fr[13]
        self.assertEqual([(s["f0"], s["frames"]) for s in perception.stalls(fr, 60, [True] * 40, cut_frames={20})],
                         [(14, 6)])

    def test_a_slow_small_subject_is_not_a_stall(self):
        # GPT review R6-F1 asked that the hold measure, made to see through noise, not take slow
        # motion for a hold: squares of 4 and 2 pixels and a soft blob, each moving half a pixel a
        # frame (the least move the telemetry calls visible) across a still frame
        yy, xx = np.mgrid[0:90, 0:160].astype(np.float64)
        def square(k, size):
            x0 = 40 + 0.5 * k
            cover = np.clip(np.minimum(xx + 1, x0 + size) - np.maximum(xx, x0), 0, 1)
            return 0.3 + 0.5 * cover * ((yy >= 40) & (yy < 40 + size))
        blob = lambda k: 0.3 + 0.4 * np.exp(-((xx - 60 - 0.5 * k) ** 2 + (yy - 45) ** 2) / (2 * 12 ** 2))
        for name, fn in (("4 px", lambda k: square(k, 4)), ("2 px", lambda k: square(k, 2)), ("blob", blob)):
            fr = np.stack([np.round(fn(k) * 255) / 255 for k in range(40)]).astype(np.float32)
            self.assertEqual(perception.stalls(fr, 30, [True] * 40), [], name)

    def test_high_contrast_motion_is_not_a_hold(self):
        # GPT review R7-F2: a change whose neighbouring pixels change in opposite directions (a
        # checkerboard or stripes flipping every frame, a fine grating moving a pixel a frame)
        # agrees negatively with its neighbours, and the hold measure took that for no change
        yy, xx = np.mgrid[0:160, 0:160].astype(np.float64)
        q = lambda f: np.round(np.clip(f, 0, 1) * 255) / 255
        for name, fn in (("checkerboard", lambda k: 0.1 + 0.8 * ((xx + yy + k) % 2)),
                         ("stripes", lambda k: 0.1 + 0.8 * ((xx + k) % 2)),
                         ("grating", lambda k: 0.5 + 0.4 * np.sin(2 * np.pi * (xx + yy + k) / 4)),
                         ("grating of 3", lambda k: 0.5 + 0.4 * np.sin(2 * np.pi * (xx + yy + k) / 3)),
                         ("4 px checker", lambda k: 0.1 + 0.8 * (((xx + k) // 4 + yy // 4) % 2))):
            fr = np.stack([q(fn(k)) for k in range(30)]).astype(np.float32)
            self.assertEqual(perception.stalls(fr, 30, [True] * 30), [], name)
            self.assertGreater(perception.held_change(fr).min(), 0.1, name)

    def test_a_picture_frozen_under_noise_or_a_lift_is_held(self):
        # GPT review R6-F1: vignette dithers every pixel of every frame by about a level, and eq can
        # lift a whole frame on every frame; a frozen picture under either changed every frame
        # (a decoded picture is whole levels, and eq lifts every level of it by the same amount)
        yy, xx = np.mgrid[0:90, 0:160].astype(np.float64)
        q = lambda f: np.round(np.clip(f, 0, 1) * 255) / 255
        still = q(0.3 + 0.4 * np.exp(-((xx - 60) ** 2 + (yy - 45) ** 2) / 72) + 0.1 * np.sin(xx / 7))
        rng = np.random.default_rng(0)
        for name, fr in (("dither", [q(still + rng.integers(-1, 2, still.shape) / 255) for _ in range(40)]),
                         ("lift", [q(still + 0.02 * np.sin(k)) for k in range(40)])):
            found = perception.stalls(np.stack(fr).astype(np.float32), 30, [True] * 40)
            self.assertEqual([s["frames"] for s in found], [39], name)

    def test_pop_found_and_excused_at_cut_or_flash(self):
        fr = drift()
        fr[40] = np.clip(fr[40] + 0.3, 0, 1)
        self.assertIn(40, [p["frame"] for p in perception.pops(fr, 30)])
        self.assertEqual(perception.pops(fr, 30, {40}), [])

    def test_a_cut_is_not_flicker_but_pumping_inside_a_shot_is(self):
        # a dark shot cut to a bright one: brightness changes once, at the cut
        fr = drift()
        fr[:45] *= 0.5
        self.assertEqual(perception.watch_frames(fr, 30, cut_frames={45})["flicker"], 0.0)
        pumping = fr * (1 + 0.2 * (np.arange(len(fr)) % 2))[:, None, None]
        self.assertGreater(perception.watch_frames(pumping, 30, cut_frames={45})["flicker"], 0.01)


def row(t, bodies=None, camera=None, **extra):
    r = {"t": t, "bodies": bodies or {}}
    if camera:
        r["camera"] = camera
    r.update(extra)
    return r


CAM = {"pos": [0.0, 1.5, 0.0], "target": [0.0, 1.5, -10.0], "fov": 50.0}


class TestPhysics(unittest.TestCase):
    def wheel_rows(self, roll=True, y=0.0):
        rows = []
        for k in range(10):
            s = 0.1 * k
            rows.append(row(k / 30, {"car": {"pos": [0, 0, -s], "wheels": [
                {"id": "w", "contact": [0, y, -s], "radius": 0.5, "angle": (s / 0.5) if roll else 0.0}]}}))
        return rows

    def test_rolling_wheel_passes_and_skid_is_found(self):
        self.assertEqual(physics.wheel_slip(self.wheel_rows()), [])
        d = physics.wheel_slip(self.wheel_rows(roll=False))
        self.assertEqual(len(d), 1)
        self.assertIn("skids", d[0]["message"])

    def test_wheels_are_matched_by_id_and_judged_only_on_the_ground(self):
        # a parked car whose telemetry lists its wheels in a different order each frame
        parked = [row(k / 30, {"car": {"pos": [0, 0, 0], "wheels": [
            {"id": i, "contact": [x, 0, 0], "radius": 0.5, "angle": 0.0} for i, x in
            ((("L", -0.8), ("R", 0.8)) if k % 2 == 0 else (("R", 0.8), ("L", -0.8)))]}}) for k in range(30)]
        self.assertEqual(physics.wheel_slip(parked), [])
        # wheels that keep spinning after take-off, and do not turn as the body travels in the air
        flight = []
        for k in range(30):
            s, air = 0.1 * k, k >= 10
            angle = (1.0 / 0.5 + 0.3 * (k - 10)) if air else s / 0.5
            flight.append(row(k / 30, {"car": {"pos": [0, s, -s], "grounded": not air, "wheels": [
                {"id": "w", "contact": [0, s if air else 0.0, -s], "radius": 0.5, "angle": angle}]}}))
        self.assertEqual(physics.wheel_slip(flight), [])
        # on the ground the same skid is still found
        landed = [{**r, "bodies": {"car": {**r["bodies"]["car"], "grounded": True}}} for r in flight]
        self.assertTrue(physics.wheel_slip(landed))

    def test_a_slow_skid_is_found_at_any_frame_rate(self):
        # 0.3 m/s without turning: 5 to 12.5 mm a frame, under the 2 cm tolerance on every frame
        for fps in (24, 30, 60):
            def rows(roll):
                out = []
                for k in range(2 * fps + 1):
                    s = 0.3 * k / fps
                    out.append(row(k / fps, {"car": {"pos": [0, 0, -s], "wheels": [
                        {"id": "w", "contact": [0, 0, -s], "radius": 0.5, "angle": s / 0.5 if roll else 0.0}]}}))
                return out
            self.assertEqual(physics.wheel_slip(rows(True)), [], fps)
            d = physics.wheel_slip(rows(False))
            self.assertEqual([x["message"] for x in d], ["car wheel w skids: travels 0.60 m but rolls 0.00 m"], fps)

    def test_a_slow_slide_of_a_planted_foot_is_found_at_any_frame_rate(self):
        # 10 cm/s while planted: 1.7 to 4.2 mm a frame, under the 5 mm tolerance on every frame
        for fps in (24, 30, 60):
            def rows(speed, jitter=0.0):
                return [row(k / fps, {"bot": {"pos": [0, 0, 0], "contacts": [
                    {"id": "foot", "planted": True, "pos": [speed * k / fps + jitter * (-1) ** k, 0, 0]}]}})
                        for k in range(fps + 1)]
            self.assertEqual(physics.planted_contacts(rows(0.0, jitter=0.001)), [], fps)
            d = physics.planted_contacts(rows(0.1))
            self.assertEqual([x["message"] for x in d], ["bot foot slides 10.0 cm from where it landed while planted"], fps)
        # a foot that lifts and lands somewhere else starts again from its new landing
        step = [row(k / 30, {"bot": {"pos": [0, 0, 0], "contacts": [
            {"id": "foot", "planted": k != 10, "pos": [0.0 if k < 10 else 0.3, 0, 0]}]}}) for k in range(20)]
        self.assertEqual(physics.planted_contacts(step), [])

    def test_grounding(self):
        self.assertEqual(physics.grounding(self.wheel_rows(y=0.02)), [])
        d = physics.grounding(self.wheel_rows(y=0.05))
        self.assertIn("floats 5 cm", d[0]["message"])

    def test_barrier(self):
        rule = {"body": "jet", "point": "nose", "axis": "z", "limit": 0.0, "side": 1, "until": 2.0}
        early = [row(k / 10, {"jet": {"pos": [0, 0, 0], "points": {"nose": [0, 3, 5 - 4 * k / 10]}}}) for k in range(30)]
        self.assertEqual(physics.barriers(early, [rule])[0]["check"], "barrier")
        late = [row(k / 10, {"jet": {"pos": [0, 0, 0], "points": {"nose": [0, 3, 5 - 2 * k / 10]}}}) for k in range(30)]
        self.assertEqual(physics.barriers(late, [rule]), [])

    def test_camera_hold_and_ground(self):
        still = [row(k / 30, camera=CAM) for k in range(30)]
        self.assertEqual(physics.camera(still, 30), [])
        moving = [row(k / 30, camera={**CAM, "pos": [0, 1.5, -k / 30], "target": [0, 1.5, -10 - k / 30]}) for k in range(30)]
        self.assertIn("camera_no_hold", [d["check"] for d in physics.camera(moving, 30)])
        low = [row(k / 30, camera={**CAM, "pos": [0, -0.5, 0]}) for k in range(30)]
        self.assertIn("camera_ground", [d["check"] for d in physics.camera(low, 30)])

    def test_a_camera_below_ground_is_found_in_a_short_shot(self):
        # GPT review R14-F5: fewer than three rows of camera returned nothing, the ground check
        # with the rest, though one row is enough to see a camera below the ground
        for n in (1, 2):
            low = [row(k / 30, camera={**CAM, "pos": [0, -1.0, 0]}) for k in range(n)]
            self.assertEqual([(d["check"], d["t"]) for d in physics.camera(low, 30)], [("camera_ground", 0.0)], n)
            self.assertEqual(physics.camera([row(k / 30, camera=CAM) for k in range(n)], 30), [], n)

    def test_a_row_missing_is_not_a_jump(self):
        # GPT review R12-F6: dynamics took the rows that report a body as a frame apart, so a car
        # moving a steady 1 m/s, missing from one row, read as accelerating at 30 m/s² against a
        # limit of 8; the camera's moves were worked out the same way. Each is judged over the
        # runs of rows that report it, and a jump within a run is still found
        steady = [row(k / 30, {"car": {"pos": [k / 30, 0, 0]}}) if k != 2 else row(k / 30) for k in range(6)]
        self.assertEqual(physics.dynamics(steady, 30), [])
        jump = [row(k / 30, {"car": {"pos": [k / 30 + (k >= 5), 0, 0]}}) if k != 2 else row(k / 30) for k in range(9)]
        self.assertEqual([(d["t"], d["message"].split(":")[0]) for d in physics.dynamics(jump, 30)],
                         [(round(4 / 30, 3), "car jumps")])     # the frame before it, as with no row missing
        cam = lambda k, off=0.0: {**CAM, "pos": [0, 1.5, -0.5 * k / 30 - off], "target": [0, 1.5, -10 - 0.5 * k / 30 - off]}
        missing = [row(k / 30, camera=cam(k)) if not 10 <= k < 14 else row(k / 30) for k in range(30)]
        self.assertNotIn("camera_pop", [d["check"] for d in physics.camera(missing, 30)])
        popped = [row(k / 30, camera=cam(k, float(k >= 20))) if not 10 <= k < 14 else row(k / 30) for k in range(30)]
        self.assertEqual([d["t"] for d in physics.camera(popped, 30) if d["check"] == "camera_pop"], [round(20 / 30, 3)])
        # GPT review R13-F6: the pop check skipped the first and last speeds of each run, so a 1 m
        # jump between rows 8 and 9, just before the missing rows, or between 14 and 15, just
        # after them, was missed, though both rows report the camera. A run's ends are judged
        # against the neighbours on one side; a jump across the missing rows (at 14) is not seen.
        # So are a shot's own first and last frames
        for at, rows, want in ((9, 30, [9]), (14, 30, []), (15, 30, [15]), (16, 30, [16]), (1, 30, [1]), (29, 30, [29])):
            gap = range(10, 14) if rows == 30 and at not in (1, 29) else range(0)
            tel = [row(k / 30, camera=cam(k, float(k >= at))) if k not in gap else row(k / 30) for k in range(rows)]
            self.assertEqual([d["t"] for d in physics.camera(tel, 30) if d["check"] == "camera_pop"],
                             [round(k / 30, 3) for k in want], at)

    def test_a_cut_in_the_focal_length_is_a_pop(self):
        # GPT review R15-F1: the pop check judged travel and turning, not the field of view, so a
        # still camera whose field of view jumped from 35 to 90 degrees on frame 10 was not found
        def tel(fovs):
            return [row(k / 30, camera={**CAM, "fov": f} if f is not None else {k_: v for k_, v in CAM.items() if k_ != "fov"})
                    for k, f in enumerate(fovs)]
        found = lambda fovs: [(d["t"], d["severity"]) for d in physics.camera(tel(fovs), 30) if d["check"] == "camera_pop"]
        self.assertEqual(found([35.0] * 10 + [90.0] * 20), [(round(10 / 30, 3), 3)])
        self.assertEqual(found([35.0] * 28 + [90.0] * 2), [(round(28 / 30, 3), 3)])      # near the end of the shot
        # a zoom over frames is not a pop: steady, eased, or starting at a steady rate
        self.assertEqual(found([35 + 55 * k / 29 for k in range(30)]), [])
        self.assertEqual(found([35 + 55 * (0.5 - 0.5 * math.cos(math.pi * k / 29)) for k in range(30)]), [])
        self.assertEqual(found([35.0] * 10 + [35 + 2 * (k + 1) for k in range(20)]), [])
        # a row that does not give the field of view is not a zoom to 0
        self.assertEqual(found([50.0] * 10 + [None] + [50.0] * 19), [])

    def test_a_jump_in_a_run_of_three_rows_is_found(self):
        # GPT review R15-F2: a run of three rows has two speeds, and each needed two neighbours,
        # so a 1 m jump at 30 fps was found with x at 0, 0, 1, 1 and not at 0, 0, 1 or 0, 1, 1
        def tel(xs, fovs=None):
            return [row(k / 30, camera={**CAM, "pos": [x, 1.5, 0.0], "target": [x, 1.5, -10.0],
                                        "fov": fovs[k] if fovs else CAM["fov"]}) if x is not None else row(k / 30)
                    for k, x in enumerate(xs)]
        pops = lambda t: [(d["t"], d["message"].split(" jumps")[0]) for d in physics.camera(t, 30) if d["check"] == "camera_pop"]
        self.assertEqual(pops(tel([0, 0, 1])), [(round(2 / 30, 3), "camera position")])
        self.assertEqual(pops(tel([0, 1, 1])), [(round(1 / 30, 3), "camera position")])
        self.assertEqual(pops(tel([0, 0, 1, 1])), [(round(2 / 30, 3), "camera position")])
        self.assertEqual(pops(tel([0, 0, 0], [35, 35, 90])), [(round(2 / 30, 3), "camera zoom")])
        self.assertEqual(pops(tel([0, 0.02, 0.04])), [])           # steady, 0.6 m/s
        self.assertEqual(pops(tel([0, 1])), [])                    # one speed: nothing to judge it against
        # a run of three rows within a longer shot, rows missing either side of it
        xs = [0.5 * k / 30 + (k >= 16) for k in range(30)]
        xs = [None if 10 <= k < 14 or 17 <= k < 20 else x for k, x in enumerate(xs)]
        self.assertEqual(pops(tel(xs)), [(round(16 / 30, 3), "camera position")])

    def test_a_one_frame_glitch_that_comes_back_is_a_pop(self):
        # GPT review R16-F1: a glitch on one frame that returns gives two jumps side by side, and
        # in a short run each was half of the other's neighbours, so the field of view at 35, 90,
        # 35, 35 was not found, nor the position at 0, 1, 0, 0 or the view turned and back
        def tel(xs, fovs=None, aims=None):
            n = len(xs or fovs or aims)
            return [row(k / 30, camera={**CAM, "pos": [xs[k] if xs else 0.0, 1.5, 0.0],
                                        "target": [aims[k] if aims else xs[k] if xs else 0.0, 1.5, -10.0],
                                        "fov": fovs[k] if fovs else CAM["fov"]}) for k in range(n)]
        pops = lambda t: [(d["t"], d["message"].split(" jumps")[0]) for d in physics.camera(t, 30) if d["check"] == "camera_pop"]
        at1 = round(1 / 30, 3)
        self.assertEqual(pops(tel(None, fovs=[35, 90, 35, 35])), [(at1, "camera zoom")])
        self.assertEqual(pops(tel(None, fovs=[35, 90, 35])), [(at1, "camera zoom")])
        self.assertEqual(pops(tel([0, 1, 0, 0])), [(at1, "camera position")])
        self.assertEqual(pops(tel([0, 0, 1, 0])), [(round(2 / 30, 3), "camera position")])
        self.assertEqual(pops(tel(None, aims=[0, 3, 0, 0])), [(at1, "camera direction")])
        # moving, with the glitch near a run's end
        self.assertEqual(pops(tel([0, 0.02, 0.04, 1.06, 0.08])), [(round(3 / 30, 3), "camera position")])
        # and as the camera sets off, where it ends the two frames further on than half of a jump
        self.assertEqual(pops(tel([0, 0.6, 0.25, 0.3])), [(at1, "camera position")])
        # a shake that keeps going is not a glitch, nor a smooth swing, nor a steady move
        shake = [0.05 * (-1) ** k for k in range(30)]
        self.assertEqual(pops(tel(shake)), [])
        self.assertEqual(pops(tel([0.1, -0.05, -0.05] * 10)), [])       # out and back every third frame
        self.assertEqual(pops(tel([math.sin(2 * math.pi * k / 8) for k in range(30)])), [])
        self.assertEqual(pops(tel([0.02 * k for k in range(4)])), [])

    def test_two_glitches_side_by_side_that_come_back_are_a_pop(self):
        # GPT review R17-F1: at 30 fps a camera at 0, 0, 1, -1, 0, 0 moves at 0, 30, 60, 30 and 0
        # m/s: each jump is beside a larger one, and the frame out and back of each pair goes on
        # to the other glitch, so it was not found. Nor the view turned one way and the other
        def tel(xs, fovs=None, aims=None):
            n = len(xs or fovs or aims)
            return [row(k / 30, camera={**CAM, "pos": [xs[k] if xs else 0.0, 1.5, 0.0],
                                        "target": [aims[k] if aims else xs[k] if xs else 0.0, 1.5, -10.0],
                                        "fov": fovs[k] if fovs else CAM["fov"]}) for k in range(n)]
        pops = lambda t: [(d["t"], d["severity"], d["message"].split(" jumps")[0])
                          for d in physics.camera(t, 30) if d["check"] == "camera_pop"]
        at2 = round(2 / 30, 3)
        self.assertEqual(pops(tel([0, 0, 1, -1, 0, 0])), [(at2, 3, "camera position")])
        self.assertEqual(pops(tel(None, aims=[0, 0, 3, -3, 0, 0])), [(at2, 3, "camera direction")])
        self.assertEqual(pops(tel([0, 0, 1, 1, 0, 0])), [(at2, 3, "camera position")])      # held two frames
        # within a steady move, near a run's end
        self.assertEqual(pops(tel([0, 0.02, 0.04, 1.06, -0.92, 0.10, 0.12])), [(round(3 / 30, 3), 3, "camera position")])
        # what was clean stays clean: a shake that keeps going, out and back every third frame,
        # a smooth swing and a steady move
        self.assertEqual(pops(tel([0.05 * (-1) ** k for k in range(30)])), [])
        self.assertEqual(pops(tel([0.1, -0.05, -0.05] * 10)), [])
        self.assertEqual(pops(tel([0.1, 0.1, -0.2] * 10)), [])
        self.assertEqual(pops(tel([math.sin(2 * math.pi * k / 8) for k in range(30)])), [])
        self.assertEqual(pops(tel([0.02 * k for k in range(30)])), [])

    def test_a_steady_spin_is_not_a_pop(self):
        # GPT review R18-F3: a camera turning at a steady rate of 90 degrees a frame or more, in a
        # run of four rows, read as out and back on the circle and was called a pop. Three speeds
        # out and back within a tenth of each other, turning the same way at each step, are one
        # steady move; a glitch is not
        def spin(rows, dpf, mode):
            out = []
            for k in range(rows):
                a = math.radians(dpf * k)
                if mode == "yaw":
                    cam = {"pos": [0.0, 1.6, 0.0], "target": [math.sin(a), 1.6, -math.cos(a)]}
                elif mode == "pitch":
                    cam = {"pos": [0.0, 1.6, 0.0], "target": [0.0, 1.6 + math.sin(a), -math.cos(a)]}
                else:
                    cam = {"pos": [5 * math.sin(a), 1.6, 5 * math.cos(a)], "target": [0.0, 1.0, 0.0]}
                out.append(row(k / 30, camera={**cam, "fov": 40.0}))
            return out
        pops = lambda t: [d for d in physics.camera(t, 30) if d["check"] == "camera_pop"]
        for mode in ("yaw", "pitch", "orbit"):
            for rows in (4, 5, 10):
                for dpf in (96, 110, 120, 150, 165):
                    with self.subTest(mode=mode, rows=rows, dpf=dpf):
                        self.assertEqual(pops(spin(rows, dpf, mode)), [])
        # the review's case, a view turning 100 degrees a frame in four rows, either way round
        def aim(angles):
            return [row(k / 30, camera={"pos": [0.0, 1.0, 0.0], "fov": 60.0,
                                        "target": [math.sin(math.radians(a)), 1.0, -math.cos(math.radians(a))]})
                    for k, a in enumerate(angles)]
        self.assertEqual(pops(aim([0, 100, 200, 300])), [])
        self.assertEqual(pops(aim([0, -100, -200, -300])), [])
        # a turn that goes back, or out at unequal steps, is still found
        self.assertEqual([d["t"] for d in pops(aim([0, 0, 100, 0, 0]))], [round(2 / 30, 3)])
        self.assertEqual([d["t"] for d in pops(aim([0, 0, 100, -100, 0, 0]))], [round(2 / 30, 3)])
        self.assertEqual([d["t"] for d in pops(aim([0, 0, 100, 150, 0, 0]))], [round(2 / 30, 3)])
        # the glitches that come back are still found
        def tel(xs=None, aims=None):
            n = len(xs or aims)
            return [row(k / 30, camera={**CAM, "pos": [xs[k] if xs else 0.0, 1.5, 0.0],
                                        "target": [aims[k] if aims else xs[k] if xs else 0.0, 1.5, -10.0]})
                    for k in range(n)]
        self.assertEqual(len(pops(tel([0, 1, 0, 0]))), 1)
        self.assertEqual(len(pops(tel([0, 0, 1, 1, 0, 0]))), 1)
        self.assertEqual(len(pops(tel([0, 0, 1, -1, 0, 0]))), 1)
        self.assertEqual(len(pops(tel(aims=[0, 3, 0, 0]))), 1)
        self.assertEqual(len(pops(tel([0, 0.02, 0.04, 1.06, 0.08]))), 1)

    def test_a_row_without_the_field_of_view_is_not_a_zoom_in_the_moves(self):
        # GPT review R16-F2: the pops judged the zoom only where fov is known, but the moves read
        # a row without it as 0, so a camera travelling at 1 m/s with fov on every other row
        # combined travel and zoom, and a still one never held still
        def tel(speed, n, fov_every=2, zoom=0.0):
            out = []
            for k in range(n):
                cam = {"pos": [speed * k / 30, 1.5, 0.0], "target": [speed * k / 30, 1.5, -10.0]}
                if k % fov_every == 0:
                    cam["fov"] = 35.0 + zoom * k / 30
                out.append(row(k / 30, camera=cam))
            return out
        checks = lambda t: [d["check"] for d in physics.camera(t, 30)]
        self.assertEqual(checks(tel(1.0, 12)), [])
        self.assertEqual(checks(tel(0.0, 30)), [])
        # where the zoom is known, the moves still see it
        self.assertEqual(checks(tel(1.0, 12, fov_every=1, zoom=10.0)), ["camera_compound"])
        self.assertEqual(checks(tel(1.0, 30, fov_every=1)), ["camera_no_hold"])

    def test_a_zoom_with_the_field_of_view_on_alternate_rows_is_a_move(self):
        # GPT review R17-F5: the fix for R16-F2 judged the zoom only between two rows that both
        # give the field of view, so a camera zooming at 10 deg/s with fov on every other row
        # never zoomed: it held still, and with travel it made no compound move
        def tel(speed, n, zoom, fov_every=2):
            out = []
            for k in range(n):
                cam = {"pos": [speed * k / 30, 1.5, 0.0], "target": [speed * k / 30, 1.5, -10.0]}
                if k % fov_every == 0:
                    cam["fov"] = 35.0 + zoom * k / 30
                out.append(row(k / 30, camera=cam))
            return out
        checks = lambda t: [d["check"] for d in physics.camera(t, 30)]
        self.assertEqual(checks(tel(0.0, 30, zoom=10.0)), ["camera_no_hold"])
        self.assertEqual(checks(tel(1.0, 12, zoom=10.0)), ["camera_compound"])
        self.assertEqual(checks(tel(0.0, 30, zoom=10.0, fov_every=3)), ["camera_no_hold"])
        # and as every row giving it
        self.assertEqual(checks(tel(0.0, 30, zoom=10.0, fov_every=1)), checks(tel(0.0, 30, zoom=10.0)))
        # no zoom stays no zoom
        self.assertEqual(checks(tel(0.0, 30, zoom=0.0)), [])
        self.assertEqual(checks(tel(1.0, 12, zoom=0.0)), [])

    def test_a_camera_row_without_the_field_of_view_does_not_stop_the_checks(self):
        # GPT review R17-F2: physics.camera took a row without fov, but moving_flags projected
        # it, so moving_flags and checks.run stopped with a KeyError
        from unittest import mock
        def cam(k, missing):
            c = dict(CAM)
            if k in missing:
                del c["fov"]
            return c
        three = [row(k / 30, {"b": {"pos": [0.1 * k, 1, -5]}}, camera=cam(k, {1})) for k in range(3)]
        self.assertEqual(physics.moving_flags(three, aspect=9 / 16, width_px=160), [False, True, True])
        self.assertEqual(physics.camera(three, 30), [])
        # through the checks, with the rows each side of a cut without it too
        view = {"frames": 60, "info": {"fps": 30.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": 30,
                "shots": [{"id": "a", "scene": "a.js", "duration": 1}, {"id": "b", "scene": "b.js", "duration": 1}]}
        tel = [{"t": k / 30, "t_shot": k % 30 / 30, "shot": "ab"[k // 30], "frame": k,
                "bodies": {"jet": {"pos": [0.1 * k, 1, -5]}}, "camera": cam(k, {1, 29, 30})} for k in range(60)]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(60)]):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        self.assertEqual(rep["defects"], [])

    def test_an_arm_whose_tip_moves_is_motion_with_or_without_the_field_of_view(self):
        # GPT review R18-F1: an arm whose origin stays put and whose named tip moves, with the
        # field of view missing on the middle row, was judged in the world by its origin alone:
        # nothing moved, and three identical pictures held unreported
        def tel(drop=(), shots=None):
            t = [row(k / 30, camera={"pos": [0, 1, 0], "target": [0, 1, -1], "fov": 60},
                     bodies={"arm": {"pos": [0, 1, -5], "points": {"tip": [x, 1, -5]}}}) for k, x in enumerate((0, 1, 2))]
            for k in drop:
                del t[k]["camera"]["fov"]
            for r, sh in zip(t, shots or ()):
                r["shot"] = sh
            return t
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        for drop in ((), (1,), (0, 1, 2)):
            with self.subTest(drop=drop):
                moving = physics.moving_flags(tel(drop), aspect=1, width_px=160)
                self.assertEqual(moving, [False, True, True])
                self.assertEqual(physics.moving_flags(tel(drop)), [False, True, True])
                self.assertEqual(perception.stalls(frozen, 30, moving=moving), [{"t0": 0.033, "f0": 1, "frames": 2}])
        # an arm that stays put does not move, and two shots are not compared
        still = tel((1,))
        for r in still:
            r["bodies"]["arm"]["points"]["tip"] = [0, 1, -5]
        self.assertEqual(physics.moving_flags(still, aspect=1, width_px=160), [False, False, False])
        self.assertEqual(physics.moving_flags(tel((0, 1, 2), ["a", "a", "b"]), aspect=1, width_px=160), [False, True, False])

    def test_filling_the_field_of_view_takes_one_walk(self):
        # GPT review R19-F6: each row without fov searched the rows that give it, so 16,000 rows
        # with fov on alternate rows took 5.6 s. Now one walk, with the same fill as before
        def slow(tel):                          # the fill as 908f64b made it
            out, shots = list(tel), {}
            for k, r in enumerate(tel):
                if "camera" in r:
                    shots.setdefault(r.get("shot"), []).append(k)
            for rows in shots.values():
                have = [k for k in rows if "fov" in tel[k]["camera"]]
                if not have or len(have) == len(rows):
                    continue
                at = lambda k: float(tel[k].get("t", k))
                for k in rows:
                    if k in have:
                        continue
                    before, after = [h for h in have if h < k], [h for h in have if h > k]
                    if before and after:
                        a, b = before[-1], after[0]
                        ta, tb = at(a), at(b)
                        w = (at(k) - ta) / (tb - ta) if tb != ta else 0.0
                        fov = tel[a]["camera"]["fov"] + (tel[b]["camera"]["fov"] - tel[a]["camera"]["fov"]) * w
                    else:
                        fov = float(tel[before[-1] if before else after[0]]["camera"]["fov"])
                    out[k] = {**tel[k], "camera": {**tel[k]["camera"], "fov": fov}}
            return out
        rng = np.random.default_rng(19)
        for trial in range(200):
            n = int(rng.integers(1, 40))
            tel = []
            for k in range(n):
                r = {"t": k / 30, "shot": "ab"[int(rng.random() < 0.3 and k > n / 2)]}
                if rng.random() < 0.9:
                    r["camera"] = {"pos": [0, 0, 0], "target": [0, 0, -1]}
                    if rng.random() < 0.4:
                        r["camera"]["fov"] = float(rng.uniform(20, 80))
                tel.append(r)
            if rng.random() < 0.2 and n > 2:
                tel[1]["t"] = tel[0]["t"]      # two rows at one time
            self.assertEqual(physics._fill_fov(tel), slow(tel), trial)
        big = [row(k / 30, camera={"pos": [0, 0, 0], "target": [0, 0, -1], **({"fov": 40 + k / 1000} if k % 2 == 0 else {})})
               for k in range(20000)]
        started = time.perf_counter()
        filled = physics._fill_fov(big)
        self.assertLess(time.perf_counter() - started, 2.0)       # 908f64b took over 8 s
        self.assertAlmostEqual(filled[1]["camera"]["fov"], 40.001)
        self.assertEqual(filled[-1]["camera"]["fov"], 40 + 19998 / 1000)

    def test_a_move_that_stays_outside_the_picture_is_no_motion(self):
        # GPT review R19-F1: a named point 90 m outside the frame moving 1 m a frame made three
        # same pictures "moving", so they were reported as a stall, with fov on every row and
        # with the middle row's filled in
        half = 10 * math.tan(math.radians(20))      # half the frame's width and height 10 m out
        def at(sx, sy=0.5):                         # the world point shown at (sx, sy) of the picture
            return [(sx - 0.5) * 2 * half, 1.5 + (0.5 - sy) * 2 * half, -10]
        def tel(path, drop=()):
            t = [row(k / 30, camera={"pos": [0, 1.5, 0], "target": [0, 1.5, -10], "fov": 40},
                     bodies={"arm": {"pos": [0, 1.5, -10], "points": {"tip": p}}}) for k, p in enumerate(path)]
            for k in drop:
                del t[k]["camera"]["fov"]
            return t
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        gpt = [[100, 1.5, -10], [101, 1.5, -10], [102, 1.5, -10]]
        cases = {"GPT's point, far out": (gpt, [False, False, False]),
                 "along the frame, just outside": ([at(1.05), at(1.1), at(1.15)], [False, False, False]),
                 "past the frame, above it": ([at(-0.5, -0.2), at(0.5, -0.2), at(1.5, -0.2)], [False, False, False]),
                 "into the frame": ([at(1.1), at(0.95), at(0.8)], [False, True, True]),
                 "out of the frame, and on outside it": ([at(0.9), at(1.05), at(1.2)], [False, True, False]),
                 "to the frame's edge": ([at(1.2), at(1.0), at(1.0)], [False, True, False])}
        for name, (path, want) in cases.items():
            for drop in ((), (1,)):
                with self.subTest(name, drop=drop):
                    moving = physics.moving_flags(tel(path, drop), aspect=1, width_px=160)
                    self.assertEqual(moving, want)
                    stalls = perception.stalls(frozen, 30, moving=moving)
                    self.assertEqual(stalls, [{"t0": 0.033, "f0": 1, "frames": 2}] if any(want) else [])

    def test_a_point_shown_in_neither_frame_is_no_motion(self):
        # GPT review R20-F2: a point left of the frame, then right of it, then left again was
        # "moving" because the move between crossed the frame, but a frame is a moment and
        # shows the point in neither picture, so three same pictures were reported as a stall
        half = 10 * math.tan(math.radians(20))
        def at(sx, sy=0.5):
            return [(sx - 0.5) * 2 * half, 1.5 + (0.5 - sy) * 2 * half, -10]
        def tel(path, drop=()):
            t = [row(k / 30, camera={"pos": [0, 1.5, 0], "target": [0, 1.5, -10], "fov": 40},
                     bodies={"cube": {"pos": p}}) for k, p in enumerate(path)]
            for k in drop:
                del t[k]["camera"]["fov"]
            return t
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        cases = {"GPT's point, across and back": ([at(-0.2), at(1.2), at(-0.2)], [False, False, False]),
                 "across, corner to corner": ([at(-0.5, -0.5), at(1.5, 1.5), at(-0.5, 1.5)], [False, False, False]),
                 "across, and stopping in the frame": ([at(-0.2), at(1.2), at(0.5)], [False, False, True]),
                 "from the frame's edge, across": ([at(0.0), at(1.2), at(1.3)], [False, True, False])}
        for name, (path, want) in cases.items():
            for drop in ((), (1,)):
                with self.subTest(name, drop=drop):
                    moving = physics.moving_flags(tel(path, drop), aspect=1, width_px=160)
                    self.assertEqual(moving, want)
                    stalls = perception.stalls(frozen, 30, moving=moving)
                    self.assertEqual(stalls, [{"t0": 0.033, "f0": 1, "frames": 2}] if any(want) else [])

    def test_a_subject_that_goes_behind_the_camera_and_back_is_motion(self):
        # GPT review R20-F1: a subject 0.2 m in front of the lens, then 0.2 m behind it, then in
        # front again was skipped on both pairs of rows, so three same pictures were no stall
        def tel(path, drop=()):
            t = [row(k / 30, camera={"pos": [0, 1.5, 0], "target": [0, 1.5, -1], "fov": 40},
                     bodies={"cube": {"pos": p}}) for k, p in enumerate(path)]
            for k in drop:
                del t[k]["camera"]["fov"]
            return t
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        front, behind, far_left = [0, 1.5, -0.2], [0, 1.5, 0.2], [-5, 1.5, -0.2]
        cases = {"GPT's subject, behind and back": ([front, behind, front], [False, True, True]),
                 "behind, then into the picture": ([behind, behind, front], [False, False, True]),
                 "behind the camera throughout": ([behind, [0, 1.5, 0.4], behind], [False, False, False]),
                 "outside the frame, then behind": ([far_left, behind, far_left], [False, False, False])}
        for name, (path, want) in cases.items():
            for drop in ((), (1,)):
                with self.subTest(name, drop=drop):
                    moving = physics.moving_flags(tel(path, drop), aspect=1, width_px=160)
                    self.assertEqual(moving, want)
                    stalls = perception.stalls(frozen, 30, moving=moving)
                    self.assertEqual(stalls, [{"t0": 0.033, "f0": 1, "frames": 2}] if any(want) else [])
        self.assertTrue(physics._in_frame(0.5, 0.5, 1) and physics._in_frame(0, 1, 1))
        self.assertFalse(physics._in_frame(0.5, 0.5, -1) or physics._in_frame(1.01, 0.5, 1) or physics._in_frame(math.nan, 0.5, 1))

    def test_a_subject_nearer_than_the_near_plane_is_out_of_the_picture(self):
        # GPT review R21-F2: a sphere 0.2 m, then 0.05 m, then 0.2 m in front of the lens, at the
        # picture's centre, is clipped by the near plane (0.1 m) on the middle frame, so that frame
        # is black; the probe stayed at (0.5, 0.5), so a frozen picture was no stall
        def tel(path, drop=(), planes=None):
            cam = {"pos": [0, 1.5, 0], "target": [0, 1.5, -1], "fov": 40, **(planes or {})}
            t = [row(k / 30, camera=dict(cam), bodies={"ball": {"pos": p}}) for k, p in enumerate(path)]
            for k in drop:
                del t[k]["camera"]["fov"]
            return t
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        near, far = [0, 1.5, -0.2], [0, 1.5, -0.05]
        cases = {"GPT's sphere, nearer than the near plane and back": ([near, far, near], None, [False, True, True]),
                 "the same, with the planes in telemetry": ([near, far, near], {"near": 0.1, "far": 4000}, [False, True, True]),
                 "a near plane of 0.01 m draws it": ([near, far, near], {"near": 0.01, "far": 4000}, [False, False, False]),
                 "past the far plane and back": ([[0, 1.5, -50], [0, 1.5, -150], [0, 1.5, -50]], {"near": 0.1, "far": 100}, [False, True, True]),
                 "nearer than the near plane throughout": ([far, [0, 1.5, -0.06], far], None, [False, False, False])}
        for name, (path, planes, want) in cases.items():
            for drop in ((), (1,)):
                with self.subTest(name, drop=drop):
                    moving = physics.moving_flags(tel(path, drop, planes), aspect=1, width_px=160)
                    self.assertEqual(moving, want)
                    stalls = perception.stalls(frozen, 30, moving=moving)
                    self.assertEqual(stalls, [{"t0": 0.033, "f0": 1, "frames": 2}] if any(want) else [])
        self.assertEqual(physics._planes({}), (0.1, 4000.0))
        self.assertEqual(physics._planes({"near": 0.5, "far": 50}), (0.5, 50.0))
        self.assertEqual(physics._planes({"near": "x", "far": math.nan}), (0.1, 4000.0))
        with open(os.path.join(ROOT, "library", "stage.js"), encoding="utf-8") as f:
            stage = f.read()
        self.assertIn("new THREE.PerspectiveCamera(fov, ctx.width / ctx.height, 0.1, 4000)", stage)   # the defaults' source
        self.assertIn("near: camera.near, far: camera.far", stage)

    def test_the_still_world_is_looked_for_between_the_clipping_planes(self):
        # GPT review R22-F2: with a far plane of 0.6 m, the probes for the still world, placed on
        # the ground or 1 km out, were all past it, so a camera turning on a close-up moved nothing
        # and a frozen close-up was no stall; and a far plane changed from 4000 to 100 m and back
        # put them out of view and in again, so three same pictures were a stall
        def look(yaw):
            return [math.sin(math.radians(yaw)), 1.5, -math.cos(math.radians(yaw))]
        def cam(pos=(0, 1.5, 0), yaw=0.0, **planes):
            p = list(pos)
            return {"pos": p, "target": [p[0] + look(yaw)[0], 1.5, p[2] + look(yaw)[2]], "fov": 40, **planes}
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        close = {"near": 0.1, "far": 0.6}
        cases = {"GPT's close-up, the view turning": ([cam(yaw=0, **close), cam(yaw=4, **close), cam(yaw=8, **close)], [False, True, True]),
                 "a close-up dolly": ([cam((0, 1.5, 0), **close), cam((0, 1.5, -0.05), **close), cam((0, 1.5, -0.1), **close)], [False, True, True]),
                 "a still close-up": ([cam(**close)] * 3, [False, False, False]),
                 "GPT's far plane, 4000 to 100 m and back": ([cam(near=0.1, far=4000), cam(near=0.1, far=100), cam(near=0.1, far=4000)],
                                                             [False, False, False]),
                 "a far plane of 100 m, the view turning": ([cam(yaw=0, far=100), cam(yaw=4, far=100), cam(yaw=8, far=100)], [False, True, True])}
        for name, (cams, want) in cases.items():
            for drop in ((), (1,)):
                with self.subTest(name, drop=drop):
                    tel = [row(k / 30, camera=dict(c)) for k, c in enumerate(cams)]
                    for k in drop:
                        del tel[k]["camera"]["fov"]
                    moving = physics.moving_flags(tel, aspect=1, width_px=160)
                    self.assertEqual(moving, want)
                    stalls = perception.stalls(frozen, 30, moving=moving)
                    self.assertEqual(stalls, [{"t0": 0.033, "f0": 1, "frames": 2}] if any(want) else [])
        # each probe lies between the planes, on a ground in reach or out to 1 km otherwise
        for c in (cam(**close), cam(near=0.1, far=4000), cam(near=2, far=3), {**cam(), "target": [0, 0, -1]}):
            n, f = physics._planes(c)
            for w in physics._world_probes(c, 1.0):
                z = physics.project(c, w, 1.0)[2]
                self.assertTrue(n < z < f, (c, z))
        ground = physics._world_probes({**cam(), "target": [0, 0, -1]}, 1.0)
        self.assertTrue(all(abs(w[1]) < 1e-9 for w in ground))     # looking down from 1.5 m: on the ground

    def test_a_close_up_whose_still_scene_is_not_told_is_unsure(self):
        # GPT review R23-F4: a camera moving 1 mm a frame past a still square 0.2 m away (near
        # 0.1 m, far 0.6 m, fov 40) changed the picture by 0.06 a frame, but the probes for the
        # still world, placed 0.59 m out, moved less than half a pixel, so a frozen copy was no
        # stall, with fov on every row and with the middle one filled in
        def tel(xs, still=None, drop=(), yaw=(0, 0, 0), **planes):
            out = []
            for k, x in enumerate(xs):
                c = {"pos": [x, 1.5, 0], "target": [x + math.sin(math.radians(yaw[k])), 1.5, -math.cos(math.radians(yaw[k]))],
                     "fov": 40, **planes}
                out.append(row(k / 30, camera=c, **({"still": still} if still else {})))
            for k in drop:
                del out[k]["camera"]["fov"]
            return out
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        close = {"near": 0.1, "far": 0.6}
        square = [[dx, 1.5 + dy, -0.2] for dx in (-0.02, 0.02) for dy in (-0.02, 0.02)]
        hold = [{"t0": 0.033, "f0": 1, "frames": 2}]
        for drop in ((), (1,)):
            with self.subTest(drop=drop):
                gpt = tel([0, 0.001, 0.002], drop=drop, **close)
                self.assertEqual(physics.moving_flags(gpt, aspect=1, width_px=160), [False, False, False])   # as GPT found
                unsure = physics.unsure_flags(gpt, aspect=1, width_px=160)
                self.assertEqual(unsure, [False, True, True])
                self.assertEqual(perception.stalls(frozen, 30, moving=unsure), hold)
                told = tel([0, 0.001, 0.002], still=square, drop=drop, **close)       # the scene says where the square is
                self.assertEqual(physics.moving_flags(told, aspect=1, width_px=160), [False, True, True])
                self.assertEqual(physics.unsure_flags(told, aspect=1, width_px=160), [False, False, False])
                far_square = [[p[0], p[1], -50] for p in square]                     # told, and far: still, and sure
                far = tel([0, 0.001, 0.002], still=far_square, drop=drop, near=0.1, far=4000)
                self.assertEqual(physics.moving_flags(far, aspect=1, width_px=160), [False, False, False])
                self.assertEqual(physics.unsure_flags(far, aspect=1, width_px=160), [False, False, False])
                # GPT review R24-F5: a far still plane, reported, with the camera moving 1 cm a frame
                # sideways: its points move 0.0155 px, and the frames are rightly the same; the guessed
                # probes on the ground nearby moved, so a scene that drew every frame had a major stall
                plane = [[x, y, -500] for x in (-50, 50) for y in (-30, 30)]
                gpt = tel([0, 0.01, 0.02], still=plane, drop=drop, near=0.1, far=4000)
                gpt = [{**r, "camera": {**r["camera"], "target": [r["camera"]["pos"][0], 0.5, -1]}} for r in gpt]
                self.assertEqual(physics.moving_flags(gpt, aspect=1, width_px=160), [False, False, False])
                self.assertEqual(perception.stalls(frozen, 30, moving=physics.moving_flags(gpt, aspect=1, width_px=160)), [])
                # a body that moves is still judged beside the still points
                mover = [{**r, "bodies": {"jet": {"pos": [0.3 * k, -1.0, -2.5]}}} for k, r in enumerate(gpt)]
                self.assertEqual(physics.moving_flags(mover, aspect=1, width_px=160), [False, True, True])
                turn = tel([0, 0, 0], drop=drop, yaw=(0, 0.05, 0.1), **close)       # a turn moves near and far alike
                self.assertEqual(physics.unsure_flags(turn, aspect=1, width_px=160), [False, False, False])
                still = tel([0, 0, 0], drop=drop, **close)
                self.assertEqual(physics.unsure_flags(still, aspect=1, width_px=160), [False, False, False])
        # the checks report such a hold as minor, saying why, and not where a sure hold covers it
        from unittest import mock
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        rows = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k,
                 "camera": {"pos": [0.001 * k, 1.5, 0], "target": [0.001 * k, 1.5, -1], "fov": 40, **close}} for k in range(30)]
        for sure, want in (([], [(1, "telemetry does not say")]), ([{"t0": 0.4, "f0": 12, "frames": 3}], [(3, "while the scene moves")])):
            view = {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": sure, "pops": [], "flicker": 0.0,
                    "unsure_stalls": [{"t0": 0.4, "f0": 12, "frames": 3}]}
            seen = {}
            def watch(path, **kw):
                seen.setdefault("unsure", kw.get("unsure"))
                return view
            with mock.patch.object(checks.perception, "watch", watch), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]):
                rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, rows)
            got = [(d["severity"], d["message"]) for d in rep["defects"] if d["check"] == "stall"]
            self.assertEqual(len(got), 1, got)
            self.assertEqual(got[0][0], want[0][0])
            self.assertIn(want[0][1], got[0][1])
            self.assertTrue(any(seen["unsure"][1:]))

    @unittest.skipUnless(HAVE_NODE, "needs node")
    def test_the_aircraft_reports_positions_fine_enough_to_differentiate(self):
        # Codex's review of c77df1b: the aircraft wrote its position to a tenth of a millimetre,
        # and dynamics, taking its second difference times fps², read the hero's 2.27 m/s² stop
        # as 2.88 at 60 fps and 4.32 at 120, over the 2.5 limit of a heavy body
        probe = ("const m = await import(process.argv[1]); const fps = +process.argv[2];"
                 "const s = t => 187.3 + m.cruiseThenStop(t, 4.0, 0.1, 3.4) + m.startThenCruise(t, 6.0, 8.6, 5.0);"
                 "console.log(JSON.stringify(Array.from({ length: 15 * fps }, (_, f) => s(f / fps))));")
        src = open(os.path.join(ROOT, "library", "aircraft.js"), encoding="utf-8").read()
        digits = int(re.search(r"pos: \[\+tmp\.x\.toFixed\((\d+)\), 0, \+tmp\.z\.toFixed\((\d+)\)\]", src).group(1))
        self.assertTrue(re.search(rf"contact: \[\+tmp\.x\.toFixed\({digits}\), \+\(tmp\.y - w\.r\)\.toFixed\({digits}\), "
                                  rf"\+tmp\.z\.toFixed\({digits}\)\]", src), "wheel contacts as fine as the position")
        for fps in (30, 60, 120):
            with self.subTest(fps=fps):
                out = subprocess.run(["node", "--input-type=module", "-e", probe, os.path.join(ROOT, "library", "motion.js"),
                                      str(fps)], capture_output=True, text=True, timeout=60)
                self.assertEqual(out.returncode, 0, out.stderr)
                tel = [{"t": f / fps, "bodies": {"jet": {"pos": [round(x, digits), 0, 0], "mass": "heavy", "limits": {"accel": 2.5}}}}
                       for f, x in enumerate(json.loads(out.stdout))]
                self.assertEqual(physics.dynamics(tel, fps), [])

    def test_the_still_points_of_both_rows_are_used(self):
        # GPT review R25-F8: a camera moving 10 cm a frame past a still point 0.2 m away, with
        # another 500 m away; the near one leaves the frame after the first row, and only the
        # later row's points were used, so a frozen picture passed
        def cam(x):
            return {"pos": [x, 1.5, 0], "target": [x, 1.5, -1], "fov": 40}
        near, far = [0.0, 1.5, -0.2], [0.0, 1.5, -500.0]
        tel = [row(0.0, camera=cam(0.0), still=[near, far]), row(1 / 30, camera=cam(0.1), still=[far]),
               row(2 / 30, camera=cam(0.2), still=[far])]
        moving = physics.moving_flags(tel, aspect=1, width_px=160)
        self.assertEqual(moving, [False, True, False])
        frozen = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        self.assertEqual(perception.stalls(frozen, 30, moving=moving), [{"t0": 0.033, "f0": 1, "frames": 2}])
        # the same point given by both rows is one probe
        both = [row(0.0, camera=cam(0.0), still=[far, far]), row(1 / 30, camera=cam(0.0), still=[far])]
        self.assertEqual(physics.moving_flags(both, aspect=1, width_px=160), [False, False])

    def test_a_picture_frozen_through_a_zoom_with_the_field_of_view_on_some_rows_is_a_stall(self):
        # GPT review R18-F1: a row without fov made its pair of rows judged in the world, where
        # a zoom is no motion, so a picture frozen through a zoom that gave fov on alternate rows
        # was never "moving" and its stall went unreported
        fps = 30
        def zoom(gives):
            tel = []
            for k in range(30):
                c = {"pos": [0, 1.6, 5], "target": [0, 1, 0]}
                if gives(k):
                    c["fov"] = 40 + 10 * k / fps
                tel.append(row(k / fps, {"jet": {"pos": [1, 1, 0]}}, camera=c))
            return tel
        frozen = np.zeros((30, 18, 32), dtype=np.float32)
        for gives in (lambda k: True, lambda k: k % 2 == 0, lambda k: k % 3 == 1):
            moving = physics.moving_flags(zoom(gives), aspect=16 / 9, width_px=320)
            self.assertGreaterEqual(sum(moving), 25)
            found = perception.stalls(frozen, fps, moving)
            self.assertEqual(len(found), 1)
            self.assertGreaterEqual(found[0]["frames"], 25)
        # a shot none of whose rows give it is judged in the world: the still camera and jet held
        self.assertEqual(perception.stalls(frozen, fps, physics.moving_flags(zoom(lambda k: False), aspect=16 / 9,
                                                                            width_px=320)), [])
        # with no zoom, the field of view given now and then moves nothing
        still = [row(k / fps, {"jet": {"pos": [1, 1, 0]}}, camera={"pos": [0, 1.6, 5], "target": [0, 1, 0],
                                                                   **({"fov": 40} if k % 2 else {})}) for k in range(30)]
        self.assertEqual(sum(physics.moving_flags(still, aspect=16 / 9, width_px=320)), 0)

    def test_moving_flags_are_screen_space(self):
        def rows(z, step):
            return [row(k / 30, {"b": {"pos": [0, 1, z - step * k]}}, camera=CAM) for k in range(3)]
        far = rows(-200, 0.001)      # 1 mm a frame at 200 m: no pixel moves at 160 px
        self.assertEqual(physics.moving_flags(far, aspect=9 / 16, width_px=160), [False, False, False])
        self.assertEqual(physics.moving_flags(far), [False, True, True])        # world-space fallback
        near = [row(k / 30, {"b": {"pos": [0.1 * k, 1, -5]}}, camera=CAM) for k in range(3)]
        self.assertEqual(physics.moving_flags(near, aspect=9 / 16, width_px=160), [False, True, True])
        dolly = [row(k / 30, camera={**CAM, "pos": [0, 1.5, -0.2 * k], "target": [0, 1.5, -10 - 0.2 * k]}) for k in range(3)]
        self.assertEqual(physics.moving_flags(dolly, aspect=9 / 16, width_px=160), [False, True, True])

    def test_moving_flags_do_not_compare_two_shots(self):
        # GPT review R14-F1: a body placed elsewhere in the next shot read as moving at the cut
        tel = [row(k / 60, {"b": {"pos": [0 if k < 20 else 1, 1, -5]}}, camera=CAM, shot="a" if k < 20 else "b")
               for k in range(40)]
        self.assertEqual(physics.moving_flags(tel, aspect=16 / 9, width_px=160), [False] * 40)
        self.assertEqual(physics.moving_flags(tel), [False] * 40)
        tel[25]["bodies"]["b"]["pos"] = [1.2, 1, -5]
        self.assertEqual([k for k, m in enumerate(physics.moving_flags(tel, aspect=16 / 9, width_px=160)) if m], [25, 26])

    def test_flash_frames(self):
        tel = [row(k / 30, {"jet": {"pos": [0, 0, 0], "flash": 1.0 if k == 3 else 0.0}}) for k in range(6)]
        self.assertEqual(physics.flash_frames(tel), {3, 4})

    def test_cut_connection(self):
        a = [row(0, handoff={"id": "bar", "xy": [0.5, 0.6]})]
        self.assertEqual(physics.cut_continuity(a, [row(0, handoff={"id": "bar", "xy": [0.52, 0.62]})], None, 0.56), [])
        d = physics.cut_continuity(a, [row(0, handoff={"id": "bar", "xy": [0.5, 0.75]})], None, 0.56)
        self.assertEqual(d[0]["check"], "connection")
        d = physics.cut_continuity([row(0)], [row(0)], None, 0.56, connect=True)
        self.assertEqual((d[0]["check"], d[0]["severity"]), ("connection", 1))

    def test_typography_and_never_list(self):
        o = {"id": "c", "text": "Hello", "opacity": 1, "x": 0.02, "y": 0.1, "w": 0.5, "h": 0.05, "font_px": 60, "stroke_px": 0}
        self.assertEqual(physics.typography([row(0, overlay=[o])])[0]["check"], "safe_area")
        typing = [row(k / 30, overlay=[{**o, "x": 0.1, "text": "Hello"[:k + 1]}]) for k in range(5)]
        found, manual = physics.never_list(typing, ["text that types itself", "glass cards", "purple glow"])
        self.assertEqual([d["check"] for d in found], ["never"])
        self.assertEqual(manual, ["glass cards"])

    def test_typing_is_remembered_after_the_text_changes(self):
        o = {"id": "c", "opacity": 1, "x": 0.1, "y": 0.1, "w": 0.5, "h": 0.05, "font_px": 60, "stroke_px": 0}
        texts = ["H", "HE", "HEL", "HELL", "HELLO", "GOODBYE", "G", "GO", "GOO", "GOOD"]
        found, _ = physics.never_list([row(k / 30, overlay=[{**o, "text": t}]) for k, t in enumerate(texts)],
                                      ["text that types itself"])
        self.assertEqual([d["message"] for d in found], ["text 'HELLO' types itself", "text 'GOOD' types itself"])
        self.assertEqual([d["t"] for d in found], [0.0, 0.2])

    def test_a_caption_shown_whole_each_time_it_appears_does_not_type(self):
        # A, gone, AB, gone, ABC, hidden, ABCD: each line is set whole when it appears
        o = {"id": "c", "opacity": 1, "x": 0.1, "y": 0.1, "w": 0.5, "h": 0.05, "font_px": 60, "stroke_px": 0}
        frames = [[{**o, "text": "A"}], [], [{**o, "text": "AB"}], [], [{**o, "text": "ABC"}],
                  [{**o, "text": "ABC", "opacity": 0.0}], [{**o, "text": "ABCD"}]]
        found, _ = physics.never_list([row(k / 30, overlay=f) for k, f in enumerate(frames)], ["text that types itself"])
        self.assertEqual(found, [])
        # without the gaps it types
        found, _ = physics.never_list([row(k / 30, overlay=[{**o, "text": t}]) for k, t in enumerate(["A", "AB", "ABC", "ABCD"])],
                                      ["text that types itself"])
        self.assertEqual([d["message"] for d in found], ["text 'ABCD' types itself"])

    def test_a_camera_move_is_not_everything_bouncing(self):
        never = ["everything bouncing at once"]
        cam = lambda z: {"pos": [0, 0, z], "target": [0, 0, z - 10], "fov": 40}
        def plates(k, push=0.0, bounce=0.0):
            # five 3D labels in a row; a push-in spreads them about the centre, a bounce lifts each its own way
            s = 1 + push * k
            return [{"id": f"p{i}", "text": "X", "opacity": 1, "world": True, "font_px": 40, "stroke_px": 0,
                     "x": 0.5 + (0.15 * i - 0.35) * s, "y": 0.7 + bounce * math.sin(k + i), "w": 0.1 * s, "h": 0.05 * s}
                    for i in range(5)]
        pushed = [row(k / 30, camera=cam(-0.1 * k), overlay=plates(k, push=0.01)) for k in range(4)]
        self.assertEqual(physics.never_list(pushed, never)[0], [])
        bouncing = [row(k / 30, camera=cam(-0.1 * k), overlay=plates(k, push=0.01, bounce=0.01)) for k in range(4)]
        self.assertEqual([d["check"] for d in physics.never_list(bouncing, never)[0]], ["never"])
        # with the camera still, labels that all rise together are bouncing, not a tilt
        rising = [row(k / 30, camera=cam(0), overlay=[{**o, "y": o["y"] - 0.01 * k} for o in plates(0)]) for k in range(4)]
        self.assertEqual([d["check"] for d in physics.never_list(rising, never)[0]], ["never"])


class TestLedger(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "ledger.json")
        self.now = [0.0]

    def tearDown(self):
        shutil.rmtree(self.dir)

    def ledger(self, **budget):
        return Ledger(self.path, budget, clock=lambda: self.now[0])

    def test_attempt_cap_and_same_key_is_not_a_new_attempt(self):
        lg = self.ledger(max_attempts_per_shot=3)
        for k in ("a", "b", "a"):                   # the last: a deleted cache file, rendered again
            lg.allow("s", "draft", k, 10)
            lg.record("render", shot="s", tier="draft", key=k, frames=10, cache="miss", seconds=1)
        self.assertEqual(lg.attempts("s", "draft"), 2)   # the same render again used no attempt
        lg.allow("s", "draft", "c", 10)
        lg.record("render", shot="s", tier="draft", key="c", frames=10, cache="miss", seconds=1)
        lg.allow("t", "draft", "c", 10)             # another shot: its own count
        with self.assertRaises(BudgetExceeded):
            lg.allow("s", "draft", "a", 10)         # no attempt left: not even for a known key

    def test_another_shots_render_is_not_a_free_attempt(self):
        # GPT review R3-F1: shot B has used its one attempt; a key that shot A rendered is a
        # new attempt for B, not "the same render again"
        lg = self.ledger(max_attempts_per_shot=2)
        lg.record("render", shot="B", tier="draft", key="K1", frames=10, cache="miss", seconds=1)
        lg.record("render", shot="A", tier="draft", key="K2", frames=10, cache="miss", seconds=1)
        lg.allow("B", "draft", "K2", 10)
        lg.record("render", shot="B", tier="draft", key="K2", frames=10, cache="miss", seconds=1)
        self.assertEqual(lg.attempts("B", "draft"), 2)   # K2 is B's second attempt, though A rendered it
        self.assertEqual(lg.attempts("A", "draft"), 1)
        with self.assertRaises(BudgetExceeded):
            lg.allow("B", "draft", "K1", 10)
        lg.allow("A", "draft", "K2", 10)

    def test_a_failed_render_again_uses_an_attempt(self):
        # GPT review R6-F3: a key the shot had once rendered stayed exempt from the cap however
        # often rendering it again failed: with one attempt allowed, a hundred failures passed
        lg = self.ledger(max_attempts_per_shot=3)
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="miss", seconds=1)
        lg.allow("s", "draft", "K", 10)             # its cache file was deleted: not a new attempt
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="failed", seconds=1)
        lg.allow("s", "draft", "K", 10)             # that failure was the second attempt of three...
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="failed", seconds=1)
        with self.assertRaises(BudgetExceeded):     # ...and it failed too
            lg.allow("s", "draft", "K", 10)
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="hit", seconds=0)
        self.assertEqual(lg.attempts("s", "draft"), 3)   # a cache hit is no attempt

    def test_a_render_left_unpublished_is_one_failed_attempt(self):
        # GPT review R7-F4: a render whose files could not be put in place records its time as
        # a finished render, then a failure with no time: one failed attempt, its time once
        lg = self.ledger(max_attempts_per_shot=3)
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="miss", seconds=5)
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="miss", seconds=6, run="r1")
        lg.record("render", shot="s", tier="draft", key="K", frames=10, cache="failed", seconds=0,
                  reason="not published", run="r1")
        self.assertEqual(lg.attempts("s", "draft"), 2)    # K once, and the unpublished try
        self.assertEqual(lg.render_seconds("draft"), 11)
        self.assertEqual(lg.summary()["renders"], {"draft": 1})
        self.assertEqual(lg.summary()["failed"], {"draft": 1})
        lg.record("render", shot="s", tier="draft", key="L", frames=10, cache="miss", seconds=6, run="r2")
        lg.record("render", shot="s", tier="draft", key="L", frames=10, cache="failed", seconds=0,
                  reason="not published", run="r2")
        self.assertEqual(lg.attempts("s", "draft"), 3)    # L never finished: it is no finished render
        with self.assertRaises(BudgetExceeded):
            lg.allow("s", "draft", "L", 10)

    def test_no_render_starts_once_the_attempts_are_used(self):
        # GPT review R7-F3: with two attempts allowed, keys A and B rendered, and then each
        # rendered again after its cache file was deleted, and both failed: four attempts used.
        # A render can fail, so none may start once a shot has no attempt left.
        lg = self.ledger(max_attempts_per_shot=2)
        for k in ("A", "B"):
            lg.allow("s", "draft", k, 10)
            lg.record("render", shot="s", tier="draft", key=k, frames=10, cache="miss", seconds=1)
        for k in ("A", "B"):
            with self.assertRaises(BudgetExceeded):
                lg.allow("s", "draft", k, 10)
            lg.record("render", shot="s", tier="draft", key=k, frames=10, cache="failed", seconds=1)
        self.assertEqual(lg.attempts("s", "draft"), 4)   # recorded by hand: the ledger never allowed them

    def test_failed_renders_use_attempts_and_time(self):
        lg = self.ledger(max_attempts_per_shot=2, max_render_seconds={"draft": 100})
        for _ in range(2):
            lg.record("render", shot="s", tier="draft", key="a", frames=10, cache="failed", seconds=30)
        self.assertEqual(lg.attempts("s", "draft"), 2)
        self.assertEqual(lg.render_seconds("draft"), 60)
        with self.assertRaises(BudgetExceeded):
            lg.allow("s", "draft", "a", 10)
        self.assertEqual(lg.summary()["failed"], {"draft": 2})
        self.assertEqual(lg.summary()["cache_hits"], {})

    def test_render_time_allowance_and_deadline(self):
        lg = self.ledger(max_render_seconds={"final": 100})
        lg.record("render", shot="s", tier="final", key="a", frames=10, cache="miss", seconds=100)
        with self.assertRaises(BudgetExceeded):
            lg.allow("t", "final", "b", 10)
        lg = Ledger(os.path.join(self.dir, "l2.json"), {"deadline_hours": 1}, clock=lambda: self.now[0])
        lg.record("render", shot="s", tier="final", key="a", frames=10, cache="miss", seconds=100)  # 10 s a frame
        self.now[0] = 3500                                       # 100 s left
        lg.allow("t", "final", "b", 9)
        with self.assertRaises(BudgetExceeded):
            lg.allow("t", "final", "c", 20)

    def test_a_render_that_would_overrun_the_allowance_is_refused(self):
        lg = self.ledger(max_render_seconds={"draft": 100})
        lg.record("render", shot="s", tier="draft", key="a", frames=60, cache="miss", seconds=60)   # 1 s a frame
        lg.allow("t", "draft", "b", 40)                          # 60 + 40 fits
        with self.assertRaises(BudgetExceeded):
            lg.allow("t", "draft", "b", 41)                      # 60 + 41 would not

    def test_the_same_render_again_still_costs_time(self):
        # a deleted cache file is not a new attempt, but rendering it again takes time
        lg = self.ledger(max_attempts_per_shot=2, max_render_seconds={"draft": 100})
        lg.record("render", shot="s", tier="draft", key="a", frames=10, cache="miss", seconds=95)
        with self.assertRaisesRegex(BudgetExceeded, "allowance"):
            lg.allow("s", "draft", "a", 10)
        lg = Ledger(os.path.join(self.dir, "l2.json"), {"max_attempts_per_shot": 2, "deadline_hours": 1},
                    clock=lambda: self.now[0])
        lg.record("render", shot="s", tier="draft", key="a", frames=10, cache="miss", seconds=100)
        self.now[0] = 3550                                       # 50 s left, 100 s needed
        with self.assertRaisesRegex(BudgetExceeded, "deadline"):
            lg.allow("s", "draft", "a", 10)

    def test_a_passed_deadline_refuses_even_without_an_estimate(self):
        # no finished render at the tier, so no seconds-per-frame estimate: the deadline still holds
        lg = self.ledger(deadline_hours=1)
        lg.record("render", shot="s", tier="final", key="a", frames=10, cache="failed", seconds=5)
        self.now[0] = 7200
        with self.assertRaises(BudgetExceeded):
            lg.allow("s", "final", "a", 10)
        with self.assertRaises(BudgetExceeded):
            lg.allow("t", "draft", "b", 10)            # a tier never rendered

    def test_opening_without_a_budget_keeps_the_stored_one(self):
        Ledger(self.path, {"max_attempts_per_shot": 2}).record("cut", tier="draft")
        Ledger(self.path).record("check", tier="draft", defects=0)
        self.assertEqual(Ledger(self.path).budget, {"max_attempts_per_shot": 2})

    def test_a_run_opened_later_cannot_move_the_deadline(self):
        # a run opened at 0 and another at 100 s on a ledger with no file yet: the deadline
        # counts from 0 whichever of them writes first or last
        a = self.ledger(deadline_hours=1)
        self.now[0] = 100
        b = self.ledger(deadline_hours=1)
        b.record("check", tier="draft", defects=0)
        a.record("check", tier="draft", defects=0)
        b.record("check", tier="draft", defects=0)
        self.assertEqual(Ledger(self.path).data["started"], 0)
        self.now[0] = 3650
        with self.assertRaises(BudgetExceeded):
            b.allow("s", "draft", "k", 10)
        # nor can a run that opened before the file existed but writes after it
        other = os.path.join(self.dir, "l2.json")
        early = Ledger(other, clock=lambda: 0.0)
        late = Ledger(other, {"deadline_hours": 1}, clock=lambda: 100.0)
        late.record("check", tier="draft", defects=0)
        early.record("check", tier="draft", defects=0)
        self.assertEqual(Ledger(other).data["started"], 0)

    def test_a_run_writes_the_stored_budget_not_its_own(self):
        # each run holds to the budget it was opened with; the file keeps the one declared last
        a = self.ledger(max_attempts_per_shot=2)
        b = self.ledger(max_attempts_per_shot=5)
        a.record("render", shot="s", tier="draft", key="x", frames=10, cache="miss", seconds=1)
        a.record("render", shot="s", tier="draft", key="y", frames=10, cache="miss", seconds=1)
        self.assertEqual(Ledger(self.path).budget, {"max_attempts_per_shot": 5})
        with self.assertRaises(BudgetExceeded):
            a.allow("s", "draft", "z", 10)
        b.allow("s", "draft", "z", 10)
        reader = Ledger(self.path)                     # opened without a budget: it uses the stored one
        reader.allow("s", "draft", "z", 10)
        self.ledger(max_attempts_per_shot=1)           # declared after the reader opened
        with self.assertRaises(BudgetExceeded):
            reader.allow("s", "draft", "z", 10)

    def test_two_runs_on_one_ledger_lose_nothing(self):
        # two cuts (or a cut and a check) on one work folder each hold their own Ledger
        a, b = self.ledger(max_attempts_per_shot=2), self.ledger(max_attempts_per_shot=2)
        a.record("render", shot="s", tier="draft", key="x", frames=10, cache="miss", seconds=1)
        b.record("check", tier="draft", defects=0)
        a.record("render", shot="s", tier="draft", key="y", frames=10, cache="miss", seconds=1)
        a.checkpoint("cut", 1)
        b.checkpoint("check", 2)
        stored = Ledger(self.path)
        self.assertEqual([e["stage"] for e in stored.data["entries"]], ["render", "check", "render"])
        self.assertEqual(stored.data["checkpoints"], {"cut": 1, "check": 2})
        with self.assertRaises(BudgetExceeded):          # b sees a's two attempts
            b.allow("s", "draft", "z", 10)

    def test_two_runs_cannot_both_spend_the_last_of_an_allowance(self):
        # 10 s spent at 1 s a frame; each run asks for 80 frames, and 100 s allows only one of them
        Ledger(self.path, {"max_render_seconds": {"draft": 100}}).record(
            "render", shot="s", tier="draft", key="old", frames=10, cache="miss", seconds=10)
        refused, started = [], threading.Barrier(2)
        def run(key):
            lg = Ledger(self.path, {"max_render_seconds": {"draft": 100}})
            started.wait()
            try:
                with lg.reserve("s", "draft", key, 80):
                    time.sleep(0.3)                            # the render
                    lg.record("render", shot="s", tier="draft", key=key, frames=80, cache="miss", seconds=80)
            except BudgetExceeded:
                refused.append(key)
        runs = [threading.Thread(target=run, args=(k,)) for k in ("a", "b")]
        for r in runs:
            r.start()
        for r in runs:
            r.join()
        self.assertEqual(len(refused), 1)
        self.assertEqual(Ledger(self.path).render_seconds("draft"), 90)

    def test_resumes_from_file(self):
        lg = self.ledger()
        lg.record("render", shot="s", tier="draft", key="a", frames=10, cache="miss", seconds=5)
        lg.checkpoint("cut", {"ok": True})
        again = self.ledger()
        self.assertEqual(again.render_seconds("draft"), 5)
        self.assertEqual(again.data["checkpoints"]["cut"], {"ok": True})


class TestFilm(unittest.TestCase):
    def setUp(self):
        self.film = filmlib.load(FILM)

    def test_holdshort_film_is_valid(self):
        self.assertEqual(filmlib.validate(self.film, ROOT), [])
        self.assertEqual(filmlib.total_frames(self.film), 450)

    def test_every_message_can_be_written_out(self):
        # GPT review R21-F6: a shot id holding "\ud800" was escaped in its own message, but the
        # duration's message named the shot by it as it was, so encoding that message to UTF-8
        # raised. Each text in the film, and each key, is given a lone surrogate in turn, with a
        # duration of zero beside it, and every message must be text
        import copy
        def texts(v, at=()):
            if isinstance(v, dict):
                for k, x in v.items():
                    yield from texts(x, at + (k,))
            elif isinstance(v, list):
                for i, x in enumerate(v):
                    yield from texts(x, at + (i,))
            elif isinstance(v, str):
                yield at
        spots = list(texts(self.film))
        self.assertIn(("shots", 0, "id"), spots)
        for at in spots:
            for extra in ({}, {"duration": 0}, {"scene": "gone.js"}):
                with self.subTest(at=at, extra=extra):
                    f = copy.deepcopy(self.film)
                    o = f
                    for k in at[:-1]:
                        o = o[k]
                    o[at[-1]] = "x\ud800"
                    for shot in f["shots"]:
                        shot.update(extra)
                    for e in filmlib.validate(f, ROOT):
                        e.encode("utf-8")
        f = copy.deepcopy(self.film)
        f["shots"][0].update(id="x\ud800", duration=0)
        errs = filmlib.validate(f, ROOT)
        self.assertIn("x\\ud800: duration must be a positive number of seconds", errs)

    def test_a_grade_with_a_filter_that_changes_frames_in_time_is_said_to_hold_them(self):
        # The breaker's review of 981f6d7: tpad=stop=10:stop_mode=clone,hflip clones the last frame
        # ten times, and the report said it could not tell what the grade does to the frames. Each
        # of these pads, tiles, picks, zooms over or mixes frames, as FFmpeg 6.1 has them
        for name in ("tpad", "repeatfields", "tile", "untile", "thumbnail", "zoompan", "amplify", "phase",
                     "fieldhint", "dedot", "tlut2", "mcdeint"):
            self.assertEqual(filmlib.grade_timing(f"{name},hflip")[0], "holds", name)
        self.assertEqual(filmlib.grade_timing("tpad=stop=10:stop_mode=clone,hflip")[0], "holds")
        self.assertEqual(filmlib.grade_timing("hflip")[0], "unknown")
        if HAVE_FFMPEG:
            have = {line.split()[1] for line in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True,
                                                               text=True).stdout.splitlines()
                    if len(line.split()) > 2 and "->" in line.split()[2]}
            self.assertEqual(sorted(filmlib.FRAME_FILTERS - have), [])

    def test_story_clock_must_match_the_timeline(self):
        f = copy.deepcopy(self.film)
        first = {**f["shots"][0], "id": "a", "duration": 8.7, "params": {"t0": 0}}
        f["shots"] = [first, {**first, "id": "b", "duration": 6.3, "params": {"t0": 8.7}}]
        self.assertEqual(filmlib.validate(f, ROOT), [])
        self.assertEqual([x["start_t"] for x in filmlib.timeline(f)], [0.0, 8.7])
        f["shots"][1]["params"]["t0"] = 9.0
        errs = filmlib.validate(f, ROOT)
        self.assertEqual(len(errs), 1)
        self.assertIn("story clock", errs[0])

    def test_frame_timeout_must_be_positive(self):
        for bad in (0, -1, "60", True):
            f = {**self.film, "frame_timeout_s": bad}
            self.assertIn("frame_timeout_s must be a number of seconds from 0.001 to 2147483.647", filmlib.validate(f, ROOT), bad)
        self.assertEqual(filmlib.validate({**self.film, "frame_timeout_s": 90}, ROOT), [])

    def test_the_spec_s_times_must_be_finite_numbers(self):
        # GPT review R16-F4: with story_clock, a first shot's params.t0 of "0" raised TypeError
        # and one of false passed as 0. Found while fixing it: a duration of true passed as one
        # second, one of Infinity raised OverflowError, and a frame timeout of NaN or Infinity
        # passed, to be written into a job the renderer's JSON.parse refuses
        f = copy.deepcopy(self.film)
        first = {**f["shots"][0], "id": "a", "duration": 8.7, "params": {"t0": 0}}
        f["shots"] = [first, {**first, "id": "b", "duration": 6.3, "params": {"t0": 8.7}}]
        for bad in ("0", False, True, None, [0]):
            f["shots"][0]["params"]["t0"] = bad
            self.assertEqual(filmlib.validate(f, ROOT), [f"a: params.t0 is {bad!r}, but the shot starts at 0s on the story clock"], bad)
        f["shots"][0]["params"]["t0"] = 0.0
        self.assertEqual(filmlib.validate(f, ROOT), [])
        for bad in (True, float("nan"), float("inf"), "1", 0, -1):
            g = copy.deepcopy(f)
            g["story_clock"] = False
            g["shots"][1]["duration"] = bad
            self.assertEqual(filmlib.validate(g, ROOT), ["b: duration must be a positive number of seconds"], bad)
        for bad in (float("nan"), float("inf")):
            self.assertIn("frame_timeout_s must be a number of seconds from 0.001 to 2147483.647",
                          filmlib.validate({**self.film, "frame_timeout_s": bad}, ROOT), bad)

    def test_times_must_fit_a_render(self):
        # GPT review R17-F3: a duration of 1e-10 s passed and made a shot of no frames, one of
        # 1e308 s stopped the validation with an OverflowError, a frame timeout of 10**400 passed
        # (an integer is never NaN), and one of 2147484 s passed to a Node timer that holds at
        # most 2^31 - 1 ms, which then failed every frame after 1 ms
        f = copy.deepcopy(self.film)
        f["story_clock"] = False
        for bad, why in ((1e-10, "less than one frame"), (1e-8, "less than one frame"),
                         (1e308, "than a render can count"), (2 ** 53, "than a render can count")):
            g = copy.deepcopy(f)
            g["shots"][0]["duration"] = bad
            errs = filmlib.validate(g, ROOT)
            self.assertEqual(len(errs), 1, (bad, errs))
            self.assertIn(why, errs[0], bad)
        for bad in (10 ** 400, -10 ** 400):
            g = copy.deepcopy(f)
            g["shots"][0]["duration"] = bad
            self.assertEqual(filmlib.validate(g, ROOT), [f"{g['shots'][0]['id']}: duration must be a positive number of seconds"])
        for bad in (10 ** 400, 2147484, 2147483.648, 0.0009):
            self.assertIn("frame_timeout_s must be a number of seconds from 0.001 to 2147483.647",
                          filmlib.validate({**f, "frame_timeout_s": bad}, ROOT), bad)
        for good in (2147483, 2147483.647, 0.001, 1):
            self.assertEqual(filmlib.validate({**f, "frame_timeout_s": good}, ROOT), [], good)
        self.assertEqual(filmlib.frames_of(1 / 30, 30), 1)

    def test_durations_are_whole_frames(self):
        f = copy.deepcopy(self.film)
        f["story_clock"] = False
        f["shots"][0]["duration"] = 14.99
        self.assertTrue(any("whole number of frames" in e for e in filmlib.validate(f, ROOT)))

    def test_a_grade_may_only_use_filters_that_keep_every_frame_where_it_is(self):
        # GPT review R3-F3: a grade is applied to the master; one that drops, repeats, reorders,
        # retimes or moves frames puts the master out of step with the telemetry and the sound
        def errs(grade):
            return filmlib.validate({**self.film, "finish": {"grade": grade, "grain": 30}}, ROOT)
        for good in ("", "eq=contrast=1.1:saturation=0.9", "colorchannelmixer=rr=0.6:gg=0.1:bb=1.0,vignette=PI/5:dither=0",
                     "eq=brightness='0.12*sin(2*PI*0.3)':eval=frame", "curves=preset=lighter, unsharp=5:5:0.5",
                     "hue=s=0", "lut3d=file='grade,v2.cube'", "lut3d=file=grade\\,v2.cube"):
            self.assertEqual(errs(good), [], good)
        for bad in ("reverse", "setpts=PTS+1/TB", "fps=15,fps=30", "eq=contrast=1.1,shuffleframes=1 0",
                    "tmix=frames=3", "minterpolate=fps=60", "select='not(eq(n\\,3))'", "hflip", "crop=100:100",
                    "re\\verse", "'reverse'", "eq;reverse", "[in]eq[out]", "eq,,hue=s=0", "eq='1",
                    "eq@look=gamma=1.1", "negate@'x\\',reverse,negate@x'\\'",          # GPT review R4-F1
                    "eq=gamma='1\\',reverse,eq=gamma='1", "negate,eq=brightness='0.1\\',reverse,eq=brightness=0'"):
            e = errs(bad)
            self.assertEqual(len(e), 1, bad)
            self.assertTrue(e[0].startswith("finish.grade"), e)
            # GPT review R8-F1: the cut's own reading of the grade refuses it too, before it runs it
            with self.assertRaisesRegex(ValueError, "^film spec: finish.grade", msg=bad):
                cut.check_grade({**self.film, "finish": {"grade": bad}}, "preview")
        self.assertEqual(filmlib.validate({**self.film, "finish": {"grade": 3}}, ROOT), ["finish.grade must be text"])
        self.assertEqual(filmlib.validate({**self.film, "finish": "eq"}, ROOT), ["finish must be an object"])

    def test_a_grade_must_do_the_same_to_every_frame(self):
        # Review before GPT's eighth round: the cut ran a grade on a 64-by-64 still picture with
        # a time base of 1/fps and no byte positions, and refused it if the picture changed; a
        # grade that used the picture's size, its pts, time base or byte position, or enable=,
        # was something else there than in the mux, and could hide a picture that froze there.
        # The grade is now read for anything that can change from frame to frame, as FFmpeg reads
        # it, through both levels of quoting and unnamed values.
        def errs(grade):
            return filmlib.validate({**self.film, "finish": {"grade": grade}}, ROOT)
        for bad in (
                # the review's grades, which a 64-by-64 still picture let through
                "lut=y=128:u=128:v=128,vignette=angle='PI/5*gt(w,64)',eq=contrast=5,gblur=sigma=2",
                "lut=y=128:u=128:v=128,vignette=angle='0.1*gt(w,64)':dither=0,lut=y='if(gte(val,128),180,80)',gblur=sigma=3",
                "vignette=dither=0:angle='PI/5+0.1*sin(2*PI*t)*gt(w,64)':eval=frame,eq=contrast=5",
                "vignette=dither=0:angle='PI/5+0.1*sin(2*PI*t)*gt(pts,1000)':eval=frame,eq=contrast=5",
                "eq=brightness='0.05*gt(pos,0)':eval=frame",
                # driven by the frame, as the spec used to allow
                "colorchannelmixer=rr=0.6:gg=0.1:bb=1.0,vignette=PI/5", "eq=brightness='0.12*sin(2*PI*t*5)':eval=frame",
                "hue=H=t", "hue='t*10'", "eq=1:'0.1*gt(n,3)'", "vignette='PI/5*gt(tb,0.01)':dither=0",
                "eq=brightness='0.1*mod(floor(time(0)*20),2)':eval=frame",      # the clock: a still run can be too quick
                "eq=gamma='1+0.0001*st(0,ld(0)+1)':eval=frame", "eq=brightness='0.05*random(0)':eval=frame",
                # quoted and escaped as FFmpeg unquotes them, at both levels
                "eq=brightness='0.1*g t(t,1)':eval=frame", "eq=brightness=0.1*g\\ t(t\\,1):eval=frame",
                "eq=brightness=\\'0.1*gt(t\\,1)\\':eval=frame", "hue=H=PI/2\\:s=t",
                # switched on and off, or read from a file
                "negate=enable='gt(t,3)'", "vignette=dither=0:enable='gt(w,64)'", "boxblur=2:enable=1",
                "eq=/brightness=look.txt", "curves=/master=curve.txt",
                # dithered, or an option FFmpeg would place where the grade does not say
                "vignette", "vignette=dither=y", "vignette=dither=0:dither=1", "vignette=PI/5:w/2:h/2:forward:init:0",
                "eq=gamma=1:0.2", "eq=x=1", "vignette=dither=0:foo=1"):
            e = errs(bad)
            self.assertEqual(len(e), 1, (bad, e))
            self.assertTrue(e[0].startswith("finish.grade"), e)
        for good in ("vignette=dither=0", "vignette=PI/5:dither=off", "vignette=a=PI/4:dither=FALSE",
                     "vignette=PI/5:dither=+00:mode=backward:eval=frame", "eq=brightness=0.1*sin(1)+P\\ I/9",
                     "eq=brightness='0.05*sin(2*PI*0.3)':eval=frame", "eq=1.1:0.02:0.9", "hue=s=0:H=PI/2", "boxblur=20",
                     "lut=y='if(gte(val,128),180,80)'", "eq=contrast=1.2:brightness=-3e-2", "unsharp=5:5:0.5"):
            self.assertEqual(errs(good), [], good)

    def test_a_finish_that_is_not_an_object_is_refused(self):
        # GPT review R4-F6: a finish of null, [] or false read as "no finish" here, while the cut
        # read it as given and failed after rendering
        for bad in (None, [], False, "", 0, "eq"):
            self.assertEqual(filmlib.validate({**self.film, "finish": bad}, ROOT), ["finish must be an object"], bad)
        self.assertEqual(filmlib.validate({**self.film, "finish": {}}, ROOT), [])

    def test_mux_refuses_the_grades_and_grains_the_film_spec_refuses(self):
        # GPT review R9-F2: cut.mux put any grade and grain it was handed into FFmpeg's filter
        # graph, so a caller of its own could run what the film spec refuses, reverse for one.
        # It now checks both as film.validate does, before FFmpeg runs; cut._mux is the unchecked
        # form, for tests of what the checks find in a master made another way
        with tempfile.TemporaryDirectory() as d:
            picture, out = os.path.join(d, "missing.mp4"), os.path.join(d, "master.mp4")
            for grade in ("reverse", "shuffleframes=1 0", "setpts=PTS+1/TB", "fps=15,fps=30", "vignette",
                          "eq=brightness='0.1*sin(t)':eval=frame", "negate@x,reverse", "eq=/brightness=b.txt", ["eq"]):
                self.assertTrue(filmlib.validate({**self.film, "finish": {"grade": grade}}, ROOT), grade)
                with self.assertRaisesRegex(ValueError, r"^film spec: finish\.grade", msg=grade):
                    cut.mux(picture, None, out, grade=grade)
            for grain in ("1,reverse,noise=alls=1", "8", -5, True, 2.5, 101, None):
                self.assertTrue(filmlib.validate({**self.film, "finish": {"grain": grain}}, ROOT), grain)
                with self.assertRaisesRegex(ValueError, r"^film spec: finish\.grain must be a whole number", msg=repr(grain)):
                    cut.mux(picture, None, out, grain=grain)
            self.assertEqual(os.listdir(d), [])

    def test_tier_sizes(self):
        self.assertEqual([filmlib.size(self.film, t) for t in ("preview", "draft", "final")],
                         [(270, 480), (540, 960), (1080, 1920)])


class TestConcepts(unittest.TestCase):
    def test_board(self):
        board = concepts.load(BOARD)
        self.assertEqual(concepts.validate(board, ROOT), [])
        b = copy.deepcopy(board)
        b["concepts"] = b["concepts"][:9]
        self.assertTrue(any("at least 10" in e for e in concepts.validate(b, ROOT)))
        b = copy.deepcopy(board)
        b["chosen"]["id"] = next(c["id"] for c in board["concepts"] if c["id"] not in {s["id"] for s in board["shortlist"]})
        self.assertIn("chosen concept must come from the shortlist", concepts.validate(b, ROOT))


class TestOpeningsBudget(unittest.TestCase):
    def test_the_board_budget_bounds_the_openings(self):
        from studio.__main__ import main
        board = concepts.load(BOARD)
        board["budget"] = {"max_attempts_per_shot": 0}
        work = tempfile.mkdtemp()
        try:
            path = os.path.join(work, "board.json")
            with open(path, "w") as f:
                json.dump(board, f)
            with self.assertRaises(BudgetExceeded):   # refused before any rendering
                main(["openings", path, "--work", work])
        finally:
            shutil.rmtree(work)


class TestReviewTally(unittest.TestCase):
    """Ballots map back to candidates through the sealed key; tampering and bad ballots fail."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.key = {"salt": "x", "tokens": {"t1": "old", "t2": "new", "t3": "hybrid"}}
        orders = {"j1": ["t1", "t2", "t3"], "j2": ["t3", "t1", "t2"], "j3": ["t2", "t3", "t1"]}
        self.public = {"question": "q", "commitment": review._digest(self.key),
                       "judges": {j: {review.LETTERS[i]: f"sheet-{t}.png" for i, t in enumerate(o)} for j, o in orders.items()}}
        self.write("key.json", self.key)
        self.write("pack.json", self.public)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, obj):
        with open(os.path.join(self.dir, name), "w") as f:
            json.dump(obj, f)

    def letter(self, judge, cand):
        tok = next(t for t, c in self.key["tokens"].items() if c == cand)
        return next(L for L, s in self.public["judges"][judge].items() if s == f"sheet-{tok}.png")

    def ballot(self, judge, ranking, **extra):
        self.write(f"ballot-{judge}.json", {"ranking": [self.letter(judge, c) for c in ranking], **extra})

    def test_winner_and_agreement(self):
        for j in ("j1", "j2", "j3"):
            self.ballot(j, ["new", "hybrid", "old"])
        r = review.tally(self.dir, legacy=True)
        self.assertEqual(r["winner"], "new")
        self.assertEqual(r["borda"], {"hybrid": 3, "new": 6, "old": 0})
        self.assertEqual(r["kendall_w"], 1.0)

    def test_tie_is_reported_not_broken_by_name(self):
        self.ballot("j1", ["new", "old", "hybrid"])
        self.ballot("j2", ["old", "new", "hybrid"])
        r = review.tally(self.dir, legacy=True)
        self.assertIsNone(r["winner"])
        self.assertEqual(r["tied"], ["new", "old"])

    def test_tampered_key_is_refused(self):
        self.ballot("j1", ["new", "old", "hybrid"])
        self.write("key.json", {**self.key, "tokens": {"t1": "new", "t2": "old", "t3": "hybrid"}})
        with self.assertRaises(ValueError):
            review.tally(self.dir, legacy=True)

    def test_a_judge_must_be_shown_each_sheet_once(self):
        # an old pack seals only the key, so its letter map can be edited without breaking the seal
        self.public["judges"]["j1"] = {"A": "sheet-t1.png", "B": "sheet-t1.png", "C": "sheet-t3.png"}
        self.write("pack.json", self.public)
        self.write("ballot-j1.json", {"ranking": ["A", "B", "C"]})
        with self.assertRaisesRegex(ValueError, "j1 was not shown each sheet exactly once"):
            review.tally(self.dir, legacy=True)

    def test_the_stored_openings_review_still_tallies(self):
        src = os.path.join(ROOT, "productions", "holdshort", "evaluations", "openings-review")
        for name in os.listdir(src):
            if name != "tally.json":
                shutil.copy(os.path.join(src, name), self.dir)
        with open(os.path.join(src, "tally.json")) as f:
            # its commitment, as recorded in EVALUATION.md
            self.assertEqual(review.tally(self.dir, commitment="c77eb8603e3c", legacy=True), json.load(f))

    def test_an_old_pack_is_tallied_only_when_asked_for(self):
        # a version 1 pack seals only the key and its ballots name no pack: a version 2 pack
        # rewritten as one would lose both checks, so the old rules apply only on request
        self.ballot("j1", ["new", "old", "hybrid"])
        with self.assertRaisesRegex(ValueError, "version 1 pack"):
            review.tally(self.dir)
        self.assertEqual(review.tally(self.dir, legacy=True)["winner"], "new")

    def test_a_pack_resealed_with_another_key_fails_the_recorded_commitment(self):
        # whoever can rewrite the folder can seal a new key; only a commitment recorded
        # elsewhere when the pack was made tells the two apart
        recorded = self.public["commitment"]
        swapped = {**self.key, "tokens": {"t1": "new", "t2": "old", "t3": "hybrid"}}
        self.write("key.json", swapped)
        self.write("pack.json", {**self.public, "commitment": review._digest(swapped)})
        self.ballot("j1", ["new", "old", "hybrid"])
        review.tally(self.dir, legacy=True)                     # consistent with itself
        for anchor in (recorded, recorded[:12]):
            with self.assertRaisesRegex(ValueError, "not the commitment recorded"):
                review.tally(self.dir, commitment=anchor, legacy=True)
        with self.assertRaisesRegex(ValueError, "at least 12"):
            review.tally(self.dir, commitment=recorded[:6], legacy=True)
        self.write("key.json", self.key)
        self.write("pack.json", self.public)
        review.tally(self.dir, commitment=recorded[:12], legacy=True)

    def test_bad_ballots_are_refused(self):
        self.write("ballot-j1.json", {"ranking": ["A", "B"]})
        with self.assertRaises(ValueError):
            review.tally(self.dir, legacy=True)
        self.write("ballot-j1.json", {"ranking": ["A", "B", "C"], "reasons": {"D": "not shown"}})
        with self.assertRaises(ValueError):
            review.tally(self.dir, legacy=True)


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
class TestMedia(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def scenes(self, *names):
        """A root that holds the named scene files, for a film spec whose renders a test fakes:
        the cut validates the spec, and a shot's scene must be a file under its root."""
        root = tempfile.mkdtemp(dir=self.dir)
        for name in names:
            with open(os.path.join(root, name), "w") as f:
                f.write("// a test's scene: the test fakes its render\n")
        return root

    def test_pack_hides_names_and_seals_the_key(self):
        vids = {}
        for name, src in (("old", "testsrc"), ("new", "smptebars")):
            p = os.path.join(self.dir, f"{name}-render.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}=size=160x120:rate=10:duration=1",
                            "-pix_fmt", "yuv420p", p], check=True)
            vids[name] = p
        out = os.path.join(self.dir, "pack")
        pub = review.pack(vids, out, judges=2, frames=2, rng=np.random.default_rng(1))
        with open(os.path.join(out, "pack.json")) as f:
            text = f.read()
        self.assertNotIn("old", text)
        self.assertNotIn("new", text)
        with open(os.path.join(out, "key.json")) as f:
            self.assertEqual(review.seal(json.load(f), pub), pub["commitment"])
        for letters in pub["judges"].values():
            self.assertEqual(sorted(letters), ["A", "B"])
            for sheet in letters.values():
                self.assertTrue(os.path.exists(os.path.join(out, sheet)))

    def test_pack_seals_the_letters_and_sheets_and_ballots_name_it(self):
        vids = {}
        for name, src in (("old", "testsrc"), ("new", "smptebars")):
            p = os.path.join(self.dir, f"{name}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}=size=160x120:rate=10:duration=1",
                            "-pix_fmt", "yuv420p", p], check=True)
            vids[name] = p
        out = os.path.join(self.dir, "pack")
        pub = review.pack(vids, out, judges=2, frames=2, rng=np.random.default_rng(1))
        def write(name, obj):
            with open(os.path.join(out, name), "w") as f:
                json.dump(obj, f)
        write("ballot-j1.json", {"pack": pub["pack"], "ranking": ["A", "B"]})
        self.assertEqual(review.tally(out, commitment=pub["pack"])["judges"], 1)
        # a ballot cast for another pack, or naming none
        for other in ({"pack": "0" * 12}, {}):
            write("ballot-j1.json", {**other, "ranking": ["A", "B"]})
            with self.assertRaisesRegex(ValueError, "j1: the ballot"):
                review.tally(out, commitment=pub["pack"])
        write("ballot-j1.json", {"pack": pub["pack"], "ranking": ["A", "B"]})
        # the letters a judge was shown, swapped after the ballots came in
        j1 = pub["judges"]["j1"]
        write("pack.json", {**pub, "judges": {**pub["judges"], "j1": {"A": j1["B"], "B": j1["A"]}}})
        with self.assertRaisesRegex(ValueError, "sealed commitment"):
            review.tally(out, commitment=pub["pack"])
        write("pack.json", pub)
        # GPT review R3-F7: checked only against itself, a pack rewritten and resealed passes,
        # so a version 2 pack is tallied without its recorded commitment only when asked
        with self.assertRaisesRegex(ValueError, "recorded commitment"):
            review.tally(out)
        self.assertEqual(review.tally(out, unanchored=True)["judges"], 1)
        cli = [sys.executable, "-m", "studio", "tally", out]
        r = subprocess.run(cli, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("recorded commitment", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        r = subprocess.run(cli + ["--unanchored"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["judges"]), (0, 1))
        self.assertIn("checked against itself only", r.stderr)
        self.assertEqual(subprocess.run(cli + ["--commitment", pub["pack"]], cwd=ROOT, capture_output=True).returncode, 0)
        # a sheet replaced after the pack was sealed
        with open(os.path.join(out, j1["A"]), "ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "changed after the pack was sealed"):
            review.tally(out, commitment=pub["pack"])

    def test_pack_refuses_a_folder_that_holds_an_earlier_pack(self):
        # re-packing would give new letter orders to ballots cast under the old ones
        vids = {}
        for name, src in (("old", "testsrc"), ("new", "smptebars")):
            p = os.path.join(self.dir, f"{name}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}=size=160x120:rate=10:duration=1",
                            "-pix_fmt", "yuv420p", p], check=True)
            vids[name] = p
        out = os.path.join(self.dir, "pack")
        review.pack(vids, out, judges=2, frames=2, rng=np.random.default_rng(1))
        with open(os.path.join(out, "ballot-j1.json"), "w") as f:
            json.dump({"ranking": ["A", "B"]}, f)
        with self.assertRaises(FileExistsError):
            review.pack(vids, out, judges=2, frames=2, rng=np.random.default_rng(7))

    def test_a_contact_sheet_picks_frames_the_video_has(self):
        # GPT review R17-F6: the sheet sought times spread through the duration, and the last one
        # of a six-frame 30 fps video with n = 6 fell after its last frame, so ffmpeg gave no
        # picture and the sheet stopped with "not enough image data"
        from PIL import Image
        levels = [20 + 40 * k for k in range(6)]
        path = os.path.join(self.dir, "six.mp4")
        frames = np.stack([np.full((64, 64), v, np.uint8) for v in levels])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", path], input=frames.tobytes(), check=True)
        for n, picks in ((6, [0, 1, 2, 3, 4, 5]), (4, [0, 2, 3, 5]), (8, [0, 1, 1, 2, 3, 4, 4, 5]), (1, [3])):
            out = os.path.join(self.dir, f"sheet{n}.png")
            times = review.contact_sheet(path, out, n=n, cols=3, width=64)
            self.assertEqual(times, [round(k / 30, 3) for k in picks], n)
            sheet = np.asarray(Image.open(out).convert("L"), dtype=float)
            pad = 8
            seen = [sheet[pad + (i // 3) * (64 + pad + 28) + 28 + 32, pad + (i % 3) * (64 + pad) + 32] for i in range(n)]
            np.testing.assert_allclose(seen, [levels[k] for k in picks], atol=6, err_msg=str(n))

    def test_a_contact_sheet_gives_each_frame_its_own_time(self):
        # GPT review R18-F4: each tile's time was its frame's index over the frame rate, so in a
        # video whose frames come at 0, 0.1 and 2 s the last tile read 0.2 s
        from unittest import mock
        from PIL import Image, ImageDraw
        levels = [20, 120, 220]
        frames = np.stack([np.full((64, 64), v, np.uint8) for v in levels]).tobytes()
        def clip(name, stamps, start=0.0):
            # FFV1 in Matroska keeps every frame and its millisecond time: H.264 in MP4 did not
            # under FFmpeg 7.1.6, where ffprobe found two of three frames and none of one, so
            # this test failed there for its clips (GPT's review R19-F2). The clip is checked
            # before the sheet is.
            path = os.path.join(self.dir, name)
            when = "+".join(f"eq(N\\,{k})*{t}" for k, t in enumerate(stamps))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "10",
                            "-i", "-", "-frames:v", str(len(stamps)), "-vf", f"settb=1/1000,setpts='round(({start}+{when})/TB)'",
                            "-fps_mode", "passthrough", "-c:v", "ffv1", "-pix_fmt", "gray", path], input=frames, check=True)
            got = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "frame=best_effort_timestamp_time", "-of", "json", path],
                                            capture_output=True, text=True, check=True).stdout)["frames"]
            self.assertEqual([round(float(f["best_effort_timestamp_time"]), 3) for f in got], [start + t for t in stamps], name)
            return path
        printed = []
        real = ImageDraw.ImageDraw.text
        def text(self_, xy, words, *a, **kw):
            printed.append(words)
            return real(self_, xy, words, *a, **kw)
        cases = [(clip("vfr.mkv", [0, 0.1, 2.0]), 3, [0.0, 0.1, 2.0], [0, 1, 2]),
                 (clip("late.mkv", [0, 0.1, 2.0], start=5), 3, [0.0, 0.1, 2.0], [0, 1, 2]),   # a first frame at 5 s
                 (clip("fewer.mkv", [0, 0.1, 2.0]), 5, [0.0, 0.0, 0.1, 2.0, 2.0], [0, 0, 1, 2, 2]),
                 (clip("one.mkv", [0]), 2, [0.0, 0.0], [0, 0])]
        for path, n, want, picks in cases:
            with self.subTest(path=os.path.basename(path), n=n):
                out = os.path.join(self.dir, "sheet.png")
                printed.clear()
                with mock.patch.object(ImageDraw.ImageDraw, "text", text):
                    self.assertEqual(review.contact_sheet(path, out, n=n, cols=3, width=64), want)
                self.assertEqual(printed, [f"{t:.2f} s" for t in want])
                sheet = np.asarray(Image.open(out).convert("L"), dtype=float)
                pad = 8
                seen = [sheet[pad + (i // 3) * (64 + pad + 28) + 28 + 32, pad + (i % 3) * (64 + pad) + 32] for i in range(n)]
                np.testing.assert_allclose(seen, [levels[k] for k in picks], atol=6)

    def test_a_contact_sheet_of_a_stream_without_times_or_a_duration(self):
        # GPT review R19-F3: an elementary H.264 stream gives its frames no times and the file no
        # duration, and contact_sheet stopped with KeyError 'duration' (from qc.probe) before
        # the documented fallback; FFmpeg 7 also gives a one-frame video a rate of 0/0
        from unittest import mock
        from PIL import Image
        levels = [20, 120, 220]
        path = os.path.join(self.dir, "es.h264")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "10", "-i", "-",
                        "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", "-f", "h264", path],
                       input=np.stack([np.full((64, 64), v, np.uint8) for v in levels]).tobytes(), check=True)
        probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:frame=pts_time",
                                           "-of", "json", path], capture_output=True, text=True, check=True).stdout)
        self.assertNotIn("duration", probe.get("format", {}))           # the clip is as GPT's
        self.assertEqual(len(probe["frames"]), 3)
        self.assertTrue(all(f.get("pts_time") in (None, "N/A") for f in probe["frames"]))
        out = os.path.join(self.dir, "es.png")
        self.assertEqual(review.contact_sheet(path, out, n=3, cols=3, width=64), [0.0, 0.1, 0.2])
        sheet = np.asarray(Image.open(out).convert("L"), dtype=float)
        seen = [sheet[8 + 28 + 32, 8 + i * (64 + 8) + 32] for i in range(3)]
        np.testing.assert_allclose(seen, levels, atol=6)
        # no frame time and no duration: frame / fps, from either rate; with neither, refused
        for rates, want in (({"r_frame_rate": "10/1"}, [0.0, 0.1, 0.2]), ({"r_frame_rate": "0/0", "avg_frame_rate": "20/1"}, [0.0, 0.05, 0.1])):
            info = {"width": 64, "height": 64, "fps": review._rate(rates.get("r_frame_rate")) or review._rate(rates.get("avg_frame_rate"))}
            with mock.patch.object(review, "_probe_frames", return_value=([None] * 3, [None] * 3)), \
                    mock.patch.object(review, "_video", return_value=info):
                self.assertEqual(review.contact_sheet(path, out, n=3, cols=3, width=64), want)
        with mock.patch.object(review, "_probe_frames", return_value=([None] * 3, [None] * 3)), \
                mock.patch.object(review, "_video", return_value={"width": 64, "height": 64, "fps": None}):
            with self.assertRaisesRegex(ValueError, "no duration and no frame rate"):
                review.contact_sheet(path, out, n=3, cols=3, width=64)
        for v, want in (("30000/1001", 30000 / 1001), ("10/1", 10.0), ("25", 25.0), ("0/0", None), ("0/1", None),
                        ("N/A", None), (None, None), ("-5/1", None)):
            self.assertEqual(review._rate(v), want, v)

    def test_a_contact_sheet_finds_a_missing_time_from_its_neighbours(self):
        # GPT review R20-F3: a frame with no time between two that have one took the frame before's
        # plus a duration the stream did not give, else frame / fps, so 5, 6, -, 6.2 s at 10 fps read
        # 0, 1, 0.2 and 1.2 s; and a first frame with no time made the second the start
        from unittest import mock
        path = os.path.join(self.dir, "four.mkv")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "10", "-i", "-",
                        "-c:v", "ffv1", "-pix_fmt", "gray", path],
                       input=np.stack([np.full((64, 64), v, np.uint8) for v in (20, 90, 160, 230)]).tobytes(), check=True)
        out = os.path.join(self.dir, "four.png")
        info = {"width": 64, "height": 64, "fps": 10.0}
        real = subprocess.run
        def probed(own, dur):
            # ffprobe's answer for the frames, as GPT gave it at that boundary; the rest runs
            def run(cmd, *a, **k):
                if any("best_effort_timestamp_time" in str(c) for c in cmd):
                    frames = [{**({"best_effort_timestamp_time": f"{t:.6f}"} if t is not None else {}),
                               **({"duration_time": f"{d:.6f}"} if d is not None else {})} for t, d in zip(own, dur)]
                    return subprocess.CompletedProcess(cmd, 0, json.dumps({"frames": frames}), "")
                return real(cmd, *a, **k)
            return mock.patch.object(review.subprocess, "run", run)
        cases = {"GPT's gap, at 10 fps": (([5.0, 6.0, None, 6.2], [None] * 4, 10.0), [0.0, 1.0, 1.1, 1.2]),
                 "GPT's gap, with durations": (([5.0, 6.0, None, 6.2], [1.0, 0.1, 0.1, 0.1], 10.0), [0.0, 1.0, 1.1, 1.2]),
                 "GPT's missing first, with its duration": (([None, 5.1, 5.2, 5.3], [0.1, None, None, None], None), [0.0, 0.1, 0.2, 0.3]),
                 "a missing first, from the rate": (([None, 5.1, 5.2, 5.3], [None] * 4, 10.0), [0.0, 0.1, 0.2, 0.3]),
                 "a gap the rate overruns: spread": (([0.0, None, None, 0.1], [None] * 4, 10.0), [0.0, 0.033, 0.067, 0.1]),
                 "a gap with no step: spread": (([0.0, None, None, 0.3], [None] * 4, None), [0.0, 0.1, 0.2, 0.3]),
                 "a missing last": (([0.0, 0.1, 0.2, None], [0.1] * 4, None), [0.0, 0.1, 0.2, 0.3]),
                 "no times": (([None] * 4, [0.05] * 4, None), [0.0, 0.05, 0.1, 0.15])}
        for name, ((own, dur, fps), want) in cases.items():
            with self.subTest(name), probed(own, dur), \
                    mock.patch.object(review, "_video", return_value={**info, "fps": fps}):
                got = review.contact_sheet(path, out, n=4, cols=4, width=64)
                self.assertEqual(got, want)
                self.assertEqual(got, sorted(got))
        # a first frame whose time cannot be found refuses the sheet, as no time can be its start
        with probed([None, 5.1, 5.2, 5.3], [None] * 4), \
                mock.patch.object(review, "_video", return_value={**info, "fps": None}):
            with self.assertRaisesRegex(ValueError, "frame 0 has no time"):
                review.contact_sheet(path, out, n=4, cols=4, width=64)
        # the clip's own times, read as they are
        self.assertEqual(review.contact_sheet(path, out, n=4, cols=4, width=64), [0.0, 0.1, 0.2, 0.3])

    def test_a_contact_sheet_of_a_stream_whose_times_go_back_is_refused(self):
        # GPT review R21-F3: two six-frame MPEG-TS segments, each starting again at 0, joined:
        # FFmpeg decoded all 12 frames, and the sheet read 0 to 0.5 s twice; a gap between 5 and
        # 4 s was filled as 4.5 s
        seg = []
        for j, base in enumerate((20, 140)):
            path = os.path.join(self.dir, f"seg{j}.ts")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "10", "-i", "-",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-f", "mpegts", path],
                           input=np.stack([np.full((64, 64), base + 10 * k, np.uint8) for k in range(6)]).tobytes(), check=True)
            seg.append(path)
        joined = os.path.join(self.dir, "joined.ts")
        with open(joined, "wb") as out:
            for path in seg:
                with open(path, "rb") as f:
                    out.write(f.read())
        own, _ = review._probe_frames(joined)
        given = [t for t in own if t is not None]
        self.assertTrue(any(b < a for a, b in zip(given, given[1:])), own)      # the clip is as GPT's
        with self.assertRaisesRegex(ValueError, "times go back"):
            review.contact_sheet(joined, os.path.join(self.dir, "joined.png"), n=6, cols=3, width=64)
        self.assertEqual(review.contact_sheet(seg[0], os.path.join(self.dir, "seg.png"), n=6, cols=3, width=64),
                         [round(t - own[0], 3) for t in own[:6]])                 # one segment alone is fine
        with self.assertRaisesRegex(ValueError, "frame 2's time, 4 s, comes before frame 0's, 5 s"):
            review._fill_times([5.0, None, 4.0], [None] * 3, 10.0)
        self.assertEqual(review._fill_times([5.0, 5.0, None, 5.1], [None] * 4, None), [5.0, 5.0, 5.05, 5.1])   # equal is not back

    def test_a_flash_excuses_its_jump_from_telemetry_to_the_report(self):
        # checks.run -> physics.flash_frames -> perception.watch -> pops: a beacon frame's jump is expected
        fr = drift()
        fr[40] = np.clip(fr[40] + 0.3, 0, 1)
        path = os.path.join(self.dir, "pop.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", path],
                       input=(np.stack(fr) * 255).astype(np.uint8).tobytes(), check=True)
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
        cut = {"tier": "preview", "picture": path, "master": path}
        def pops(flash_at):
            tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a",
                    "bodies": {"jet": {"pos": [0.1 * k, 0, 0], "flash": 1.0 if k == flash_at else 0.0}}} for k in range(90)]
            return [d["t"] for d in checks.run(film, cut, tel)["defects"] if d["check"] == "pop"]
        self.assertTrue(any(abs(t - 40 / 30) < 0.05 for t in pops(None)), pops(None))
        self.assertEqual(pops(40), [])

    def test_a_hold_does_not_stop_the_checks_of_cuts_and_type(self):
        # the loop over holds named each one h, the name of the frame's height, so once a hold was
        # reported the cut checks divided by it and the type check multiplied by it, and the checks
        # stopped with a TypeError: any film of two shots, or with text, that held a frame
        from unittest import mock
        view = {"frames": 60, "info": {"fps": 30.0}, "cadence": [], "stalls": [{"t0": 0.5, "frames": 4}], "pops": [],
                "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": 30,
                "shots": [{"id": "a", "scene": "a.js", "duration": 1}, {"id": "b", "scene": "b.js", "duration": 1}]}
        caption = {"id": "cap", "text": "HOLD SHORT", "opacity": 1.0, "x": 0.2, "y": 0.3, "w": 0.3, "h": 0.05, "font_px": 4}
        tel = [{"t": k / 30, "t_shot": k % 30 / 30, "shot": "ab"[k // 30], "frame": k,
                "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}, **({"overlay": [caption]} if k >= 30 else {})} for k in range(60)]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(60)]):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        self.assertEqual(sorted((d["check"], d["shot"]) for d in rep["defects"] if d["check"] in ("stall", "type_size")),
                         [("stall", "a"), ("type_size", "b")])

    def test_a_fault_from_the_first_frame_after_a_cut_is_put_in_the_shot_after_it(self):
        # GPT review R13-F4: the checks gave each fault the shot its time falls in, and times are
        # rounded to the millisecond, so after a cut at frame 20 of a 60 fps film (0.3333 s) a
        # stutter from frame 20, given at 0.333, was put in the shot before the cut. So were a hold
        # from that frame, a line crossed on it and a purple frame. Each is placed by its frame
        from unittest import mock
        x = np.arange(160)
        grating = lambda period, off: np.tile(0.5 + 0.4 * np.sin(2 * np.pi * (x - off) / period), (160, 1))
        q = lambda fr: (np.round(np.array(fr) * 255) / 255).astype(np.float32)
        for cut_at in (20, 32):
            # the second shot steps at 30 fps; its first three frames hold the first shot's last
            # picture; the jet crosses the line on its first frame, and its first frame is purple
            steps = perception.cadence(q([grating(12, 0) if k < cut_at else grating(32, 2 * ((k - cut_at) // 2))
                                          for k in range(60)]), 60, cut_frames={cut_at})
            holds = perception.stalls(q([grating(12, 1.5 * min(k, cut_at - 1) if k < cut_at + 3 else 1.5 * k)
                                         for k in range(60)]), 60)
            view = {"frames": 60, "info": {"fps": 60.0}, "cadence": steps, "stalls": holds, "pops": [], "flicker": 0.0}
            rgb = np.zeros((60, 64, 64, 3), np.uint8)
            rgb[:, :, :] = (40, 40, 40)
            rgb[cut_at] = (150, 25, 230)
            master = os.path.join(self.dir, f"purple{cut_at}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "64x64", "-r", "60",
                            "-i", "-", "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", master],
                           input=rgb.tobytes(), check=True)
            film = {"title": "t", "format": "square", "fps": 60, "never": ["purple glow"],
                    "rules": [{"body": "jet", "point": "nose", "axis": "x", "limit": 1.0, "side": -1, "until": 1.0}],
                    "shots": [{"id": "a", "scene": "a.js", "duration": cut_at / 60},
                              {"id": "b", "scene": "b.js", "duration": (60 - cut_at) / 60}]}
            tl = filmlib.timeline(film)
            tel = [{"t": round(s["start_t"] + k / 60, 6), "t_shot": k / 60, "shot": s["id"], "frame": s["start_frame"] + k,
                    "bodies": {"jet": {"pos": [0.0 if s["id"] == "a" else 2.0, 0, 0]}}} for s in tl for k in range(s["frames"])]
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: view if path == "picture.mp4" else
                                   {**view, "cadence": [], "stalls": []}), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 60 for k in range(60)]):
                rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": master}, tel)
            placed = sorted((d["check"], d["shot"], d["t_shot"]) for d in rep["defects"]
                            if d["check"] in ("stutter", "stall", "barrier", "never"))
            self.assertEqual(placed, [("barrier", "b", 0.0), ("never", "b", 0.0), ("stall", "b", 0.0),
                                      ("stutter", "b", 0.0)], cut_at)

    def test_a_clearance_on_a_frame_holds_from_that_frame(self):
        # GPT review R14-F2: the film's telemetry gives each frame's time rounded to the
        # microsecond, so frame 20 of a 60 fps film is at 0.333333 s, before a clearance at 20/60,
        # and a jet crossing the line on that frame broke the rule. The rule is judged by frames
        from unittest import mock
        view = {"frames": 60, "info": {"fps": 60.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0}
        for until in (20 / 60, 0.3333333333):
            for cross, want in ((20, []), (19, [("a", 19)])):
                film = {"title": "t", "format": "square", "fps": 60,
                        "rules": [{"body": "jet", "point": "nose", "axis": "x", "limit": 1.0, "side": -1, "until": until}],
                        "shots": [{"id": "a", "scene": "a.js", "duration": 20 / 60}, {"id": "b", "scene": "b.js", "duration": 40 / 60}]}
                tel = [{"t": round(s["start_t"] + k / 60, 6), "t_shot": k / 60, "shot": s["id"], "frame": s["start_frame"] + k,
                        "bodies": {"jet": {"pos": [0.0 if s["start_frame"] + k < cross else 2.0, 0, 0]}}}
                       for s in filmlib.timeline(film) for k in range(s["frames"])]
                with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
                     mock.patch.object(checks.perception, "frame_times", lambda path: [k / 60 for k in range(60)]):
                    rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
                self.assertEqual([(d["shot"], d["frame"]) for d in rep["defects"] if d["check"] == "barrier"], want,
                                 (until, cross))

    def test_a_sound_due_just_before_a_cut_is_put_in_the_shot_before_it(self):
        # GPT review R14-F4: an event on frame 19 of a 60 fps film with dt 0.0164 sounds at
        # 0.333067 s, before the cut at 20/60, but the half millisecond allowed for times rounded
        # to the millisecond put it in the shot after the cut, at its start
        from unittest import mock
        view = {"frames": 60, "info": {"fps": 60.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": 60,
                "shots": [{"id": "a", "scene": "a.js", "duration": 20 / 60}, {"id": "b", "scene": "b.js", "duration": 40 / 60}]}
        events = {19: [{"id": "late", "sound": True, "dt": 0.0164}], 20: [{"id": "cut", "sound": True}],
                  30: [{"id": "mid", "sound": True, "dt": 0.004}]}
        tel = [{"t": round(s["start_t"] + k / 60, 6), "t_shot": k / 60, "shot": s["id"], "frame": s["start_frame"] + k,
                "bodies": {}, "events": events.get(s["start_frame"] + k, [])}
               for s in filmlib.timeline(film) for k in range(s["frames"])]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 60 for k in range(60)]), \
             mock.patch.object(checks, "has_audio", lambda path: False):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        self.assertEqual(sorted((d["shot"], d["t_shot"], d["message"]) for d in rep["defects"] if d["check"] == "av_sync"),
                         [("a", 0.333, "no sound for 'late': the film has no sound track"),
                          ("b", 0.0, "no sound for 'cut': the film has no sound track"),
                          ("b", 0.171, "no sound for 'mid': the film has no sound track")])

    def test_a_sound_is_placed_by_its_frames_without_slack(self):
        # GPT review R15-F3: a sound was placed by its time with a microsecond's slack, so one due
        # 0.75 us before the cut at frame 20 of 60 fps (frame 19, dt 1/60 - 0.75 us) was put in the
        # shot after it. A sound is placed by where it falls in frames; only a sum within a
        # billionth of a frame of the cut is on it. One due before the film is in its first shot
        from unittest import mock
        view = {"frames": 60, "info": {"fps": 60.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": 60,
                "shots": [{"id": "a", "scene": "a.js", "duration": 20 / 60}, {"id": "b", "scene": "b.js", "duration": 40 / 60}]}
        events = {0: [{"id": "early", "sound": True, "dt": -0.002}],
                  19: [{"id": "near", "sound": True, "dt": 1 / 60 - 0.75e-6}, {"id": "nearer", "sound": True, "dt": 1 / 60 - 1e-8},
                       {"id": "on", "sound": True, "dt": 1 / 60}],
                  21: [{"id": "back", "sound": True, "dt": -1 / 60}]}
        tel = [{"t": round(s["start_t"] + k / 60, 6), "t_shot": k / 60, "shot": s["id"], "frame": s["start_frame"] + k,
                "bodies": {}, "events": events.get(s["start_frame"] + k, [])}
               for s in filmlib.timeline(film) for k in range(s["frames"])]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 60 for k in range(60)]), \
             mock.patch.object(checks, "has_audio", lambda path: False):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        got = sorted((re.search(r"'(\w+)'", d["message"]).group(1), d["shot"], d["t_shot"])
                     for d in rep["defects"] if d["check"] == "av_sync")
        self.assertEqual(got, [("back", "b", 0.0), ("early", "a", 0.0), ("near", "a", 0.333), ("nearer", "a", 0.333),
                               ("on", "b", 0.0)])
        self.assertFalse(any("at_frame" in d for d in rep["defects"]))

    def test_a_sound_on_a_row_without_a_frame_is_placed_by_its_frames_too(self):
        # GPT review R16-F6: on a row that does not give its frame, a sound was still placed by its
        # time with a microsecond's slack, so the sound due 0.75 us before the cut at frame 20 of
        # 60 fps was put in the shot after it. The row's time, rounded to the microsecond, names
        # its frame; a time between frames is taken as it is
        from unittest import mock
        view = {"frames": 60, "info": {"fps": 60.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": 60,
                "shots": [{"id": "a", "scene": "a.js", "duration": 20 / 60}, {"id": "b", "scene": "b.js", "duration": 40 / 60}]}
        events = {19: [{"id": "near", "sound": True, "dt": 1 / 60 - 0.75e-6}, {"id": "on", "sound": True, "dt": 1 / 60}],
                  21: [{"id": "back", "sound": True, "dt": -1 / 60}], 0: [{"id": "early", "sound": True, "dt": -0.002}]}
        tel = [{"t": round(s["start_t"] + k / 60, 6), "t_shot": k / 60, "shot": s["id"],
                "bodies": {}, "events": events.get(s["start_frame"] + k, [])}
               for s in filmlib.timeline(film) for k in range(s["frames"])]
        # a row whose time is between frames: 0.3332 s, 0.13 ms before the cut, with no dt
        tel.insert(20, {"t": 0.3332, "t_shot": 0.3332, "shot": "a", "bodies": {}, "events": [{"id": "between", "sound": True}]})
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 60 for k in range(60)]), \
             mock.patch.object(checks, "has_audio", lambda path: False):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        got = sorted((re.search(r"'(\w+)'", d["message"]).group(1), d["shot"], d["t_shot"])
                     for d in rep["defects"] if d["check"] == "av_sync")
        self.assertEqual(got, [("back", "b", 0.0), ("between", "a", 0.333), ("early", "a", 0.0), ("near", "a", 0.333),
                               ("on", "b", 0.0)])
        self.assertFalse(any("at_frame" in d for d in rep["defects"]))

    def test_a_fault_of_a_shots_telemetry_is_timed_from_its_frame(self):
        # GPT review R15-F4: a fault of a shot's own telemetry kept its time in the shot, rounded
        # to the millisecond, and was added to the shot's start and rounded again: at 24 fps after
        # a one-frame shot, a camera below the ground on the second shot's second frame (frame 2,
        # 0.083 s) read 0.084. Found with it: a fault's end stayed in the shot's time
        from unittest import mock
        fps = 24
        view = {"frames": 49, "info": {"fps": float(fps)}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": fps,
                "shots": [{"id": "a", "scene": "a.js", "duration": 1 / fps}, {"id": "b", "scene": "b.js", "duration": 48 / fps}]}

        def cam(s, k):
            if s == "b" and k == 1:
                return {**CAM, "pos": [0.0, -1.0, 0.0]}
            if s == "b" and k >= 10:      # travels and turns together from frame 10 to 30 of the shot
                m = min(k, 30) - 10
                return {**CAM, "pos": [0.0, 1.5, -0.2 * m], "target": [0.5 * m, 1.5, -10.0 - 0.2 * m]}
            return CAM
        tel = [{"t": round(s["start_t"] + k / fps, 6), "t_shot": round(k / fps, 6), "shot": s["id"], "frame": s["start_frame"] + k,
                "bodies": {}, "camera": cam(s["id"], k)}
               for s in filmlib.timeline(film) for k in range(s["frames"])]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: view), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / fps for k in range(49)]), \
             mock.patch.object(checks, "has_audio", lambda path: False):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        got = {d["check"]: d for d in rep["defects"]}
        self.assertEqual((got["camera_ground"]["shot"], got["camera_ground"]["t"]), ("b", round(2 / fps, 3)))
        self.assertEqual((got["camera_compound"]["t"], got["camera_compound"]["t_end"]), (round(12 / fps, 3), round(31 / fps, 3)))
        self.assertFalse(any("frame_end" in d for d in rep["defects"]))

    def test_the_picture_checks_judge_the_master_as_graded(self):
        # the rendered picture is clean; the film's grade tints it purple and pumps its brightness
        fr = drift()
        picture = os.path.join(self.dir, "picture.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", picture],
                       input=(np.stack(fr) * 255).astype(np.uint8).tobytes(), check=True)
        master = os.path.join(self.dir, "master.mp4")
        cut._mux(picture, None, master, crf=1,     # a grade the spec refuses (it changes with t)
                 grade="colorchannelmixer=rr=0.6:gg=0.1:bb=1.0,eq=brightness='0.12*sin(2*PI*t*5)':eval=frame")
        film = {"title": "t", "format": "square", "fps": 30, "never": ["purple glow"],
                "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        found = {d["check"] for d in checks.run(film, {"tier": "draft", "picture": picture, "master": master}, tel)["defects"]}
        self.assertEqual(found, {"flicker", "never"})
        self.assertEqual(checks.run(film, {"tier": "draft", "picture": picture, "master": picture}, tel)["defects"], [])
        # a master that lost frames on the way out no longer lines up with the telemetry
        short = os.path.join(self.dir, "short.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-vf", "select='not(eq(n,40))',setpts=N/30/TB",
                        "-r", "30", "-pix_fmt", "yuv420p", short], check=True)
        lost = [d for d in checks.run(film, {"tier": "draft", "picture": picture, "master": short}, tel)["defects"]
                if d["check"] == "frames"]
        self.assertEqual([d["message"] for d in lost], ["the master has 89 frames at 30 fps; the film has 90 at 30 fps"])

    def encode(self, fr, name):
        path = os.path.join(self.dir, name)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", path],
                       input=(np.stack(fr) * 255).astype(np.uint8).tobytes(), check=True)
        return path

    def test_a_grade_that_holds_frames_is_found_under_the_grain(self):
        # fps=15,fps=30 keeps 90 frames at 30 fps but shows each picture twice; the final tier's
        # grain changes every pixel of the master and would hide the holds there
        picture = self.encode(drift(), "picture.mp4")
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        found = {}
        for name, grade in (("clean", ""), ("held", "fps=15,fps=30")):
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": grade, "grain": 30},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
            master, view = os.path.join(self.dir, f"{name}.mp4"), os.path.join(self.dir, f"{name}.graded.mkv")
            tag = cut._mux(picture, None, master, crf=1, grade=grade, grain=30, view=view)   # fps: refused by the spec
            rep = checks.run(film, {"tier": "final", "picture": picture, "master": master, "graded_view": view, "mux": tag}, tel)
            found[name] = [d for d in rep["defects"] if d["check"] == "stutter"]
        self.assertEqual(found["clean"], [])
        self.assertTrue(found["held"], "a grade that halves the frame rate should read as stutter")
        self.assertTrue(all(abs(float(d["message"].split("about ")[1].split(" fps")[0]) - 15) <= 2 for d in found["held"]),
                        found["held"])

    def test_a_grade_that_dithers_cannot_hide_a_frozen_render(self):
        # GPT review R4-F3: vignette dithers by default, so a frozen render changes a little on
        # every frame once graded, and the stall check, run on the graded picture only, saw none
        fr = drift(60)
        fr[30:] = fr[29]                                     # the render freezes at 1 s
        picture = self.encode(fr, "frozen.mp4")
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(60)]
        for grade in ("", "vignette"):
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": grade},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
            master = os.path.join(self.dir, f"master-{grade or 'clean'}.mp4")
            view = os.path.join(self.dir, f"master-{grade or 'clean'}.graded.mkv")
            tag = cut._mux(picture, None, master, crf=1, grade=grade, view=view)   # a dithered vignette: refused by the spec
            rep = checks.run(film, {"tier": "draft", "picture": picture, "master": master, "graded_view": view, "mux": tag}, tel)
            stalls = [d for d in rep["defects"] if d["check"] == "stall"]
            self.assertEqual(len(stalls), 1, (grade, rep["defects"]))
            self.assertAlmostEqual(stalls[0]["t"], 1.0, delta=0.1)

    def test_a_fault_seen_in_two_views_is_reported_at_its_worst(self):
        # GPT review R5-F5: a fault the renders and the graded view both show was reported once,
        # as the renders show it, so one stuttering tile hid eight once graded, and a short hold
        # hid a longer one
        from unittest import mock
        def view(cadence, stalls):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": cadence, "stalls": stalls, "pops": [], "flicker": 0.0}
        views = {"picture.mp4": view([{"t0": 1.0, "t1": 2.0, "tiles": 1, "effective_fps": 24.0}], [{"t0": 1.2, "frames": 6}]),
                 "graded.mkv": view([{"t0": 1.0, "t1": 2.0, "tiles": 8, "effective_fps": 15.0}], [{"t0": 1.0, "frames": 30}]),
                 "master.mp4": view([], [])}
        film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": "eq=contrast=1.1", "grain": 30},
                "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
             mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
            rep = checks.run(film, {"tier": "final", "picture": "picture.mp4", "master": "master.mp4",
                                    "graded_view": "graded.mkv", "mux": "one mux"}, tel)
        stutter = [d for d in rep["defects"] if d["check"] == "stutter"]
        stall = [d for d in rep["defects"] if d["check"] == "stall"]
        self.assertEqual([(d["severity"], d["message"]) for d in stutter],
                         [(2, "8 picture tiles update at about 15 fps in a 30 fps film once graded")])
        self.assertEqual([(d["t"], d["message"]) for d in stall],
                         [(1.0, "picture holds 30 frames while the scene moves once graded")])
        # the other way round, the renders' worse fault is the one reported, with no note
        views["picture.mp4"], views["graded.mkv"] = views["graded.mkv"], views["picture.mp4"]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
             mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
            rep = checks.run(film, {"tier": "final", "picture": "picture.mp4", "master": "master.mp4",
                                    "graded_view": "graded.mkv", "mux": "one mux"}, tel)
        self.assertEqual([d["message"] for d in rep["defects"] if d["check"] in ("stutter", "stall")],
                         ["picture holds 30 frames while the scene moves",
                          "8 picture tiles update at about 15 fps in a 30 fps film"])

    def test_an_unsure_hold_is_looked_for_in_every_view_watched_for_holds(self):
        # GPT review R24-F6: a close-up whose camera travels, rendered right and then graded with
        # lut=y=128:u=128:v=128 (a grade the spec allows) to one grey: the graded picture held,
        # but unsure holds were looked for in the renders only, so none was reported
        from unittest import mock
        self.assertIsNone(filmlib.grade_problem("lut=y=128:u=128:v=128"))
        grey = np.full((3, 64, 64), 128 / 255, dtype=np.float32)
        watched = perception.watch_frames(grey, 30, unsure=[False, True, True])
        self.assertEqual(watched["unsure_stalls"], [{"t0": 0.033, "f0": 1, "frames": 2}])
        def view(unsure):
            return {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0,
                    "unsure_stalls": unsure}
        film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": "lut=y=128:u=128:v=128"},
                "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k,
                "camera": {"pos": [0.001 * k, 1.5, 0], "target": [0.001 * k, 1.5, -1], "fov": 40, "near": 0.1, "far": 0.6}}
               for k in range(30)]
        given = {}
        for views, want in (({"picture.mp4": view([]), "graded.mkv": view([{"t0": 0.4, "f0": 12, "frames": 3}]),
                              "master.mp4": view([{"t0": 0.4, "f0": 12, "frames": 2}])},
                             # every view that holds is named, the master too (GPT's review R26-F6)
                             ["picture holds 3 frames once graded and in the master while the camera travels"]),
                            ({"picture.mp4": view([]), "graded.mkv": view([]), "master.mp4": view([{"t0": 0.5, "f0": 15, "frames": 2}])},
                             ["picture holds 2 frames in the master while the camera travels"])):
            def watch(path, **kw):
                given[path] = kw.get("unsure")
                return views[path]
            with mock.patch.object(checks.perception, "watch", watch), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": "final", "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            stall = [d for d in rep["defects"] if d["check"] == "stall"]
            self.assertEqual([d["severity"] for d in stall], [1])
            self.assertTrue(stall[0]["message"].startswith(want[0]), stall[0]["message"])
            self.assertEqual(sorted(p for p, u in given.items() if u and any(u)), ["graded.mkv", "master.mp4", "picture.mp4"])

    def test_a_sure_hold_takes_away_only_the_frames_it_covers(self):
        # GPT review R25-F5: a sure hold of four frames inside an unsure one of seven took the
        # whole unsure hold away, frames outside it too
        from unittest import mock
        def view(stalls, unsure):
            return {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": stalls, "pops": [], "flicker": 0.0,
                    "unsure_stalls": unsure}
        views = {"picture.mp4": view([{"t0": round(5 / 30, 3), "f0": 5, "frames": 4}], [{"t0": round(2 / 30, 3), "f0": 2, "frames": 9}]),
                 "master.mp4": view([], [])}
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k,
                "camera": {"pos": [0.001 * k, 1.5, 0], "target": [0.001 * k, 1.5, -1], "fov": 40}} for k in range(30)]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        stall = sorted((d["severity"], d["frame"], d["message"].split(" while")[0]) for d in rep["defects"] if d["check"] == "stall")
        self.assertEqual(stall, [(1, 2, "picture holds 3 frames"), (1, 9, "picture holds 2 frames"), (3, 5, "picture holds 4 frames")])

    def test_unsure_holds_keep_every_frame_and_view_they_merge(self):
        # GPT review R26-F6: merged unsure holds took the longest one's count from the earliest
        # frame, so frames were lost, and named only its view
        from unittest import mock
        def view(stalls, unsure):
            return {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": stalls, "pops": [], "flicker": 0.0,
                    "unsure_stalls": unsure}
        def run(views):
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": "hue=s=2"},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
            tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k,
                    "camera": {"pos": [0.001 * k, 1.5, 0], "target": [0.001 * k, 1.5, -1], "fov": 40}} for k in range(30)]
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            return sorted((d["severity"], d["frame"], d["message"].split(" while")[0]) for d in rep["defects"] if d["check"] == "stall")
        f = lambda f0, n: {"t0": round(f0 / 30, 3), "f0": f0, "frames": n}
        # a sure hold of frames 1 to 4 in the renders; unsure ones of 2 to 6 there and 4 to 10 graded
        self.assertEqual(run({"picture.mp4": view([f(1, 4)], [f(2, 5)]), "graded.mkv": view([], [f(4, 7)]),
                              "master.mp4": view([], [])}),
                         [(1, 5, "picture holds 6 frames in the renders and once graded"), (3, 1, "picture holds 4 frames")])
        # sure holds that overlap are counted from the first frame to the last of them
        stall = run({"picture.mp4": view([f(1, 4)], []), "graded.mkv": view([f(3, 7)], []), "master.mp4": view([], [])})
        self.assertEqual(stall, [(3, 1, "picture holds 9 frames")])     # once graded, the longest one's view

    def test_a_hold_ends_where_its_last_frame_does(self):
        # GPT review R27-F5: a hold of frames 1 to 4 at 30 fps ended at 0.166 s, its frame count
        # added to its start already rounded to 0.033
        from unittest import mock
        view = {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": [{"t0": 0.033, "f0": 1, "frames": 4}],
                "pops": [], "flicker": 0.0, "unsure_stalls": []}
        none = {**view, "stalls": []}
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k, "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}}
               for k in range(30)]
        views = {"picture.mp4": view, "master.mp4": none}
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        stall = [(d["frame"], d["t"], d["t_end"]) for d in rep["defects"] if d["check"] == "stall"]
        self.assertEqual(stall, [(1, 0.033, 0.167)])

    def test_holds_side_by_side_are_two(self):
        # GPT review R28-F3: the renders holding frames 1 to 3 and the master 4 to 7 were merged
        # into one hold of seven frames: the master's start, rounded to 0.133, came before the
        # renders' end, 4/30 s
        from unittest import mock
        def view(stalls):
            return {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": stalls, "pops": [], "flicker": 0.0,
                    "unsure_stalls": []}
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k, "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}}
               for k in range(30)]
        views = {"picture.mp4": view([{"t0": 0.033, "f0": 1, "frames": 3}]), "master.mp4": view([{"t0": 0.133, "f0": 4, "frames": 4}])}
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        stall = [(d["frame"], d["t_end"], d["message"].split(" while")[0]) for d in rep["defects"] if d["check"] == "stall"]
        self.assertEqual(stall, [(1, 0.133, "picture holds 3 frames"), (4, 0.267, "picture holds 4 frames")])

    def test_unsure_holds_side_by_side_are_two(self):
        # The break test of 0e91881: the renders' unsure hold of frames 1 to 3 and the master's of
        # 4 to 7 were pooled frame by frame into one of seven, as sure holds were before R28-F3
        from unittest import mock
        def view(unsure):
            return {"frames": 30, "info": {"fps": 30.0}, "cadence": [], "stalls": [], "pops": [], "flicker": 0.0,
                    "unsure_stalls": unsure}
        views = {"picture.mp4": view([{"t0": 0.033, "f0": 1, "frames": 3}]), "master.mp4": view([{"t0": 0.133, "f0": 4, "frames": 4}])}
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "frame": k,
                "camera": {"pos": [0.001 * k, 1.5, 0], "target": [0.001 * k, 1.5, -1], "fov": 40}} for k in range(30)]
        with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
             mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(30)]):
            rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
        stall = [(d["frame"], d["t_end"], d["message"].split(" while")[0]) for d in rep["defects"] if d["check"] == "stall"]
        self.assertEqual(stall, [(1, 0.133, "picture holds 3 frames"), (4, 0.267, "picture holds 4 frames in the master")])

    def test_stepping_once_graded_by_an_allowed_grade_is_not_called_held_frames(self):
        # The breaker's review of the per-plane cadence: a grade the film spec allows keeps every
        # frame, but more saturation makes the 8-bit steps of a slow colour change bigger, and the
        # graded view of the film's preview stepped in up to 10 tiles under hue=s=2; the report
        # told the maker the grade holds frames. Only a grade the spec refuses can
        from unittest import mock
        def view(cadence):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": cadence, "stalls": [], "pops": [], "flicker": 0.0}
        views = {"picture.mp4": view([]), "master.mp4": view([]),
                 "graded.mkv": view([{"t0": 0.0, "t1": 1.0, "tiles": 6, "effective_fps": 17.0}])}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        fixes = {}
        for grade in ("hue=s=2", "eq=saturation=1.3", "fps=15", "eq=brightness=0.1*sin(t)"):
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": grade},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": "preview", "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            stutter = [d for d in rep["defects"] if d["check"] == "stutter"]
            self.assertEqual([d["message"] for d in stutter],
                             ["6 picture tiles update at about 17 fps in a 30 fps film once graded"], grade)
            fixes[grade] = stutter[0]["fix"]
        # nor is the cause said to be the grade's alone: a contrast can show frames the renders hold
        # too faintly to find there (the breaker's review of 5a1696c: a faint texture held every
        # fifth frame stepped only once graded, with only "grade less strongly" for advice)
        for grade in ("hue=s=2", "eq=saturation=1.3"):
            # and a weaker grade lessens both causes, so it cannot tell them apart (the breaker's review
            # of d3ed501: a texture held every fifth frame stepped graded in 64 tiles under a one-stop
            # colorlevels brightening and in none under a third of a stop, and the clean film's
            # preview stepped under weaker saturation grades too): the renders are to be checked first
            self.assertEqual(fixes[grade], "the grade holds no frames: it makes bigger (more saturation or contrast) the "
                             "8-bit steps of a slow change of colour or brightness, or shows frames the renders hold too "
                             "faintly to find without it, and a weaker grade lessens both: check that the renders animate "
                             "from the frame clock here, then grade less strongly (or confirm at draft)")
        self.assertEqual(fixes["fps=15"], "the grade holds frames: use only filters that keep every frame")
        # a grade refused for an expression of time holds no frames (GPT's review R10-F4)
        self.assertEqual(fixes["eq=brightness=0.1*sin(t)"],
                         "the grade holds no frames, but may not do the same to every frame (eq's brightness uses 't'), "
                         "which can read as stepping or as held: grade the same way on every frame")

    def test_stepping_in_the_renders_keeps_its_advice_when_a_grade_shows_it_more(self):
        # The breaker's review of the fix above: when the renders stepped too, the fault was
        # reported as the graded view showed it, the worse, with the advice for a grade alone, so
        # "it holds no frames: grade less strongly" stood where the renders held frames
        from unittest import mock
        def view(cadence):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": cadence, "stalls": [], "pops": [], "flicker": 0.0}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        def stutter(grade, picture, tier="draft"):
            views = {"picture.mp4": view(picture), "master.mp4": view([]),
                     "graded.mkv": view([{"t0": 0.0, "t1": 1.0, "tiles": 112, "effective_fps": 24.0}])}
            film = {"title": "t", "format": "short", "fps": 30, "finish": {"grade": grade},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": tier, "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            found = [d for d in rep["defects"] if d["check"] == "stutter" and d["t"] < 1.0]
            self.assertEqual([d["message"] for d in found],
                             ["112 picture tiles update at about 24 fps in a 30 fps film once graded"], (grade, picture))
            return found[0]["fix"]
        renders = [{"t0": 0.0, "t1": 1.0, "tiles": 56, "effective_fps": 24.0}]
        advice = "animate from the frame clock; do not quantize time or reuse stale poses"
        # then the grade's part. The breaker's reviews found each half of it wrong alone: "the grade
        # shows it in more of the picture" was untrue where the renders stepped in one tile and the
        # grade's own colour steps in four more, and "the grade makes the 8-bit steps bigger" was
        # untrue where a contrast showed more of the renders' own held frames
        # and the report says how much of the picture the renders step in, which "112 picture tiles
        # ... once graded" does not
        self.assertEqual(stutter("colorlevels=rimax=0.5:gimax=0.5:bimax=0.5", renders),
                         advice + "; the renders step here too, in 56 tiles: fix them first. The grade holds no frames: it "
                         "shows their stepping in more of the picture, or makes 8-bit steps of its own; if stepping stays "
                         "once the renders are fixed, grade less strongly")
        self.assertIn("; the renders step here too, in 1 tile: fix them first.",
                      stutter("hue=s=10", [{"t0": 0.0, "t1": 1.0, "tiles": 1, "effective_fps": 24.0}]))
        # at preview, "confirm at draft" is said once, in the renders' advice
        at_preview = stutter("colorlevels=rimax=0.5:gimax=0.5:bimax=0.5", renders, "preview")
        self.assertEqual(at_preview.count("confirm at draft"), 1, at_preview)
        self.assertEqual(stutter("fps=15", renders),
                         advice + "; the renders step here too, in 56 tiles, and the grade holds frames: use only filters "
                         "that keep every frame")
        # stepping in the renders elsewhere in the film does not change this fault's advice
        elsewhere = [{"t0": 2.0, "t1": 3.0, "tiles": 1, "effective_fps": 24.0}]
        self.assertTrue(stutter("colorlevels=rimax=0.5:gimax=0.5:bimax=0.5", elsewhere).startswith(
            "the grade holds no frames: it makes bigger"))
        self.assertNotIn("the renders step here too", stutter("colorlevels=rimax=0.5:gimax=0.5:bimax=0.5", elsewhere))

    def test_a_stall_once_graded_by_an_allowed_grade_is_not_called_held_frames(self):
        # The breaker's review of d3ed501: a grade the spec allows that flattens the picture
        # (lut=y=128,hue=s=3 over a scene that moves only in brightness) left it reading as held
        # for 59 frames, and the report said "the grade holds frames", which such a grade cannot
        # do. And where the renders held too, as for stutter before ad89b67, their hold was
        # reported as the graded view showed it, with the grade's advice alone
        from unittest import mock
        def view(stalls):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": [], "stalls": stalls, "pops": [], "flicker": 0.0}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        def stalls(grade, picture):
            views = {"picture.mp4": view(picture), "master.mp4": view([]), "graded.mkv": view([{"t0": 1.0, "frames": 30}])}
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": grade, "grain": 30},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": "final", "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            return [d for d in rep["defects"] if d["check"] == "stall"]
        def stall(grade, picture):
            found = [d for d in stalls(grade, picture) if d["t"] < 2.0]
            self.assertEqual([d["message"] for d in found], ["picture holds 30 frames while the scene moves once graded"],
                             (grade, picture))
            return found[0]["fix"]
        advice = "render each frame after the scene update; check frame capture"
        # The next review: format=gray and hue=s=0, which the spec allows, hold a coloured square
        # moving over grey of its brightness for 59 frames once graded, and have no lut, no curve
        # and nothing to make less strong. Every way such a grade takes the motion away is named
        # The review after that: colortemperature=temperature=5000 does neither, yet holds a faint
        # texture (0.018 of full scale) for 59 frames once graded: it lessens the change about a
        # fifth, and the renders' motion was close to what reads as held. So the renders' faint
        # motion is named beside the grade, and making what moves change more comes first
        for allowed_grade in ("lut=y=128,hue=s=3", "format=gray", "hue=s=0", "colortemperature=temperature=5000"):
            self.assertEqual(stall(allowed_grade, []),
                             "the grade holds no frames, but takes away the change the motion makes (a lut or a curve that "
                             "maps the picture to one level, or taking the colour away where only the colour moves), or "
                             "lessens motion that is faint in the renders until it reads as held: grade so that what moves "
                             "still changes, or, where the grade leaves the motion near as it is, make what moves change more")
        self.assertEqual(stall("fps=15,fps=30", []), "the grade holds frames: use only filters that keep every frame")
        renders = [{"t0": 1.2, "frames": 6}]
        self.assertEqual(stall("lut=y=128,hue=s=3", renders),
                         advice + "; the renders hold here too, for 6 frames: fix them first. The grade holds no frames, "
                         "but it takes away or lessens the change around their hold; if a hold stays once the renders are "
                         "fixed, grade so that what moves still changes, or, where the grade leaves the motion near as it "
                         "is, make what moves change more")
        self.assertEqual(stall("fps=15,fps=30", renders),
                         advice + "; the renders hold here too, for 6 frames, and the grade holds frames: use only filters "
                         "that keep every frame")
        # a hold of the renders at another time does not change this one's advice, and is reported
        # apart, as the renders' own
        self.assertTrue(stall("lut=y=128,hue=s=3", [{"t0": 2.5, "frames": 6}]).startswith("the grade holds no frames"))
        self.assertEqual([(d["t"], d["message"], d["fix"]) for d in stalls("lut=y=128,hue=s=3", [{"t0": 2.5, "frames": 6}])
                          if d["t"] >= 2.0], [(2.5, "picture holds 6 frames while the scene moves", advice)])

    def test_a_refused_grade_is_said_to_hold_frames_only_where_it_has_a_filter_that_does(self):
        # GPT's review R10-F4: a master made another way under hflip,lut=y=128 held 59 frames once
        # graded, and the report said "the grade holds frames: use only filters that keep every
        # frame". hflip moves no frame in time, and a lut that maps the picture to one level takes
        # the change away; of a filter the cut does not know it cannot tell which, and says so. A
        # grade with a filter that changes frames in time is still said to hold them, and one
        # refused only for not doing the same to every frame is said to hold none
        from unittest import mock
        def view(stalls=(), cadence=()):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": list(cadence), "stalls": list(stalls), "pops": [],
                    "flicker": 0.0}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        def fixes(grade, graded, master=()):
            views = {"picture.mp4": view(), "master.mp4": view(master), "graded.mkv": graded}
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": grade},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            return [(d["message"], d["fix"]) for d in rep["defects"] if d["check"] in ("stall", "stutter")]
        held = view(stalls=[{"t0": 0.5, "frames": 59}])
        stepped = view(cadence=[{"t0": 0.0, "t1": 1.0, "tiles": 6, "effective_fps": 17.0}])
        hold, step = ("picture holds 59 frames while the scene moves once graded",
                      "6 picture tiles update at about 17 fps in a 30 fps film once graded")
        cannot = ("the cut cannot tell what the grade does to the frames ({}): it may hold them, step a slow change or "
                  "take away the change the motion makes; grade only with the filters a grade may use")
        hflip = cannot.format("hflip is not among the filters a grade may use")
        self.assertEqual(fixes("hflip,lut=y=128", held), [(hold, hflip)])
        self.assertEqual(fixes("hflip,lut=y=128", stepped), [(step, hflip)])
        # nor can it tell of a grade it cannot read
        self.assertEqual(fixes("lut=y='128", held), [(hold, cannot.format("it has a quote that is not closed"))])
        holds = "the grade holds frames: use only filters that keep every frame"
        for grade in ("fps=15", "hflip,fps=15", "reverse", "tmix"):
            self.assertEqual(fixes(grade, held), [(hold, holds)], grade)
            self.assertEqual(fixes(grade, stepped), [(step, holds)], grade)
        varies = ("the grade holds no frames, but may not do the same to every frame (eq has enable=), which can read "
                  "as stepping or as held: grade the same way on every frame")
        self.assertEqual(fixes("eq=contrast=0:enable=gt(t\\,1)", held), [(hold, varies)])
        # and the graded view's own hold, named before the master's longer one, the same way
        drops = ("the master's encode drops the motion here, too faint to keep as the renders make it or as the grade "
                 "leaves it: grade so that what moves still changes, or, where the grade leaves the motion near as it is, "
                 "make what moves change more")
        own, master = view(stalls=[{"t0": 1.0, "frames": 30}]), [{"t0": 1.0, "frames": 31}]
        in_master = "picture holds 31 frames while the scene moves in the master"
        self.assertEqual(fixes("hflip,lut=y=128", own, master),
                         [(in_master, "the graded view holds 30 frames here, and " + hflip +
                           "; if the master still holds once it uses only the filters a grade may use, " + drops)])
        self.assertEqual(fixes("eq=contrast=0:enable=gt(t\\,1)", own, master),
                         [(in_master, "the graded view holds 30 frames here; " + varies +
                           "; if the master still holds once it does the same to every frame, " + drops)])
        self.assertEqual(fixes("fps=15,fps=30", own, master),
                         [(in_master, "the grade holds 30 frames here: use only filters that keep every frame; if the "
                           "master still holds once it keeps every frame, " + drops)])

    def test_a_certain_stutter_is_not_downgraded_by_an_uncertain_one_in_another_view(self):
        # GPT review R11-F1: the views' stutters in the same second were merged by their tiles, the
        # uncertain ones too, and the severity was then read from the winner's certain tiles: 8
        # certain tiles in the renders lost to 64 uncertain ones once graded, and a major stutter
        # was reported as minor, as maybe nothing to fix
        from unittest import mock
        def view(cadence):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": cadence, "stalls": [], "pops": [], "flicker": 0.0}
        film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": "eq=contrast=1.1", "grain": 30},
                "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        certain = [{"t0": 1.0, "t1": 2.0, "tiles": 8, "effective_fps": 15.0, "uncertain": 0}]
        unsure = [{"t0": 1.0, "t1": 2.0, "tiles": 64, "effective_fps": 20.0, "uncertain": 64}]
        for picture, graded, want in (
                (certain, unsure, [(2, "8 picture tiles update at about 15 fps in a 30 fps film")]),
                (unsure, certain, [(2, "8 picture tiles update at about 15 fps in a 30 fps film once graded")])):
            views = {"picture.mp4": view(picture), "graded.mkv": view(graded), "master.mp4": view([])}
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, {"tier": "final", "picture": "picture.mp4", "master": "master.mp4",
                                        "graded_view": "graded.mkv", "mux": "one mux"}, tel)
            stutter = [d for d in rep["defects"] if d["check"] == "stutter"]
            self.assertEqual([(d["severity"], d["message"]) for d in stutter], want)
            self.assertFalse(stutter[0]["fix"].startswith("if nothing moves here"), stutter[0]["fix"])

    def test_stepping_that_may_be_a_change_of_tone_is_said_so_and_is_not_major(self):
        # GPT review R10-F2: a smooth fade was reported as major stutter. Tiles whose stepping
        # keeps the order of their pixels may be a change of tone the encode steps; they are said
        # to be uncertain and do not make the fault major
        from unittest import mock
        def view(cadence):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": cadence, "stalls": [], "pops": [], "flicker": 0.0}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
        advice = "animate from the frame clock; do not quantize time or reuse stale poses"
        maybe = "if nothing moves here, the encode steps a change of tone and nothing needs fixing; otherwise " + advice
        for unsure, severity, said, fix in (
                (0, 2, "", advice),
                (2, 2, " (2 of them may be a change of tone over a still picture, which the encode steps, and not motion)", maybe),
                (3, 1, " (3 of them may be a change of tone over a still picture, which the encode steps, and not motion)", maybe),
                (6, 1, " (it may be a change of tone over a still picture, a curve, a gamma or a light ramping, which the "
                       "encode steps, and not motion: a smooth texture moving keeps its order too)", maybe)):
            views = {"picture.mp4": view([{"t0": 0.0, "t1": 1.0, "tiles": 6, "effective_fps": 15.0, "uncertain": unsure}]),
                     "master.mp4": view([])}
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]):
                rep = checks.run(film, {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}, tel)
            found = [d for d in rep["defects"] if d["check"] == "stutter"]
            self.assertEqual([(d["severity"], d["message"], d["fix"]) for d in found],
                             [(severity, "6 picture tiles update at about 15 fps in a 30 fps film" + said, fix)], unsure)

    def test_a_hold_only_in_the_master_is_not_sent_to_cut_again_for_ever(self):
        # The breaker's review of 7b23d59: at draft (no grain, so the master is watched for holds),
        # eq=contrast=0.015, which the spec allows, left the lossless graded view moving and the
        # master, encoded again from it, held for 59 frames; the report said "the master holds
        # frames its renders and grade do not: cut again", and each cut made the same master. With
        # no grade, a texture 0.018 of full scale from dark to light moved in the renders and held
        # in the master for 2 and 13 frames. Cutting again stays the advice only where the master
        # may have been made wrong (no grade, so no tag ties it to its renders). The next review:
        # the same texture under eq=saturation=1.2, which leaves its motion alone, moved in the
        # graded view and held 15 frames in the master, and the advice put it down to the grade
        # alone. The renders' faint motion is named beside it. And regrading comes first, the next
        # review found: it is the cheap step, and under lut=y=128 a texture eleven times stronger
        # still held for 59 frames, so more motion would not have helped
        from unittest import mock
        def view(stalls):
            return {"frames": 90, "info": {"fps": 30.0}, "cadence": [], "stalls": stalls, "pops": [], "flicker": 0.0}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        def stall(grade, graded, master, picture=()):
            views = {"picture.mp4": view(list(picture)), "master.mp4": view(master), "graded.mkv": view(graded)}
            film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": grade, "grain": 30} if grade else {},
                    "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
            c = {"tier": "draft", "picture": "picture.mp4", "master": "master.mp4"}
            if grade:
                c.update(graded_view="graded.mkv", mux="one mux")
            with mock.patch.object(checks.perception, "watch", lambda path, **kw: views[path]), \
                 mock.patch.object(checks.perception, "frame_times", lambda path: [k / 30 for k in range(90)]), \
                 mock.patch.object(checks.perception, "mux_id", lambda path: "one mux"):
                rep = checks.run(film, c, tel)
            found = [d for d in rep["defects"] if d["check"] == "stall"]
            self.assertEqual([d["message"] for d in found],
                             [f"picture holds {master[0]['frames']} frames while the scene moves in the master"], grade)
            return found[0]["fix"]
        drops = ("the master's encode drops the motion here, too faint to keep as the renders make it or as the grade "
                 "leaves it: grade so that what moves still changes, or, where the grade leaves the motion near as it is, "
                 "make what moves change more")
        self.assertEqual(stall("eq=contrast=0.015", [], [{"t0": 0.033, "frames": 59}]), "the grade holds no frames, but " + drops)
        self.assertEqual(stall("eq=saturation=1.2", [], [{"t0": 1.5, "frames": 15}]), "the grade holds no frames, but " + drops)
        # held a frame longer in the master than in the graded view
        self.assertEqual(stall("eq=contrast=0.015", [{"t0": 1.0, "frames": 30}], [{"t0": 1.0, "frames": 31}]),
                         "the grade holds no frames, but " + drops)
        self.assertEqual(stall("fps=15,fps=30", [], [{"t0": 1.0, "frames": 30}]), drops)
        # The review after that: a grade the spec refuses held 4 frames of its own in the graded view
        # (a master made another way), the master held 9 around them, and the report gave only the
        # master's encode. The grade's own hold is named first
        refused_own = ("the grade holds 30 frames here: use only filters that keep every frame; if the master still "
                       "holds once it keeps every frame, ")
        self.assertEqual(stall("fps=15,fps=30", [{"t0": 1.0, "frames": 30}], [{"t0": 1.0, "frames": 31}]), refused_own + drops)
        self.assertEqual(stall("fps=15,fps=30", [{"t0": 1.0, "frames": 30}], [{"t0": 1.0, "frames": 31}], [{"t0": 1.2, "frames": 6}]),
                         "render each frame after the scene update; check frame capture; the renders hold here too, for 6 "
                         "frames: fix them first; the grade holds 30 frames here: use only filters that keep every frame; if "
                         "the master still holds once both are fixed, " + drops)
        self.assertEqual(stall("", [], [{"t0": 1.0, "frames": 30}]),
                         "the master holds frames its renders do not: cut again, and if it still does, the motion here is "
                         "too faint for the master's encode to keep: make what moves change more")
        # The same review: where the renders hold inside the master's hold, 3e0a3c9 gave their advice
        # and then said that the renders do not hold, and spoke of a grade the film did not have.
        # Theirs comes first, then the master's part, for after they are fixed
        renders, advice = [{"t0": 1.2, "frames": 6}], "render each frame after the scene update; check frame capture"
        self.assertEqual(stall("", [], [{"t0": 1.0, "frames": 30}], renders),
                         advice + "; the renders hold here too, for 6 frames: fix them first; if the master still holds "
                         "once they are fixed, cut again, and if it still does, the motion here is too faint for the "
                         "master's encode to keep: make what moves change more")
        self.assertEqual(stall("eq=contrast=0.015", [{"t0": 1.0, "frames": 30}], [{"t0": 1.0, "frames": 31}], renders),
                         advice + "; the renders hold here too, for 6 frames: fix them first; if the master still holds "
                         "once they are fixed, " + drops)

    def test_the_checks_time_the_grade_the_master_was_made_with(self):
        # GPT review R5-F3: the checks ran the grade again on the renders, so a grade that reads a
        # file (lut3d) could read another file than the master's: a LUT that turned every pixel
        # grey froze the master, and was swapped for an identity LUT before the checks ran
        picture = self.encode(drift(60), "moving.mp4")
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(60)]
        lut = os.path.join(self.dir, "look.cube")
        def write_lut(fn):
            n = 2
            rows = [fn(r / (n - 1), g / (n - 1), b / (n - 1)) for b in range(n) for g in range(n) for r in range(n)]
            with open(lut, "w") as f:
                f.write(f"LUT_3D_SIZE {n}\n" + "".join(f"{r:.6f} {g:.6f} {b:.6f}\n" for r, g, b in rows))
        film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": f"lut3d=file={lut}"},
                "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
        for tier in ("draft", "final"):
            write_lut(lambda r, g, b: (0.5, 0.5, 0.5))      # the master is made through a grey LUT
            master = os.path.join(self.dir, f"{tier}.mp4")
            view = os.path.join(self.dir, f"{tier}.graded.mkv")
            tag = cut.mux(picture, None, master, crf=1, grade=film["finish"]["grade"], grain=30 if tier == "final" else 0,
                          view=view)
            write_lut(lambda r, g, b: (r, g, b))           # and the LUT is changed before the checks
            rep = checks.run({**film, "finish": {**film["finish"], "grain": 30}},
                             {"tier": tier, "picture": picture, "master": master, "graded_view": view, "mux": tag}, tel)
            stalls = [d for d in rep["defects"] if d["check"] == "stall"]
            self.assertTrue(stalls, (tier, rep["defects"]))
            self.assertTrue(all(d["message"].endswith(" once graded") for d in stalls), stalls)
        with self.assertRaises(ValueError):    # a graded cut is checked only with the view made with it
            checks.run(film, {"tier": "draft", "picture": picture, "master": master}, tel)
        # and a master without grain is watched for stalls itself: here it froze on its way out
        fr = drift(60)
        fr[30:] = fr[29]
        frozen = self.encode(fr, "frozen-master.mp4")
        plain = {**film, "finish": {}}
        stalls = [d for d in checks.run(plain, {"tier": "draft", "picture": picture, "master": frozen}, tel)["defects"]
                  if d["check"] == "stall"]
        self.assertEqual([d["message"] for d in stalls], ["picture holds 30 frames while the scene moves in the master"])

    def test_a_grade_that_freezes_the_picture_under_vignettes_dither_is_a_stall(self):
        # GPT review R6-F1: lut=y=128:u=128:v=128 turns every frame the same grey, and vignette then
        # dithers it, so every frame of the graded view differed from the last by a level here and
        # there and none read as held; with grain the master is not watched for stalls at all
        rng = np.random.default_rng(1)
        base = rng.random((960, 700))
        k = np.ones(9) / 9
        for ax in (0, 1):
            base = np.apply_along_axis(lambda r: np.convolve(r, k, mode="same"), ax, base)
        base = (base - base.min()) / (base.max() - base.min())
        picture = os.path.join(self.dir, "texture.mp4")       # a soft texture drifting 2 px a frame
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "540x960", "-r", "30",
                        "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", picture],
                       input=(np.stack([base[:, 2 * i:2 * i + 540] for i in range(60)]) * 255).astype(np.uint8).tobytes(),
                       check=True)
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(60)]
        film = {"title": "t", "format": "short", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
        # GPT review R7-F1: GPT's two grades hid the frozen picture under the dither; the cut refuses
        # them (test_a_grade_that_changes_a_still_picture_is_refused_before_rendering), and as the
        # cut accepts them, with the dither off, the frozen picture is found
        for grade, frozen in (("lut=y=128:u=128:v=128,vignette", True), ("vignette", False), ("eq=gamma=1", False),
                              ("lut=y=128:u=128:v=128,vignette=dither=0,eq=contrast=5,gblur=sigma=2", True),
                              ("lut=y=128:u=128:v=128,vignette=angle=0.1:dither=0,lut=y='if(gte(val,128),180,80)',"
                               "gblur=sigma=3", True)):
            spec = {**film, "finish": {"grade": grade, "grain": 30}}
            # the film spec takes only the grades without the dither (test_a_grade_must_do_the_same_to_every_frame);
            # the checks still find what they can in a cut record handed to them straight
            accepted = "vignette" not in grade or "dither=0" in grade
            self.assertEqual(filmlib.validate({**filmlib.load(FILM), "finish": spec["finish"]}, ROOT) == [], accepted, grade)
            for tier in ("draft", "final"):
                master, view = os.path.join(self.dir, f"{tier}.mp4"), os.path.join(self.dir, f"{tier}.graded.mkv")
                tag = (cut.mux if accepted else cut._mux)(picture, None, master, crf=16, grade=grade,
                                                          grain=filmlib.grain(spec, tier), view=view)
                rep = checks.run(spec, {"tier": tier, "picture": picture, "master": master, "graded_view": view, "mux": tag}, tel)
                stalls = [d for d in rep["defects"] if d["check"] == "stall"]
                if frozen:
                    self.assertTrue(stalls, (grade, tier))
                    self.assertTrue(all(d["message"].endswith(" once graded") for d in stalls), stalls)
                else:
                    self.assertEqual(stalls, [], (grade, tier))

    def test_a_grade_that_changes_a_still_picture_is_refused_before_rendering(self):
        # GPT review R7-F1: vignette dithers a still picture on every frame, and a contrast or a blur
        # after it turns that dither into a texture that changes, so a picture that a grade froze
        # read as moving and no hold was found (GPT's two grades below). A grade driven by t or n
        # changes a still picture as well. The cut now runs the grade on a still picture for the
        # film's frames before it renders anything, and refuses one that changes it.
        from unittest import mock
        class Rendered(Exception):
            pass
        film = filmlib.load(FILM)
        works = []
        def cut_with(grade):
            works.append(tempfile.mkdtemp(dir=self.dir))
            with mock.patch.object(cut.render, "render_shot", side_effect=Rendered):
                cut.make({**film, "finish": {"grade": grade}}, "preview", works[-1])
        # Review before GPT's eighth round: the cut also reads the grade for what can change from
        # frame to frame (film.grade_problem), since a still picture cannot show all of it: the
        # review's grades used the picture's size, pts or byte position, or enable=
        for grade in ("vignette", "vignette=PI/5", "lut=y=128:u=128:v=128,vignette,eq=contrast=5,gblur=sigma=2",
                      "lut=y=128:u=128:v=128,vignette=angle=0.1,lut=y='if(gte(val,128),180,80)',gblur=sigma=3",
                      "eq=brightness='0.12*sin(2*PI*t*5)':eval=frame", "hue=H=t",
                      "vignette=dither=0:angle='PI/5+0.1*t':eval=frame",
                      "eq=gamma='1+0.1*gt(n,400)':eval=frame",           # from frame 401 of 450 only
                      "lut=y=128:u=128:v=128,vignette=angle='PI/5*gt(w,64)',eq=contrast=5,gblur=sigma=2",
                      "vignette=dither=0:angle='PI/5+0.1*sin(2*PI*t)*gt(pts,1000)':eval=frame,eq=contrast=5",
                      "eq=brightness='0.05*gt(pos,0)':eval=frame", "negate=enable='gt(t,3)'",
                      "eq=brightness='0.1*mod(floor(time(0)*20),2)':eval=frame"):
            with self.assertRaisesRegex(ValueError, "a grade must do the same to every frame", msg=grade):
                cut_with(grade)
            # refused before the ledger is opened, so a refused cut starts no deadline
            self.assertFalse(os.path.exists(os.path.join(works[-1], "ledger.json")), grade)
        # and still runs the grade on a still picture, for what that reading does not know
        with mock.patch.object(filmlib, "grade_problem", return_value=None):
            for grade in ("vignette", "eq=gamma='1+0.1*gt(n,400)':eval=frame"):
                with self.assertRaisesRegex(ValueError, "changes a still picture", msg=grade):
                    cut_with(grade)
                self.assertFalse(os.path.exists(os.path.join(works[-1], "ledger.json")), grade)
        for grade in ("vignette=dither=0", "vignette=PI/5:dither=0", "lut=y=128:u=128:v=128,vignette=dither=0,eq=contrast=5",
                      "eq=contrast=1.1:saturation=0.9", "hue=s=0", "curves=preset=lighter, unsharp=5:5:0.5"):
            with self.assertRaises(Rendered, msg=grade):
                cut_with(grade)
            self.assertTrue(os.path.exists(os.path.join(works[-1], "ledger.json")), grade)
        with self.assertRaisesRegex(ValueError, "FFmpeg cannot run finish.grade"):   # it failed after rendering
            cut_with("negate=nosuchoption=1")
        self.assertFalse(os.path.exists(os.path.join(works[-1], "ledger.json")))

    def test_the_grade_is_read_as_ffmpeg_reads_it(self):
        # Review before GPT's eighth round: the rule that a grade does the same to every frame
        # (film.grade_problem) is only as good as its reading of the grade's options, so judge that
        # reading by FFmpeg's own: at -v debug, FFmpeg logs every option it sets, and to what
        def ffmpeg(grade):
            r = subprocess.run(["ffmpeg", "-nostdin", "-v", "debug", "-f", "lavfi", "-i", "color", "-vf", grade,
                                "-frames:v", "1", "-f", "null", "-"], capture_output=True, text=True)
            got, graph = [], None
            for m in re.finditer(r"^\[AVFilterGraph @ (\w+)\] Setting '(.*)' to value '(.*)'$", r.stderr, re.M):
                graph = graph or m.group(1)           # FFmpeg reads the graph twice; one reading is enough
                if m.group(1) == graph:
                    got.append((m.group(2), m.group(3)))
            return got
        def ours(grade):
            got = []
            for name, args in filmlib.grade_chain(grade):
                order, alias, _ = filmlib._TIMED.get(name, ((), {}, set()))
                place = 0
                for key, value in filmlib._settings(args or ""):
                    if key is None:                   # unnamed: the filter's next option, in FFmpeg's order
                        key, place = order[place], place + 1
                    got.append((key, value))
            return got
        for grade in ("eq=  brightness  =  0.1", "eq=brightness=' 0.1 ':contrast=\\ 1\\ ", "eq=0.5:0.1", "eq=::0.5",
                      "eq=brightness='0.1'\\:gamma=2", "eq=brightness=\\'0.1*gt(t\\,1)\\':eval=frame",
                      "eq=brightness=0.1*g\\ t(t\\,1):eval=frame", "hue=H=PI/2\\:s=t", "hue='t*10'", "eq=1:'0.1*gt(n,3)'",
                      "vignette=PI/5:w/2:h/2:forward:init:0", "vignette=a=1:dither=0:dither=1",
                      "vignette=dither=0:enable='gt(w,64)'", "negate=enable='gt(t,3)'", "eq=/brightness=look.txt",
                      "lut=y='if(gte(val\\,128)\\,180\\,80)'", "curves=preset=lighter, unsharp=luma_msize_x=5:luma_amount=0.5",
                      "colorchannelmixer=rr=0.6:gg=0.1:bb=1.0,vignette=PI/5:dither=off"):
            self.assertTrue(ours(grade), grade)
            self.assertEqual(ours(grade), ffmpeg(grade), grade)

    def test_the_still_picture_is_the_size_the_grade_runs_at(self):
        # Review before GPT's eighth round: the still picture was 64 by 64 whatever the tier, so a
        # grade that runs on the tier's picture, such as a box blur wider than a 64-pixel picture's
        # chroma (boxblur=20 at 32 by 32), was refused as one FFmpeg cannot run. The still picture is
        # now the tier's size, the picture the grade runs on in the mux.
        from unittest import mock
        class Rendered(Exception):
            pass
        film = filmlib.load(FILM)
        self.assertEqual(filmlib.size(film, "preview"), (270, 480))
        work = tempfile.mkdtemp(dir=self.dir)
        with mock.patch.object(cut.render, "render_shot", side_effect=Rendered), self.assertRaises(Rendered):
            cut.make({**film, "finish": {"grade": "boxblur=20"}}, "preview", work)
        # one the tier's picture is too small for is still refused before anything is spent
        work = tempfile.mkdtemp(dir=self.dir)
        with self.assertRaisesRegex(ValueError, "FFmpeg cannot run finish.grade"):
            cut.make({**film, "finish": {"grade": "boxblur=100"}}, "preview", work)
        self.assertFalse(os.path.exists(os.path.join(work, "ledger.json")))

    def test_colour_that_moves_at_one_brightness_is_not_a_stall(self):
        # GPT review R8-F2: the timing checks decoded grey frames, and the cut wrote the graded view
        # in grey, so a coloured shape moving over a picture of one brightness changed no grey
        # level and every frame read as held: a stall of severity 3 where everything moved, with
        # no grade or under one that sets the brightness (lut=y=128). They now watch Y, U and V.
        n, size = 30, 160
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(n)]
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 1}]}
        for step, moves in ((2, True), (0, False)):            # the same rectangle held still is a stall
            y, u, v = (np.full((n, size, size), 128, np.uint8) for _ in range(3))
            for k in range(n):
                u[k, 60:100, 20 + step * k:60 + step * k] = 40
                v[k, 60:100, 20 + step * k:60 + step * k] = 220
            picture = os.path.join(self.dir, f"colour-{step}.mkv")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv444p", "-s", f"{size}x{size}",
                            "-r", "30", "-i", "-", "-c:v", "ffv1", picture], input=np.stack([y, u, v], 1).tobytes(), check=True)
            grey = perception.qc.frames(picture, width=size)
            self.assertEqual(float(np.abs(np.diff(grey, axis=0)).max()), 0.0)     # no grey level changes
            for grade in ("", "lut=y=128"):
                master, view = os.path.join(self.dir, f"{step}{grade}.mp4"), os.path.join(self.dir, f"{step}{grade}.graded.mkv")
                tag = cut.mux(picture, None, master, crf=1, grade=grade, view=view if grade else None)
                rec = {"tier": "draft", "picture": picture, "master": master, **({"graded_view": view, "mux": tag} if grade else {})}
                rep = checks.run({**film, "finish": {"grade": grade}}, rec, tel)
                stalls = [d for d in rep["defects"] if d["check"] == "stall"]
                if grade:
                    # the view's brightness is the grey view's the mux wrote before, not stretched twice
                    old = os.path.join(self.dir, f"{step}.grey.nut")
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-vf", f"{grade},format=gray", "-c:v", "ffv1", old],
                                   check=True)
                    self.assertTrue(np.array_equal(perception.frames(view)[0], perception.qc.frames(old, width=size)))
                if moves:
                    self.assertEqual(stalls, [], grade)
                else:
                    self.assertTrue(stalls, grade)
                    self.assertGreaterEqual(max(int(d["message"].split()[2]) for d in stalls), n - 2, (grade, stalls))

    def test_a_refused_grade_never_reaches_ffmpeg_in_the_still_check(self):
        # GPT review R10-F3: grade_changes_a_still put the grade into the filter graph unread, so
        # "reverse" reached FFmpeg, where it holds back every frame of a colour-bar source that
        # never ended. A grade the spec refuses is now refused before FFmpeg runs, and the source
        # ends with the frames run, at most STILL_SECONDS of them
        from unittest import mock
        geq = "geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)'"
        with mock.patch.object(filmlib.subprocess, "run") as run:
            for grade in ("reverse", "fps=15", "select=0", "shuffleframes=1 0", "loop=loop=-1:size=1", "hflip",
                          geq, "eq=brightness=0.1*sin(t)", "eq=contrast=1.1:enable=gt(t\\,1)"):
                with self.assertRaises(ValueError, msg=grade):
                    filmlib.grade_changes_a_still(grade, 30, 60, (64, 64))
            run.assert_not_called()
        calls = []
        real = subprocess.run
        def spy(args, **kw):
            calls.append(args)
            return real(args, **kw)
        with mock.patch.object(filmlib.subprocess, "run", spy):
            self.assertIsNone(filmlib.grade_changes_a_still("eq=contrast=1.2", 24, 7, (64, 64)))
            self.assertIsNone(filmlib.grade_changes_a_still("eq=contrast=1.2", 30, 10 ** 7, (32, 32)))
        source = [a[a.index("-i") + 1] for a in calls]
        self.assertEqual([a[a.index("-frames:v") + 1] for a in calls], ["7", str(filmlib.STILL_SECONDS * 30)])
        self.assertTrue(source[0].endswith(f":duration={7 / 24!r}") and source[1].endswith(f":duration={filmlib.STILL_SECONDS * 1.0!r}"),
                        source)

    def test_a_film_handed_to_the_cut_is_checked_as_one_read_from_a_file_is(self):
        # GPT review R8-F1: cut.make() validated a film spec only when it read it from a file, so a
        # spec handed over as a dict reached the renders, and the master's filter graph, with a
        # grade or a grain the spec refuses. shuffleframes swaps neighbouring frames, and a geq
        # driven by the frame number makes a frozen grey picture flash, yet both leave a still
        # picture of colour bars as it is; the grain goes into the graph as text.
        from unittest import mock
        film = filmlib.load(FILM)
        geq = "geq=lum='if(eq(lum(X,Y),123),123+20*mod(N,2),lum(X,Y))':cb='cb(X,Y)':cr='cr(X,Y)'"
        gpts = "geq=lum='if(eq(lum(X,Y),123),if(lt(mod(X+N*4,64),32),40,210),lum(X,Y))':cb='cb(X,Y)':cr='cr(X,Y)'"   # GPT's
        for grade in ("shuffleframes=1 0", geq, gpts):
            self.assertIsNone(filmlib._still_run(grade, 30, 60, (64, 64)), grade)
        for grade in (geq, gpts):
            grey = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:size=64x64:rate=30", "-vf",
                                   f"format=yuv420p,lut=y=123:u=128:v=128,{grade},format=yuv420p",
                                   "-frames:v", "4", "-f", "framemd5", "-"], capture_output=True, text=True, check=True).stdout
            self.assertGreater(len({line.rsplit(",", 1)[1] for line in grey.splitlines() if not line.startswith("#")}), 1, grade)
        shot = film["shots"][0]
        for change, message in ((("finish", {"grade": "shuffleframes=1 0"}), "not among the filters a grade may use"),
                                (("finish", {"grade": geq}), "not among the filters a grade may use"),
                                (("finish", {"grade": gpts}), "not among the filters a grade may use"),
                                (("finish", {"grain": "1,reverse"}), "finish.grain must be a whole number"),
                                (("finish", {"grain": -5}), "finish.grain must be a whole number"),
                                (("finish", {"grain": True}), "finish.grain must be a whole number"),
                                (("shots", [{**shot, "scene": "nowhere.js"}, *film["shots"][1:]]), "is not a .js file")):
            work = tempfile.mkdtemp(dir=self.dir)
            with mock.patch.object(cut.render, "render_shot", side_effect=AssertionError("rendered")):
                with self.assertRaisesRegex(ValueError, "^film spec: .*" + message, msg=change):
                    cut.make({**film, change[0]: change[1]}, "preview", work)
            self.assertFalse(os.path.exists(os.path.join(work, "ledger.json")), change)
        # and the cut's own reading of the grade, before it runs one, knows the filters a grade may use
        for grade in ("shuffleframes=1 0", geq, gpts, "reverse"):
            with self.assertRaisesRegex(ValueError, "not among the filters a grade may use", msg=grade):
                cut.check_grade({**film, "finish": {"grade": grade}}, "preview")

    def test_a_cut_stopped_between_master_and_view_leaves_no_report_of_either(self):
        # GPT review R6-F2: a re-cut stopped after the new master replaced the old one but before
        # the new graded view did left the old view, the old cut record and the old check report
        # beside the new master; the record still named both files, so the old report read as
        # this master's and the checks would time its grade on the old view
        from unittest import mock
        picture = self.encode(drift(60), "moving.mp4")
        tel = os.path.join(self.dir, "a.telemetry.jsonl")
        with open(tel, "w") as f:
            for k in range(60):
                f.write(json.dumps({"t": k / 30, "frame": k, "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}}) + "\n")
        shot = {"shot": "a", "key": "0" * 64, "video": picture, "telemetry": tel, "frames": 60, "size": [64, 64],
                "cached": True}
        work = os.path.join(self.dir, "work")
        cut_dir = os.path.join(work, "draft")
        film = {"title": "t", "slug": "t", "format": "square", "fps": 30, "finish": {"grade": "eq=gamma=1"},
                "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
        grey = {**film, "finish": {"grade": "lut=y=128:u=128:v=128"}}
        root = self.scenes("a.js")
        real = os.replace
        def replace(src, dst):
            if str(dst).endswith(".graded.mkv"):
                raise KeyboardInterrupt            # stopped between the master and the view
            return real(src, dst)
        with mock.patch.object(cut.render, "render_shot", return_value=shot):
            first = cut.make(film, "draft", work, root)
            rep = checks.run(film, first, cut.film_telemetry(film, first["shots"]))   # a pair from one mux
            checks.save(rep, cut_dir, "t")
            with mock.patch("os.replace", replace), self.assertRaises(KeyboardInterrupt):
                cut.make(grey, "draft", work, root)
        for name in ("cut.json", "checks.json", "checks.md"):
            self.assertFalse(os.path.exists(os.path.join(cut_dir, name)), f"{name} outlived the master it described")
        # the record's files are now the new master and the old view: the checks refuse the pair
        with self.assertRaises(ValueError):
            checks.run(grey, first, cut.film_telemetry(grey, first["shots"]))
        with mock.patch.object(cut.render, "render_shot", return_value=shot):
            again = cut.make(grey, "draft", work, root)    # cut again: a pair once more
        stalls = [d for d in checks.run(grey, again, cut.film_telemetry(grey, again["shots"]))["defects"]
                  if d["check"] == "stall"]
        self.assertTrue(stalls)                            # and the grey grade's frozen picture is found

    def test_the_joined_picture_is_the_shots_files_as_they_are_now(self):
        # GPT review R7-F6: the joined picture was named by the shot keys alone, so a shot whose
        # file changed under the same key (rendered again: its H.264 encode can differ) was cut
        # from the joined picture of the old file
        from unittest import mock
        tel = os.path.join(self.dir, "a.telemetry.jsonl")
        with open(tel, "w") as f:
            for k in range(60):
                f.write(json.dumps({"t": k / 30, "frame": k, "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}}) + "\n")
        film = {"title": "t", "slug": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
        work = os.path.join(self.dir, "work")
        video = os.path.join(self.dir, "a.mp4")
        made = {}
        for name, fr in (("before", drift(60)), ("after", drift(60)[::-1])):
            shutil.copy(self.encode(fr, f"{name}.mp4"), video)          # one shot file, one key
            shot = {"shot": "a", "key": "0" * 64, "video": video, "telemetry": tel, "frames": 60, "size": [64, 64],
                    "cached": True}
            with mock.patch.object(cut.render, "render_shot", return_value=dict(shot)):
                made[name] = cut.make(film, "draft", work, self.scenes("a.js"))
            with open(video, "rb") as f:
                self.assertEqual(made[name]["shots"][0]["sha256"], hashlib.sha256(f.read()).hexdigest())
        self.assertNotEqual(made["before"]["picture"], made["after"]["picture"])
        got, want = perception.qc.frames(made["after"]["picture"], width=64), perception.qc.frames(video, width=64)
        self.assertEqual(got.shape, want.shape)
        self.assertLess(float(np.abs(got - want).max()), 1e-6)

    def test_a_cut_stopped_while_it_renders_leaves_no_report(self):
        # GPT review R8-F3: the cut took the record and the check report away only after the shots
        # were rendered and joined, so a shot rendered again under its key (a new encode, a new
        # SHA-256) and then a stop left the record naming the old file's digest beside the new
        # file. They now go before any shot is rendered.
        from unittest import mock
        tel = os.path.join(self.dir, "a.telemetry.jsonl")
        with open(tel, "w") as f:
            for k in range(60):
                f.write(json.dumps({"t": k / 30, "frame": k, "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}}) + "\n")
        film = {"title": "t", "slug": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
        work, root = os.path.join(self.dir, "work"), self.scenes("a.js")
        video = os.path.join(self.dir, "a.mp4")
        shutil.copy(self.encode(drift(60), "before.mp4"), video)
        shot = {"shot": "a", "key": "0" * 64, "video": video, "telemetry": tel, "frames": 60, "size": [64, 64], "cached": True}
        with mock.patch.object(cut.render, "render_shot", return_value=dict(shot)):
            first = cut.make(film, "draft", work, root)
        checks.save(checks.run(film, first, cut.film_telemetry(film, first["shots"])), os.path.join(work, "draft"), "t")
        def again(*args):
            shutil.copy(self.encode(drift(60)[::-1], "after.mp4"), video)     # rendered again under its key
            raise KeyboardInterrupt                                           # and stopped there
        with mock.patch.object(cut.render, "render_shot", side_effect=again), self.assertRaises(KeyboardInterrupt):
            cut.make(film, "draft", work, root)
        with open(video, "rb") as f:
            self.assertNotEqual(hashlib.sha256(f.read()).hexdigest(), first["shots"][0]["sha256"])
        for name in ("cut.json", "checks.json", "checks.md"):
            self.assertFalse(os.path.exists(os.path.join(work, "draft", name)), f"{name} outlived the shot file it named")

    def test_a_graded_cut_record_must_name_its_mux(self):
        # GPT review R7-F5: the checks compared the record's mux id with the view's only when the
        # record had one, so a record with no id took any view written with its master
        picture = self.encode(drift(60), "moving.mp4")
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(60)]
        film = {"title": "t", "format": "square", "fps": 30, "finish": {"grade": "eq=gamma=1"},
                "shots": [{"id": "a", "scene": "a.js", "duration": 2}]}
        master, view = os.path.join(self.dir, "m.mp4"), os.path.join(self.dir, "m.graded.mkv")
        tag = cut.mux(picture, None, master, crf=1, grade="eq=gamma=1", view=view)
        record = {"tier": "draft", "picture": picture, "master": master, "graded_view": view}
        self.assertEqual(checks.run(film, {**record, "mux": tag}, tel)["defects"], [])
        for bad in ({}, {"mux": None}, {"mux": "0" * 16}):
            with self.assertRaisesRegex(ValueError, "cut again", msg=bad):
                checks.run(film, {**record, **bad}, tel)

    def test_no_grade_the_film_spec_accepts_moves_a_frame_in_ffmpeg(self):
        # GPT review R4-F1: the grade parser read quotes and escapes differently from FFmpeg, so
        # negate@'x\\',reverse,negate@x'\\' read as one negate while FFmpeg ran reverse. Judge the
        # parser by what FFmpeg does: a square steps right one place a frame, and whatever grade
        # the film spec accepts must leave every frame in its place.
        frames = np.full((9, 64, 64), 0.3, np.float32)
        for k in range(9):
            frames[k, 24:40, 4 + 6 * k:10 + 6 * k] = 0.9
        picture = self.encode(frames, "march.mp4")
        def places(grade, bypass=False):
            out = os.path.join(self.dir, "graded.mp4")
            if bypass:   # FFmpeg alone, as an unvalidated spec would run
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-vf", grade, "-c:v", "libx264", "-crf", "1",
                                out], check=True)
            else:
                cut.mux(picture, None, out, crf=1, grade=grade)
            fr = perception.qc.frames(out, width=64)
            dev = np.abs(fr - np.median(fr, axis=(1, 2), keepdims=True)).mean(1)    # per column
            return [float(np.average(np.arange(64), weights=d * (d > d.max() / 2))) for d in dev]
        want = [6.5 + 6 * k for k in range(9)]
        gpt = "negate@'x\\',reverse,negate@x'\\'"
        self.assertEqual([round(p) for p in places(gpt, bypass=True)], [round(w) for w in want[::-1]],
                         "the example should reverse the frames in FFmpeg")
        film = filmlib.load(FILM)
        tried = 0
        for grade in ("eq=contrast=1.1:saturation=0.9", "colorchannelmixer=rr=0.6:gg=0.1:bb=1.0,vignette=PI/5:dither=0",
                      "eq=brightness='0.12*sin(2*PI*0.3)':eval=frame", "curves=preset=lighter, unsharp=5:5:0.5",
                      "hue=s=0", "negate", "gblur=sigma=1", "boxblur=1", gpt, "negate@x,reverse",
                      "eq=gamma='1\\',reverse,eq=gamma='1", "negate,eq=brightness='0.1\\',reverse,eq=brightness=0'",
                      "negate\\,reverse", "negate,'reverse'", "negate,re\\verse", "negate , reverse", "negate,\\ reverse",
                      "eq=gamma=1:eval='frame',reverse", "eq=gamma='1',reverse,negate"):
            if filmlib.validate({**film, "finish": {"grade": grade}}, ROOT):
                continue
            tried += 1
            try:
                got = places(grade)
            except subprocess.CalledProcessError:
                continue                          # FFmpeg refused it: the cut fails loudly
            self.assertEqual(len(got), 9, grade)
            self.assertTrue(all(abs(g - w) < 1.5 for g, w in zip(got, want)), (grade, got))
        self.assertEqual(tried, 8)               # the plain grades above, each run through FFmpeg

    def test_the_grain_cannot_carry_a_filter_into_the_master(self):
        # Found fixing GPT review R4-F6, the class of R4-F1: the final cut writes finish.grain
        # into the filter graph as noise=alls=<grain>, and the film spec never looked at it, so a
        # grain of "1,reverse,noise=alls=1" passed and played the master backwards
        frames = np.full((9, 64, 64), 0.3, np.float32)
        for k in range(9):
            frames[k, 24:40, 4 + 6 * k:10 + 6 * k] = 0.9
        picture = self.encode(frames, "march.mp4")
        def places(grain, checked=True):
            out = os.path.join(self.dir, "grained.mp4")
            (cut.mux if checked else cut._mux)(picture, None, out, crf=1, grain=grain)
            fr = perception.qc.frames(out, width=64)
            dev = np.abs(fr - np.median(fr, axis=(1, 2), keepdims=True)).mean(1)
            return [float(np.average(np.arange(64), weights=d * (d > d.max() / 2))) for d in dev]
        def near(got, want):     # the noise moves a square's measured place by up to a pixel
            return len(got) == len(want) and all(abs(g - w) < 1.5 for g, w in zip(got, want))
        want = [6.5 + 6 * k for k in range(9)]
        got = places("1,reverse,noise=alls=1", checked=False)   # mux itself refuses it now
        self.assertTrue(near(got, want[::-1]), ("the example should reverse the frames in FFmpeg", got))
        film = filmlib.load(FILM)
        for bad in ("1,reverse,noise=alls=1", "8", True, 2.5, -1, 101, None):
            self.assertEqual(filmlib.validate({**film, "finish": {"grain": bad}}, ROOT),
                             ["finish.grain must be a whole number from 0 to 100"], bad)
        for good in (0, 30, 100):
            self.assertEqual(filmlib.validate({**film, "finish": {"grain": good}}, ROOT), [], good)
        got = places(30)
        self.assertTrue(near(got, want), got)    # noise changes pixels, never which frame is where

    def test_a_master_whose_frames_are_not_at_their_times_is_reported(self):
        # GPT review R3-F3: telemetry row k is frame k at k/30 s. A master whose 46th frame comes
        # half a frame late, or that starts a second late with every frame evenly spaced, shows
        # something else at those times even though its frame count and rate are right.
        picture = self.encode(drift(), "picture.mp4")
        late = os.path.join(self.dir, "vfr.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-vf", "setpts=PTS+eq(N\\,45)*0.5/30/TB",
                        "-fps_mode", "vfr", "-enc_time_base", "1/15360", "-c:v", "libx264", "-crf", "1", late], check=True)
        delayed = os.path.join(self.dir, "delayed.mp4")
        cut._mux(picture, None, delayed, crf=1, grade="setpts=PTS+1/TB")   # validate() refuses this grade
        self.assertEqual(perception.misaligned(perception.frame_times(picture), 30, 90), None)
        self.assertEqual(perception.misaligned(perception.frame_times(late), 30, 90), {"frame": 45, "t": 1.517, "off": 0.5})
        self.assertEqual(perception.misaligned(perception.frame_times(delayed), 30, 90), {"frame": 0, "t": 1.0, "off": 30.0})
        film = {"title": "t", "format": "square", "fps": 30, "shots": [{"id": "a", "scene": "a.js", "duration": 3}]}
        tel = [{"t": k / 30, "t_shot": k / 30, "shot": "a", "bodies": {"jet": {"pos": [0.1 * k, 0, 0]}}} for k in range(90)]
        for master, message in ((late, "the master shows frame 45 at 1.517 s, 0.5 frames late (the film puts it at 1.500 s)"),
                                (delayed, "the master shows frame 0 at 1.000 s, 30 frames late (the film puts it at 0.000 s)")):
            rep = checks.run(film, {"tier": "draft", "picture": picture, "master": master}, tel)
            self.assertIn(message, [d["message"] for d in rep["defects"] if d["check"] == "frames"])

    def test_cuts_whose_shot_keys_share_a_prefix_do_not_share_a_picture(self):
        # GPT review R3-F4: the joined picture was named by the first six characters of each
        # shot key, so a second cut whose keys began the same way reused the first cut's footage
        from unittest import mock
        clips = {"a": self.encode(drift(), "a.mp4"), "b": self.encode(drift() * 0.3, "b.mp4")}   # mean 0.5 and 0.15
        tel = os.path.join(self.dir, "t.jsonl")
        with open(tel, "w") as f:
            f.writelines(json.dumps({"frame": k, "t": k / 30, "bodies": {}}) + "\n" for k in range(90))
        film = {"title": "t", "slug": "t", "format": "square", "fps": 30, "shots": [{"id": "s", "scene": "a.js", "duration": 3}]}
        work = os.path.join(self.dir, "work")
        firsts = {}
        for name in ("a", "b"):
            def fake(root, film, shot, tier, work, ledger, name=name):
                return {"shot": "s", "key": "c0ffee" + name * 58, "video": clips[name], "telemetry": tel,
                        "frames": 90, "size": [64, 64], "cached": True}
            with mock.patch.object(render, "render_shot", fake):
                res = cut.make(film, "draft", work, self.scenes("a.js"))
            firsts[name] = float(perception.qc.frames(res["picture"], width=64)[0].mean())
        self.assertGreater(abs(firsts["a"] - firsts["b"]), 0.1, "the second cut showed the first cut's footage")

    def test_the_master_must_have_a_timestamp_for_every_frame(self):
        self.assertEqual(perception.misaligned([0, 1 / 30], 30, 3), {"count": 2})
        self.assertEqual(perception.misaligned([0, 1 / 30, 2 / 30, 3 / 30], 30, 3), {"count": 4})
        self.assertEqual(perception.misaligned([0, 1 / 30 + 0.008, 2 / 30 - 0.008], 30, 3), None)   # within a quarter frame

    def test_loudness_is_read_by_the_ebu_meter(self):
        # a 997 Hz sine at -20 dBFS peak in both channels is -20 LUFS by definition (EBU Tech 3341)
        from videostar import audio
        path = os.path.join(self.dir, "tone.wav")
        t = np.arange(audio.SR * 6) / audio.SR
        x = np.sin(2 * np.pi * 997 * t)
        audio.write_wav(path, np.stack([x, x], axis=1), peak_db=-20.0)
        m = cut.loudness(path)
        self.assertAlmostEqual(m["integrated_lufs"], -20.0, delta=0.15)
        self.assertAlmostEqual(m["true_peak_dbtp"], -20.0, delta=0.2)
        self.assertLess(m["lra_lu"], 0.5)

    def test_av_sync(self):
        from videostar import audio
        x = np.zeros((int(2.0 * audio.SR), 2))
        for t in (0.5, 1.0):
            audio.place(x, audio.click(seed=1), t, gain=0.8)
        x += np.random.default_rng(0).standard_normal(x.shape) * 1e-4
        wav = os.path.join(self.dir, "a.wav")
        audio.write_wav(wav, x)
        self.assertEqual(checks.av_sync(wav, [{"t": 0.5, "id": "a"}, {"t": 1.0, "id": "b"}]), [])
        late = checks.av_sync(wav, [{"t": 0.85, "id": "b"}])
        self.assertEqual(len(late), 1)
        self.assertIn("'b' is 150 ms late", late[0]["message"])
        # nothing but a faint noise bed near 1.6 s: its ripples must not pass for a sound
        self.assertIn("no sound for 'c'", checks.av_sync(wav, [{"t": 1.6, "id": "c"}])[0]["message"])
        # the reference card hears the two clicks and nothing of the bed
        self.assertEqual([round(h, 1) for h in reference.sound_hits(wav)], [0.5, 1.0])

    def test_av_sync_matches_each_event_to_a_sound_of_its_own(self):
        from videostar import audio
        x = np.zeros((int(2.0 * audio.SR), 2))
        audio.place(x, audio.click(seed=1), 0.5, gain=0.3)
        audio.place(x, audio.click(seed=2), 0.65, gain=0.9)   # louder, 150 ms later: another sound
        x += np.random.default_rng(0).standard_normal(x.shape) * 1e-4
        wav = os.path.join(self.dir, "b.wav")
        audio.write_wav(wav, x, peak_db=-3.0)
        # the quiet sound on time is the event's, not the louder one late in the window
        self.assertEqual(checks.av_sync(wav, [{"t": 0.5, "id": "a"}]), [])
        # one sound cannot serve two events 60 ms apart; two at the same instant are one sound
        self.assertEqual([d["message"] for d in checks.av_sync(wav, [{"t": 0.5, "id": "a"}, {"t": 0.56, "id": "b"},
                                                                     {"t": 0.65, "id": "c"}])],
                         ["no sound for 'b'"])
        self.assertEqual(checks.av_sync(wav, [{"t": 0.5, "id": "a"}, {"t": 0.502, "id": "a2"}]), [])
        # an event after the sound track ends is reported, not skipped
        self.assertEqual([d["message"] for d in checks.av_sync(wav, [{"t": 2.5, "id": "late"}])],
                         ["no sound for 'late': the sound track ends at 2.00 s"])

    def test_av_sync_pairs_as_many_events_as_it_can(self):
        # sounds at 1.075 and 1.2 s for events at 1.0 and 1.1 s: both are in sync (75 and 100 ms
        # late), but the nearest pair (1.075 to the event at 1.1) would leave 1.0 without one
        from videostar import audio
        x = np.zeros((int(2.0 * audio.SR), 2))
        for t in (1.075, 1.2):
            audio.place(x, audio.click(seed=1), t, gain=0.8)
        x += np.random.default_rng(0).standard_normal(x.shape) * 1e-4
        wav = os.path.join(self.dir, "c.wav")
        audio.write_wav(wav, x)
        self.assertEqual(checks.av_sync(wav, [{"t": 1.0, "id": "a"}, {"t": 1.1, "id": "b"}]), [])
        # of the pairings with the most events in sync, the one closest in time
        self.assertEqual(checks._pair([(0, 1.0), (1, 1.1)], [215, 240], 0.005, -0.045, 0.125), {0: 215, 1: 240})
        self.assertEqual(checks._pair([(0, 1.0), (1, 1.1)], [200, 210, 220], 0.005, -0.045, 0.125), {0: 200, 1: 220})
        self.assertEqual(checks._pair([(0, 1.0), (1, 1.2)], [205, 215], 0.005, -0.045, 0.125), {0: 205})
        self.assertEqual(checks._pair([(0, 1.0)], [200, 210], 0.005, -0.045, 0.125), {0: 200})

    def test_a_sound_at_the_very_start_is_heard(self):
        # GPT review R3-F5: the first 5 ms window was compared with itself, so a click at t=0
        # could never be an onset. A bed playing from t=0 at its usual level is still not one.
        from videostar import audio
        for bed in (1e-4, 3e-3):   # a faint bed, and one 10 dB under the click
            x = np.random.default_rng(0).standard_normal((int(2.0 * audio.SR), 2)) * bed
            for t in (0.0, 1.0):
                audio.place(x, audio.click(seed=1), t, gain=0.8)
            wav = os.path.join(self.dir, f"start-{bed}.wav")
            audio.write_wav(wav, x)
            self.assertEqual(checks.av_sync(wav, [{"t": 0.0, "id": "start"}, {"t": 1.0, "id": "b"}]), [], bed)
            self.assertEqual([round(h, 1) for h in reference.sound_hits(wav)], [0.0, 1.0], bed)
            y = np.random.default_rng(0).standard_normal((int(2.0 * audio.SR), 2)) * bed
            audio.place(y, audio.click(seed=1), 1.0, gain=0.8)
            audio.write_wav(wav, y)
            self.assertEqual([round(h, 1) for h in reference.sound_hits(wav)], [1.0], bed)

    def test_a_bed_that_starts_part_way_through_its_wave_starts_with_a_step(self):
        # GPT's second review of the fifth head (61cd3fd), its R4-F4: a steady 100 Hz tone from
        # t=0 read as a sound at 0, where the docs said a bed playing from the start does not.
        # The film starts from silence, so a bed whose first sample is far from zero starts with
        # a step, and the lower a tone, the less it changes from one sample to the next to hide
        # it: a tone whose first sample is at least about f/230 of its peak (f in hertz) rises
        # 10 dB at 0, and a higher one, or one that starts nearer zero, does not. (Whether the
        # checks hear the rise also depends on their floor, which a tone whose level swings from
        # one 5 ms hop to the next raises: at 50 Hz a start at 0.71 of the peak is not heard.)
        # AAC rings at that step, so a master reads the same. Nothing in the samples tells the
        # step from a sound starting there, so this pins what the docs now say; the code is
        # unchanged.
        from videostar import audio
        t = np.arange(audio.SR) / audio.SR

        def tone(f, k):
            return np.repeat((0.05 * np.cos(2 * np.pi * f * t + 2 * np.pi * k / 8))[:, None], 2, 1)

        def heard(path):
            return ([round(h, 3) for h in reference.sound_hits(path)],
                    [d["message"] for d in checks.av_sync(path, [{"t": 0.0, "id": "zero"}])])

        for f in (70, 100, 440, 1000):
            for k in range(8):   # starting at 1, 0.71, 0 and -0.71 of the peak, and so on
                wav = os.path.join(self.dir, f"tone-{f}-{k}.wav")
                audio.write_wav(wav, tone(f, k))
                step = f <= 100 and abs(np.cos(2 * np.pi * k / 8)) > 0.5
                self.assertEqual(heard(wav), ([0.0], []) if step else ([], ["no sound for 'zero'"]), (f, k))
        # The lower the tone, the smaller the step that is heard: 30 Hz from a fifth of its
        # peak, and 150 Hz not from half but from 0.8, whichever way the wave is heading.
        for f, a, step in ((30, 0.2, True), (150, 0.5, False), (150, 0.8, True)):
            for sign in (1, -1):
                x = 0.05 * np.cos(2 * np.pi * f * t + sign * np.arccos(a))
                wav = os.path.join(self.dir, f"start-{f}-{a}-{sign}.wav")
                audio.write_wav(wav, np.repeat(x[:, None], 2, 1))
                self.assertEqual(heard(wav), ([0.0], []) if step else ([], ["no sound for 'zero'"]), (f, a, sign))
        picture = self.encode(drift(30), "picture.mp4")
        for k, step in ((0, True), (2, False)):
            wav = os.path.join(self.dir, f"aac-{k}.wav")
            audio.write_wav(wav, tone(100, k))
            master = os.path.join(self.dir, f"aac-{k}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-i", wav, "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", master], check=True)
            self.assertEqual(heard(master), ([0.0], []) if step else ([], ["no sound for 'zero'"]), k)

    def test_sound_is_timed_on_the_films_timeline_not_from_its_first_sample(self):
        # GPT review R4-F2: the sound was decoded to bare samples, so an audio stream that starts
        # a second after the picture was heard as if it started with it
        from videostar import audio
        picture = self.encode(drift(60), "picture.mp4")
        x = np.random.default_rng(0).standard_normal((audio.SR, 2)) * 1e-4
        audio.place(x, audio.click(seed=1), 0.0, gain=0.8)        # a click at the start of the audio
        wav = os.path.join(self.dir, "click.wav")
        audio.write_wav(wav, x)
        late = os.path.join(self.dir, "late.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-itsoffset", "1", "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", late], check=True)
        self.assertEqual([d["message"] for d in checks.av_sync(late, [{"t": 0.0, "id": "zero"}])], ["no sound for 'zero'"])
        self.assertEqual(checks.av_sync(late, [{"t": 1.0, "id": "one"}]), [])
        # the AAC stream starts 22 ms before the click (the encoder's priming), where the faint bed
        # starts from silence: the card hears one sound starting there, a second in, not at 0
        hits = reference.sound_hits(late)
        self.assertEqual(len(hits), 1, hits)
        self.assertAlmostEqual(hits[0], 1.0, delta=0.03)
        # the same film with both streams a second later (a cut from a longer recording): the click
        # is still with the first frame. The film's time is counted from the picture, not from zero
        # and not from the file's earliest stream, which is the audio's priming here
        shifted = os.path.join(self.dir, "shifted.mp4")
        ontime = os.path.join(self.dir, "ontime.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", ontime], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ontime, "-c", "copy", "-output_ts_offset", "1", shifted], check=True)
        self.assertEqual(checks.av_sync(shifted, [{"t": 0.0, "id": "zero"}]), [])
        self.assertEqual([d["message"] for d in checks.av_sync(shifted, [{"t": 1.0, "id": "one"}])], ["no sound for 'one'"])
        self.assertEqual(len(reference.sound_hits(shifted)), 1)
        self.assertAlmostEqual(reference.sound_hits(shifted)[0], 0.0, delta=0.03)

    def test_sound_is_timed_from_the_picture_at_any_sample_rate(self):
        # GPT review R5-F2: first_pts was counted at 48 kHz, but FFmpeg reads it at the input's
        # rate, so 44.1 kHz audio in a file that starts a second in was heard 95 ms early
        from videostar import audio
        picture = self.encode(drift(60), "picture.mp4")
        x = np.random.default_rng(0).standard_normal((2 * audio.SR, 2)) * 1e-4
        audio.place(x, audio.click(seed=1), 1.0, gain=0.8)        # a click a second into the audio
        wav = os.path.join(self.dir, "click.wav")
        audio.write_wav(wav, x)
        def mux(name, rate, video_offset=0.0, shift=0.0):
            out = os.path.join(self.dir, name)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-itsoffset", str(video_offset), "-i", picture, "-i", wav,
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-ar", str(rate), "-b:a", "192k",
                            out], check=True)
            if shift:
                moved = out.replace(".mp4", "-moved.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-c", "copy", "-output_ts_offset", str(shift), moved],
                               check=True)
                return moved
            return out
        for rate in (48000, 44100):
            # the click is at the picture's 0.5 s in each: the audio leads the picture by half a
            # second, then the same file with both streams a second later, then picture and sound
            # starting together with the click a second in
            for name, film in ((f"lead-{rate}.mp4", mux(f"lead-{rate}.mp4", rate, video_offset=0.5)),
                               (f"later-{rate}.mp4", mux(f"later-{rate}.mp4", rate, video_offset=0.5, shift=1.0))):
                self.assertEqual(checks.av_sync(film, [{"t": 0.5, "id": "click"}]), [], name)
                hits = reference.sound_hits(film)
                self.assertLessEqual(min(abs(h - 0.5) for h in hits), 0.006, (name, hits))
            together = mux(f"together-{rate}.mp4", rate)
            self.assertEqual(checks.av_sync(together, [{"t": 1.0, "id": "click"}]), [], rate)

    def test_a_gap_in_the_sounds_timestamps_moves_what_follows_it(self):
        # GPT review R5-F1: aresample fills or trims only where the timestamps and the samples
        # disagree by more than its min_hard_comp, 100 ms by default, so a smaller gap vanished
        # and every sound after it was heard early
        from videostar import audio
        picture = self.encode(drift(60), "picture.mp4")
        x = np.zeros((audio.SR, 2))
        audio.place(x, audio.click(seed=1), 0.5, gain=0.8)        # 0.5 s into the samples
        wav = os.path.join(self.dir, "click.wav")
        audio.write_wav(wav, x)
        for ext in ("mp4", "mkv"):
            gapped = os.path.join(self.dir, f"gap.{ext}")
            # the samples after 0.3 s are stamped 80 ms later, so the click plays at 0.58 s
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                            "-af", "asetpts='if(gte(T,0.3),PTS+0.08/TB,PTS)'", "-c:a", "aac", "-b:a", "192k", gapped], check=True)
            hits = reference.sound_hits(gapped)
            self.assertEqual(len(hits), 1, (ext, hits))
            self.assertAlmostEqual(hits[0], 0.58, delta=0.006, msg=ext)    # MKV keeps whole milliseconds
            # 180 ms after an event at 0.4 s is late; heard at 0.5 s it passed as 100 ms. The
            # offset is measured in 5 ms hops, and AAC spreads the click's attack into the hop
            # before it, so it reads 175 or 180 ms
            found = [d["message"] for d in checks.av_sync(gapped, [{"t": 0.4, "id": "x"}])]
            self.assertIn(found, (["sound for 'x' is 175 ms late"], ["sound for 'x' is 180 ms late"]), ext)

    def test_a_sound_exactly_at_a_limit_is_in_sync(self):
        # GPT review R3-F6: 1 x 0.005 - 0.05 is -0.045000000000000005 in floating point, which
        # fell outside the 45 ms lead though the sound is exactly 45 ms early
        self.assertEqual(checks._pair([(0, 0.05)], [1], 0.005, -0.045, 0.125), {0: 1})
        self.assertEqual(checks._pair([(0, 0.145)], [54], 0.005, -0.045, 0.125), {0: 54})    # 125 ms late
        self.assertEqual(checks._pair([(0, 1.0)], [191], 0.005, -0.045, 0.125), {0: 191})
        self.assertEqual(checks._pair([(0, 0.05)], [0], 0.005, -0.045, 0.125), {})           # 50 ms early
        self.assertEqual(checks._pair([(0, 0.145)], [55], 0.005, -0.045, 0.125), {})         # 130 ms late

    def test_av_sync_without_a_sound_track(self):
        # a film with no sound module is muxed picture-only: each sounding event is reported, not a crash
        mp4 = os.path.join(self.dir, "silent.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=64x64:rate=10:duration=1",
                        "-pix_fmt", "yuv420p", mp4], check=True)
        found = checks.av_sync(mp4, [{"t": 0.5, "id": "x"}])
        self.assertEqual([d["message"] for d in found], ["no sound for 'x': the film has no sound track"])


class TestRenderKeys(unittest.TestCase):
    """The shot cache key follows every local import, and nothing else."""

    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.root = os.path.join(self.base, "V40")   # fonts are served from the sibling V18
        files = {
            "node_modules/three/package.json": '{"version": "0.187.0"}',
            "library/vs.js": "import './vsdep.js';\nexport const v = 1;", "library/vsdep.js": "export const d = 1;",
            "library/base.css": "@font-face { src: url(/fonts/F.ttf); }\nbody { background: url('data:image/png;base64,AA'); }",
            "../V18/fonts/F.ttf": "font",
            "library/x.js": "export const x = 1;",
            "scenes/lib.js": "import * as THREE from 'three';\nimport { x } from '/library/x.js';\nimport '/three-addons/a.js';\nexport const y = x;",
            "scenes/a.js": "import { y } from './lib.js';\nexport default {};",
            "scenes/other.js": "export default {};",
        }
        for rel, src in files.items():
            os.makedirs(os.path.join(self.root, os.path.dirname(rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(src)
        self.film = {"format": "square", "fps": 30}
        self.shot = {"id": "a", "scene": "scenes/a.js", "duration": 1, "params": {"t0": 0}}

    def tearDown(self):
        shutil.rmtree(self.base)

    def edit(self, rel, src):
        with open(os.path.join(self.root, rel), "w") as f:
            f.write(src)

    def test_dependencies(self):
        self.assertEqual(render.dependencies(self.root, "scenes/a.js"),
                         ["../V18/fonts/F.ttf", "library/base.css", "library/vs.js", "library/vsdep.js", "library/x.js",
                          "scenes/a.js", "scenes/lib.js"])

    def test_key_covers_fonts_the_runtime_and_the_browser(self):
        k0 = render.shot_key(self.root, self.film, self.shot, "draft")
        self.edit("../V18/fonts/F.ttf", "another font")
        k1 = render.shot_key(self.root, self.film, self.shot, "draft")
        self.edit("library/vsdep.js", "export const d = 2;")
        k2 = render.shot_key(self.root, self.film, self.shot, "draft")
        real = render.browser_version
        render.browser_version = lambda: "playwright 9.9.9; chromium bundled"
        try:
            k3 = render.shot_key(self.root, self.film, self.shot, "draft")
        finally:
            render.browser_version = real
        self.assertEqual(len({k0, k1, k2, k3}), 4)

    def test_key_covers_the_encoder_quality(self):
        self.assertNotEqual(render.shot_key(self.root, self.film, self.shot, "draft", crf=12),
                            render.shot_key(self.root, self.film, self.shot, "draft", crf=20))

    def test_key_changes_with_a_dependency_or_params_only(self):
        k0 = render.shot_key(self.root, self.film, self.shot, "draft")
        self.edit("scenes/other.js", "export default { changed: true };")
        self.assertEqual(render.shot_key(self.root, self.film, self.shot, "draft"), k0)
        self.edit("library/x.js", "export const x = 2;")
        k1 = render.shot_key(self.root, self.film, self.shot, "draft")
        self.assertNotEqual(k1, k0)
        self.assertNotEqual(render.shot_key(self.root, self.film, {**self.shot, "params": {"t0": 1}}, "draft"), k1)
        self.assertNotEqual(render.shot_key(self.root, self.film, self.shot, "final"), k1)

    def test_a_zero_s_sign_is_dropped_for_the_key_and_the_scene_alike(self):
        # GPT review R17-F4: the renderer writes the params into the page with JSON.stringify,
        # which writes -0 as 0, so a scene given -0.0 saw 0 while the key kept the sign apart
        signed = {"example": -0.0, "list": [-0.0, 1.5, {"deep": -0.0}]}
        shown = render.canonical_params(signed)
        self.assertEqual(json.dumps(shown, sort_keys=True), '{"example": 0.0, "list": [0.0, 1.5, {"deep": 0.0}]}')
        self.assertEqual(math.copysign(1, shown["example"]), 1.0)
        self.assertEqual(render.shot_key(self.root, self.film, {**self.shot, "params": signed}, "draft"),
                         render.shot_key(self.root, self.film, {**self.shot, "params": {"example": 0.0, "list": [0.0, 1.5, {"deep": 0.0}]}}, "draft"))
        # what has no signed zero keeps its key: the params are written as before
        for p in ({}, {"t0": 1, "b": [1.5, {"z": 0, "a": -2.0}], "s": "x", "n": None, "f": False}, {"x": 0.0, "y": 0}):
            self.assertEqual(json.dumps(render.canonical_params(p), sort_keys=True), json.dumps(p, sort_keys=True))
        self.assertNotEqual(render.shot_key(self.root, self.film, {**self.shot, "params": {"x": 0}}, "draft"),
                            render.shot_key(self.root, self.film, {**self.shot, "params": {"x": 1e-300}}, "draft"))

    @unittest.skipUnless(HAVE_NODE, "needs node")
    def test_the_page_hands_the_scene_its_params_as_they_were_given(self):
        # GPT review R18-F2: the renderer wrote the params into the page's script as an object
        # literal. A caption "</script>" ended the script there, so the scene never mounted,
        # and a key "__proto__" set the object's prototype, so the scene did not see it. The page
        # is checked here as HTML reads it: its module runs to the first end of a script, and the
        # params are what its own line gives (the render test checks them in Chromium)
        probe = ("const { shell } = await import(process.argv[2]); const params = JSON.parse(process.argv[3]);"
                 "const page = shell({ params, width: 4, height: 4, fps: 30, scale: 1, scene: 's.js' });"
                 "const open = '<script type=\"module\">'; const start = page.indexOf(open) + open.length;"
                 "const body = page.slice(start, start + page.slice(start).search(/<\\/script[\\s/>]/i));"
                 "const line = body.split('\\n').find(l => l.startsWith('const params = '));"
                 "const got = (0, eval)('(' + line.slice('const params = '.length).replace(/;$/, '') + ')');"
                 "console.log(JSON.stringify({ whole: body.trimEnd().endsWith('});'), hidden: /<!--|<script/i.test(body),"
                 " got, keys: Object.keys((got.labels) || {}) }));")
        script = os.path.join(ROOT, "studio", "renderer.mjs")
        for params in ({"caption": "</script>"}, {"labels": {"__proto__": "a"}}, {"c": "<!--<script>x</SCRIPT >"},
                       {"t0": 0, "a": [1.5, {"b": None, "s": "a < b"}]}):
            with self.subTest(params=params):
                # the first argument is not the renderer, so importing it runs no render
                out = subprocess.run(["node", "--input-type=module", "-e", probe, "-", script, json.dumps(params)],
                                     capture_output=True, text=True, timeout=60)
                self.assertEqual(out.returncode, 0, out.stderr)
                seen = json.loads(out.stdout)
                self.assertEqual((seen["whole"], seen["hidden"], seen["got"]), (True, False, params))
                if "labels" in params:
                    self.assertEqual(seen["keys"], ["__proto__"])

    @unittest.skipUnless(HAVE_NODE, "needs node")
    def test_the_page_imports_a_scene_whatever_its_file_is_called(self):
        # GPT review R19-F4: the scene's path was written into the page's script as it was, so
        # a valid scene named director's-cut.js ended the string, and the page's script was a
        # SyntaxError. The page is checked as HTML and Node read it, and its import is followed
        # through the page server's own routes to the file
        probe = ("const { shell, resolveUrl } = await import(process.argv[2]); const fs = await import('node:fs');"
                 "const scene = process.argv[3], root = process.argv[4];"
                 "const page = shell({ params: {}, width: 4, height: 4, fps: 30, scale: 1, scene });"
                 "const open = '<script type=\"module\">'; const start = page.indexOf(open) + open.length;"
                 "const body = page.slice(start, start + page.slice(start).search(/<\\/script[\\s/>]/i));"
                 "const file = process.argv[5]; fs.writeFileSync(file, body);"
                 "const line = body.split('\\n').find(l => l.startsWith('import('));"
                 "const spec = (0, eval)(line.slice('import('.length, line.lastIndexOf(')')));"
                 "const url = new URL(spec, 'http://127.0.0.1:1/');"
                 "console.log(JSON.stringify({ hidden: /<!--|<script/i.test(body), spec, url: url.href,"
                 " file: resolveUrl({ root, routes: { '/library/': 'library' } }, url.pathname) }));")
        script = os.path.join(ROOT, "studio", "renderer.mjs")
        for name in ("director's-cut.js", 'say "hi".js', "a b#c?d%41&e.js", "x<!--y<script>.js", "back\\slash`${x}`.js",
                     "café/é's.js", "scenes/a.js"):
            with self.subTest(name=name):
                where = os.path.join(self.base, "named")
                path = os.path.join(where, name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write("export default { setup() { return { render() { return {}; } }; } };\n")
                body = os.path.join(self.base, "body.mjs")
                out = subprocess.run(["node", "--input-type=module", "-e", probe, "-", script, name, where, body],
                                     capture_output=True, text=True, timeout=60)
                self.assertEqual(out.returncode, 0, out.stderr)
                seen = json.loads(out.stdout)
                self.assertFalse(seen["hidden"])
                self.assertEqual(seen["file"], path)
                self.assertEqual(urllib.parse.urlsplit(seen["url"]).path, seen["spec"])   # no query or fragment
                check = subprocess.run(["node", "--check", body], capture_output=True, text=True, timeout=60)
                self.assertEqual(check.returncode, 0, check.stderr)

    def test_a_scene_under_a_route_of_the_renderer_is_refused(self):
        # GPT review R20-F4: a valid scene saved as fonts/intro.js was taken and hashed, but the
        # page's server serves /fonts/ from V18's fonts, so Chromium could not import it and the
        # render failed after its attempt was spent
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        self.assertEqual(set(filmlib.ROUTED), {p.strip("/") for p in render.ROUTES})
        for where in ("fonts/intro.js", "three/intro.js", "three-addons/x/intro.js", "./fonts/intro.js"):
            with self.subTest(where):
                put(os.path.normpath(where), "export default {};")
                errs = filmlib.validate({**self.film, "shots": [{**self.shot, "scene": where}]}, self.root)
                self.assertTrue(any("serves from elsewhere" in e for e in errs), errs)
                with self.assertRaisesRegex(ValueError, "serves from elsewhere"):
                    render.sources(self.root, where)
        # a folder whose name only starts like a route's, or holds one deeper, is the scene's own
        for where in ("fontsy/intro.js", "scenes/fonts/intro.js", "Fonts2/intro.js"):
            with self.subTest(where):
                put(where, "export default {};")
                errs = filmlib.validate({**self.film, "shots": [{**self.shot, "scene": where}]}, self.root)
                self.assertFalse(any("serves from elsewhere" in e for e in errs), errs)
                self.assertIn(where, render.sources(self.root, where))
        # a file a scene reaches under a route's folder is the route's file, as the page fetches
        # it, however the import spells it (GPT's review R21-F1 replaced R20-F4's refusal of it)
        put("fonts/helper.js", "export const h = 'V40';")
        put("../V18/fonts/helper.js", "export const h = 'V18';")
        for spec in ("../fonts/helper.js", "/scenes/../fonts/helper.js", "/fonts/helper.js"):
            put("scenes/uses.js", f"import {{ h }} from '{spec}';\nexport default {{}};")
            got = render.sources(self.root, "scenes/uses.js")
            self.assertIn(os.path.join("..", "V18", "fonts", "helper.js"), got, spec)
            self.assertNotIn(os.path.join("fonts", "helper.js"), got, spec)
        put("scenes/routed.js", "import '/fonts/F.ttf';\nexport default {};")
        self.assertIn(os.path.join("..", "V18", "fonts", "F.ttf"), render.sources(self.root, "scenes/routed.js"))

    @unittest.skipUnless(HAVE_NODE, "needs Node")
    def test_an_import_is_followed_as_the_browser_resolves_it(self):
        # GPT review R21-F1: /three/../scenes/helper.js began with /three/, so the scanner took it
        # for three.js and left it out, while Chromium fetched /scenes/helper.js; the snapshot lacked
        # it and the render failed after its attempt
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        put("scenes/helper.js", "export const color = 1;")
        helper = os.path.join("scenes", "helper.js")
        for spec in ("/three/../scenes/helper.js", "/three-addons/x/../../scenes/helper.js", "/three/%2e%2e/scenes/helper.js",
                     "/three/.%2E/scenes/helper.js", "./helper.js", "../scenes/./helper.js", "/scenes/helper.js?v=2",
                     "./helper.js#x", "/scenes/%68elper.js", "/fonts/../scenes/helper.js"):
            with self.subTest(spec):
                put("scenes/uses.js", f"import {{ color }} from '{spec}';\nexport default {{}};")
                self.assertIn(helper, render.sources(self.root, "scenes/uses.js"))
        # still three.js after the dots, and so keyed by its version
        for spec in ("/scenes/../three/three.module.js", "/three/./addons.js"):
            with self.subTest(spec):
                put("scenes/uses.js", f"import '{spec}';\nexport default {{}};")
                plain = set(render.sources(self.root, "scenes/other.js")) - {"scenes/other.js"}
                self.assertEqual(set(render.sources(self.root, "scenes/uses.js")), plain | {"scenes/uses.js"})
        # above the root, or a % the server cannot decode: refused
        for spec in ("/../escape.js", "/three/../../escape.js", "/scenes/%zz.js"):
            with self.subTest(spec):
                put("scenes/uses.js", f"import '{spec}';\nexport default {{}};")
                with self.assertRaises(ValueError):
                    render.sources(self.root, "scenes/uses.js")
        # the addresses as the browser and the page server make them
        self.assertEqual(render._url_path("../a b/c.js", "/scenes/x.js"), "/a%20b/c.js")
        self.assertEqual(render._url_path("./", "/scenes/x.js"), "/scenes/")
        self.assertEqual(render._url_path("..", "/scenes/sub/x.js"), "/scenes/")
        self.assertEqual(render.address("caf\u00e9/a b#.js"), "/caf%C3%A9/a%20b%23.js")
        if HAVE_NODE:                       # and as Node's URL parser, the browser's standard, makes them
            cases = [("/three/../scenes/helper.js", "/scenes/x.js"), ("/three/%2e%2e/a.js", "/s/x.js"), ("/three/.%2E/a.js", "/s/x.js"),
                     ("../a b/c.js", "/scenes/x.js"), ("./", "/scenes/x.js"), ("..", "/scenes/sub/x.js"), (".\\h.js", "/s/x.js"),
                     ("./h.js?v=1#f", "/s/x.js"), ("./caf\u00e9 \"q\"<>`{}.js", "/s/x.js"), ("./%41%zz.js", "/s/x.js"),
                     ("/a/./b/../c/.", "/s/x.js"), ("./h.js", "/caf%C3%A9/x%20y.js")]
            probe = "console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([s, b]) => new URL(s, 'http://h' + b).pathname)))"
            out = subprocess.run(["node", "-e", probe, json.dumps(cases)], capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual([render._url_path(s, b) for s, b in cases], json.loads(out.stdout))

    def test_a_module_reached_by_two_addresses_has_its_imports_followed_from_each(self):
        # GPT review R22-F1: the scanner kept one visit per file, but the browser loads a module
        # once per address and resolves its relative imports from each. /scenes/lib%2Fm.js is
        # the file scenes/lib/m.js to the page's server, which decodes the %2F, but its imports
        # resolve from /scenes/, so its ./palette.js is scenes/palette.js; the key and the
        # snapshot had only scenes/lib/palette.js
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        put("scenes/lib/m.js", "import { c } from './palette.js';\nexport const m = c;")
        put("scenes/lib/palette.js", "export const c = 'lib';")
        put("scenes/palette.js", "export const c = 'scenes';")
        put("scenes/aliased.js", "import '/scenes/lib/m.js';\nimport '/scenes/lib%2Fm.js';\nexport default {};")
        got = render.sources(self.root, "scenes/aliased.js")
        for rel in ("scenes/lib/m.js", "scenes/lib/palette.js", "scenes/palette.js"):
            self.assertIn(os.path.normpath(rel), got, rel)
        # and two files that are one by a symlink, each with its own neighbour
        os.makedirs(os.path.join(self.root, "scenes", "two"))
        os.symlink(os.path.join(self.root, "scenes", "lib", "m.js"), os.path.join(self.root, "scenes", "two", "m.js"))
        put("scenes/two/palette.js", "export const c = 'two';")
        put("scenes/both.js", "import '/scenes/lib/m.js';\nimport '/scenes/two/m.js';\nexport default {};")
        got = render.sources(self.root, "scenes/both.js")
        for rel in ("scenes/lib/m.js", "scenes/lib/palette.js", "scenes/two/m.js", "scenes/two/palette.js"):
            self.assertIn(os.path.normpath(rel), got, rel)
        # spelled two ways that resolve to one address: one module, as the browser has it
        put("scenes/once.js", "import '/scenes/lib/m.js';\nimport '/scenes/lib/./m.js';\nexport default {};")
        self.assertNotIn(os.path.join("scenes", "two", "palette.js"), render.sources(self.root, "scenes/once.js"))
        # a folder that links to itself gives the browser endless addresses; refused, not hung
        from unittest import mock
        os.makedirs(os.path.join(self.root, "scenes", "loop"))
        os.symlink(os.path.join(self.root, "scenes", "loop"), os.path.join(self.root, "scenes", "loop", "loop"))
        put("scenes/loop/a.js", "import './loop/a.js';\nexport default {};")
        with mock.patch.object(render, "MAX_MODULES", 20), self.assertRaisesRegex(ValueError, "more than 20"):
            render.sources(self.root, "scenes/loop/a.js")

    def test_a_name_with_quotes_or_spaces_is_read_as_its_language_quotes_it(self):
        # GPT review R22-F3: a module artist's-palette.js imported in double quotes was read as
        # "artist", and url("paper texture.png") in a stylesheet was missed, so Chromium asked for
        # an image the snapshot lacked and the render failed
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
                f.write(text)
        names = {"artist's-palette.js": '"./artist\'s-palette.js"', 'say "hi".js': "'./say \\\"hi\\\".js'",
                 "it's.js": "'./it\\'s.js'", "da.js": "'./d\\u0061.js'", "caf\u00e9.js": '"./caf\\u{e9}.js"',
                 "plain.js": "'./plain.js'"}
        for name, literal in names.items():
            with self.subTest(name):
                put(f"scenes/{name}", "export const c = 1;")
                put("scenes/uses.js", f"import {{ c }} from {literal};\nimport({literal});\nexport default {{}};")
                self.assertIn(os.path.join("scenes", name), render.sources(self.root, "scenes/uses.js"))
        put("library/paper texture.png", "png")
        put("library/x'y.png", "png")
        put("library/caf\u00e9.png", "png")
        put("library/more.css", "body { color: red; }")
        put("library/base.css", "@font-face { src: url(/fonts/F.ttf); }\n"
                                "body { background: url(\"paper texture.png\"), url( 'x\\'y.png' ), url(caf\\e9 .png); }\n"
                                "@import \"more.css\";\ndiv { background: url('data:image/png;base64,AA'); }")
        got = render.sources(self.root, "scenes/other.js")
        for name in ("paper texture.png", "x'y.png", "caf\u00e9.png", "more.css"):
            self.assertIn(os.path.join("library", name), got, name)
        self.assertIn(os.path.join("..", "V18", "fonts", "F.ttf"), got)
        self.assertEqual(render._css_unescape("a\\20 b\\\nc\\\"d"), 'a bc"d')
        self.assertEqual(render._js_unescape("a\\x41\\u0042\\u{43}\\'\\\\"), "aABC'\\")

    def test_an_import_is_read_as_javascript_reads_it(self):
        # GPT review R23-F1: an import with a comment before its string was missed, so Chromium
        # asked for helper.js and the snapshot answered 404; and an import inside a comment was
        # followed, so a scene that renders was refused for a file that does not exist. R23-F3:
        # an escaped pair of surrogates, \\uD83D\\uDE00, was kept as two lone code points
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
                f.write(text)
        put("scenes/helper.js", "export const color = 1;")
        put("scenes/uses.js", "import { color } from /* palette */ './helper.js';\n// import './nonexistent.js';\n"
                              "/* import './gone.js'; */\nexport default { s: \"import './nope.js'\", r: /import '.\\/no.js'/ };")
        got = render.sources(self.root, "scenes/uses.js")
        self.assertIn(os.path.join("scenes", "helper.js"), got)
        put("scenes/\U0001f600.js", "export const e = 1;")
        put("scenes/emoji.js", "import { e } from './\\uD83D\\uDE00.js';\nexport default {};")
        self.assertIn(os.path.join("scenes", "\U0001f600.js"), render.sources(self.root, "scenes/emoji.js"))
        modules = [
            "import { color } from /* palette */ './helper.js';",
            "// import './nonexistent.js';\nexport default {};",
            "/* import './a.js' */ const s = \"import './b.js'\"; const t = `import './c.js'`; export default s + t;",
            "const r = /import '.\\/d.js'/g; const q = 4 / 2 / 1; import x from './after.js'; export default [r, q, x];",
            "export { a as b } from \"./e.js\"; export * as ns from './n.js'; export * from './star.js';",
            "import j from './d.json' with { type: 'json' }; export default j;",
            "import d, * as all from './\\uD83D\\uDE00.js'; import { 'odd name' as o } from \"./it's.js\"; export default [d, all, o];",
            "const o = { import: 1 }; const p = o.import; const u = import.meta.url; export default [p, u, `${ `${1}` }`];",
            "import './side.js'\nimport\n  { k }\n  from\n  './split.js'\nexport default k;",
            "label: { break label; } const re2 = (1) / 2; const re3 = [1] / 2; export const f = () => import('./dyn.js');",
            "export default class { m() { return /} import 'x.js'/; } }; import y from './y.js';",
        ]
        node = subprocess.run(["node", "--no-warnings", "--experimental-vm-modules", "--input-type=module", "-e",
                               "import vm from 'node:vm'; import fs from 'node:fs';"
                               "const s = JSON.parse(fs.readFileSync(0, 'utf8'));"
                               "console.log(JSON.stringify(s.map(x => { const m = new vm.SourceTextModule(x);"
                               " return m.moduleRequests ? m.moduleRequests.map(r => r.specifier) : m.dependencySpecifiers; })));"],
                              input=json.dumps(modules), capture_output=True, text=True, timeout=60) if HAVE_NODE else None
        if node is not None:
            self.assertEqual(node.returncode, 0, node.stderr)
            self.assertEqual([imports.js_specs(m, dynamic=False) for m in modules], json.loads(node.stdout))
        self.assertEqual(imports.js_specs(modules[9]), ["./dyn.js"])
        self.assertEqual(imports.js_specs("const x = import(`./t.js`); const y = import(`./${n}.js`); import(a);"), ["./t.js"])

    def test_a_stylesheet_address_is_read_as_css_reads_it(self):
        # GPT review R23-F2: URL("paper texture.png"), which CSS takes as url(), was missed, so
        # Chromium asked for the image and the snapshot answered 404
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
                f.write(text)
        for name in ("paper texture.png", "a.png", "b.png", "c.png", "d.png", "e.css", "f.png", "g.png"):
            put(f"library/{name}", "x")
        put("library/base.css", "@font-face { src: url(/fonts/F.ttf); }\n"
                                "body { background-image: URL(\"paper texture.png\"); }\n"
                                "p { background: Url( a.png ) , uRl('b.png'); }\n"
                                "/* url(gone.png) */ q { content: \"url(nope.png)\"; }\n"
                                "@IMPORT 'e.css'; i { background: image-set(\"c.png\" 1x, url(d.png) 2x); }\n"
                                "j { background: -webkit-image-set('f.png' 1x); } k { background: u\\72l(g.png); }")
        got = render.sources(self.root, "scenes/other.js")
        for name in ("paper texture.png", "a.png", "b.png", "c.png", "d.png", "e.css", "f.png", "g.png"):
            self.assertIn(os.path.join("library", name), got, name)
        self.assertEqual(imports.css_specs("a { content: 'url(x.png)'; } /* @import 'y.css'; */ b { x: y }"), [])
        self.assertEqual(imports.css_specs("@import url(\"z.css\") screen; @import 'w.css' print;"), ["z.css", "w.css"])

    @unittest.skipUnless(HAVE_NODE, "needs Node")
    def test_a_module_is_read_by_v8_and_a_stylesheet_by_css_rules(self):
        # GPT review R24-F1: x++ / 2, a division after a property named of and after an object
        # literal were read as regular expressions, and the import after them was missed; a
        # regular expression after if (...) was read as holding an import. R24-F2: import from
        # from './helper.js', an import after U+2003, a hashbang holding import-like text and an
        # import of 2,001 names were misread. R24-F3: a line continuation with CRLF ended a string.
        # R24-F4: url("a.png" /* ) */) ended at the comment's ")", so image-set's "b.png" was missed,
        # and a no-break space after a hex escape was taken away
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        put("scenes/helper.js", "export const color = 1;")
        helper = os.path.join("scenes", "helper.js")
        modules = {"x++ / 2": "let x = 2;\nx++ / 2; import './helper.js';",
                   "a property named of": "const o = { of: 4 }; o.of / 2; import './helper.js';",
                   "an object literal": "const a = ({}) / 2; import './helper.js';",
                   "import from from": "import from from './helper.js';",
                   "after U+2003": "\u2003import './helper.js';",
                   "2,001 names": "import { " + ", ".join(f"color as a{k}" for k in range(2001)) + " } from './helper.js';",
                   "a CRLF continuation": "import './hel\\\r\nper.js';\r\nexport default 1;\r\n"}
        for name, text in modules.items():
            with self.subTest(name):
                put("scenes/uses.js", text + "\nexport const scene = {};")
                self.assertIn(helper, render.sources(self.root, "scenes/uses.js"))
        for name, text in {"a regular expression after if": "let a = 1, s = '';\nif (a) /import '.\\/gone.js'/.test(s);",
                           "a hashbang": "#!/usr/bin/env node import './gone.js'\nexport default 1;"}.items():
            with self.subTest(name):
                put("scenes/uses.js", text)
                self.assertNotIn(os.path.join("scenes", "gone.js"), render.sources(self.root, "scenes/uses.js"))
        # a module V8 cannot parse, the browser cannot load: refused, naming it
        put("scenes/broken.js", "import { from './helper.js';")
        with self.assertRaisesRegex(ValueError, "broken.js: a module the browser cannot load"):
            render.sources(self.root, "scenes/broken.js")
        # a literal dynamic import is followed where its file exists, and left out where it does not
        put("scenes/dyn.js", "export const f = () => [import('./helper.js'), import('./not-there.js')];")
        got = render.sources(self.root, "scenes/dyn.js")
        self.assertIn(helper, got)
        self.assertNotIn(os.path.join("scenes", "not-there.js"), got)
        self.assertEqual(imports.js_dynamic("x++ / 2; import(`./a.js`); import('./b.js', { with: {} }); import(c);"),
                         ["./a.js", "./b.js"])
        # stylesheets, as CSS tokenizes them
        for name in ("a.png", "b.png", "paper.png", "caf\u00e9\u00a0x.png"):
            put(f"library/{name}", "x")
        put("library/base.css", "@font-face { src: url(/fonts/F.ttf); }\r\n"
                                "p { background: image-set(\n  url(\"a.png\" /* ) */) 1x,\n  \"b.png\" 2x\n); }\r\n"
                                "q { background: url(\"pa\\\r\nper.png\"); } r { background: url(caf\\e9\u00a0x.png); }")
        got = render.sources(self.root, "scenes/other.js")
        for name in ("a.png", "b.png", "paper.png", "caf\u00e9\u00a0x.png"):
            self.assertIn(os.path.join("library", name), got, name)
        self.assertEqual(imports.css_specs("a { b: url(x y.png); c: url(ok.png) }"), ["ok.png"])     # a bad url is no address
        self.assertEqual(imports.css_unescape("\\e9 x\\e9\u00a0y\\41\r\nz"), "\u00e9x\u00e9\u00a0yAz")

    @unittest.skipUnless(HAVE_NODE, "needs Node")
    def test_a_scene_that_renders_is_not_refused_for_its_addresses(self):
        # GPT review R25: each scene rendered in Chromium from its own folder, and the scanner
        # missed a file it loads (F1, F4) or refused it for one it never loads (F2, F3, F6, F7)
        def put(rel, text, mode="w"):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), mode, **({} if "b" in mode else {"encoding": "utf-8", "newline": ""})) as f:
                f.write(text)
        put("scenes/helper.mjs", "export default 42;")
        helper = os.path.join("scenes", "helper.mjs")
        # F1: a dynamic import's argument in parentheses of its own, and a no-break space before (
        for name, text in {"parentheses": "export default { setup: async () => (await import(('./helper.mjs'))).default };",
                           "a no-break space": "export default { setup: async () => (await import\u00a0('./helper.mjs')).default };"}.items():
            with self.subTest(name):
                put("scenes/uses.js", text)
                self.assertIn(helper, render.sources(self.root, "scenes/uses.js"))
        # F4: a static import with an escaped line feed in its name, which the URL parser takes away
        put("scenes/uses.js", "import answer from './hel\\nper.mjs';\nexport default { answer };")
        self.assertIn(helper, render.sources(self.root, "scenes/uses.js"))
        # F2: an "import" read in a regular expression reaches a file that exists and imports one
        # that does not; the page never loads either, so neither stops the scene
        put("scenes/unrelated.js", "import './gone.js';\nexport const u = 1;")
        put("scenes/uses.js", "let a = 1, s = '';\nif (a) /x/.test(s), import('./unrelated.js').catch(() => 0);\n"
                              "const r = [/import('.\\/unrelated.js')/];\nexport default { r };")
        render.sources(self.root, "scenes/uses.js")                          # no refusal
        put("scenes/bad.js", "this is not javascript (")
        put("scenes/uses.js", "export const f = () => import('./bad.js');\nexport default {};")
        render.sources(self.root, "scenes/uses.js")                          # a module only a dynamic import reaches
        put("scenes/static.js", "import './bad.js';\nexport default {};")
        with self.assertRaisesRegex(ValueError, "bad.js"):                     # a static one must load
            render.sources(self.root, "scenes/static.js")
        # F6: a byte-order mark before a hashbang
        put("scenes/bom.js", "\ufeff#!/usr/bin/env node\nimport './helper.mjs';\nexport default {};".encode("utf-8"), "wb")
        got = render.sources(self.root, "scenes/bom.js")
        self.assertIn(helper, got)
        self.assertTrue(got[os.path.join("scenes", "bom.js")].startswith(b"\xef\xbb\xbf"))   # hashed as it is
        # F3 and F7: a bare url with a backslash and a line feed is a bad url, no address; a place
        # in the document and a scheme in capitals are no files
        put("library/ok.png", "x")
        put("library/base.css", "@font-face { src: url(/fonts/F.ttf); }\na { background: url(foo\\\nbar.png); }\n"
                                "#stage { filter: url(#blur); } b { background: url(DATA:image/png;base64,AA), url(ok.png); }\n"
                                "c { background: url(  ); }")
        got = render.sources(self.root, "scenes/other.js")
        self.assertIn(os.path.join("library", "ok.png"), got)
        self.assertNotIn(os.path.join("library", "foo"), got)
        # a module specifier is an address only from /, ./ or ../; .\\x is bare, as the browser has it
        self.assertIsNone(render._local(".\\helper.mjs", "scenes/a.js", "/scenes/a.js", self.root))
        self.assertIsNone(render._local(".helper.mjs", "scenes/a.js", "/scenes/a.js", self.root))
        self.assertEqual(render._url_path(" ./hel\tp\ner.mjs ", "/scenes/a.js"), "/scenes/helper.mjs")

    def test_a_scene_is_not_refused_for_bytes_or_rules_the_browser_reads_its_own_way(self):
        # GPT review R26: each scene rendered in Chromium from its own folder, and dependency
        # collection failed or refused it (F1 to F5)
        from unittest import mock
        def put(rel, data):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "wb") as f:
                f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        put("scenes/helper.mjs", "export default 42;")
        helper = os.path.join("scenes", "helper.mjs")
        # F1: after ")", a regular expression holding an "import" with an escape past U+10FFFF
        regex = "while(false) /import('\\u{110000}')/.test('');\n"
        put("scenes/uses.js", regex + "export default {};")
        render.sources(self.root, "scenes/uses.js")                          # no ValueError
        self.assertEqual(imports.js_dynamic(regex), [])                         # the walk never fails
        # dynamic imports are read by acorn, which knows a regular expression: the walk took
        # /import('./gone.js')/ for an import
        self.assertEqual(imports.js_dynamic("while(false) /import('.\\/gone.js')/.test('');"), ["./gone.js"])
        self.assertEqual(imports.module_imports(["while(false) /import('.\\/gone.js')/.test(''); import(('./a.js'));"
                                                 "import(`./b.js`); import(`./${x}.js`);"]),
                         [([], ["./a.js", "./b.js"])])
        # where acorn cannot read a module, the walk stands in
        imports._READ.clear()
        with mock.patch.object(imports, "_node", lambda items: [{"text": i["js"], "imports": [], "dynamic": None} for i in items]):
            self.assertEqual(imports.module_imports(["import('./c.js');"]), [([], ["./c.js"])])
        imports._READ.clear()
        # F2: a byte that is not UTF-8, in a module the page loads, in one only a dynamic import
        # reaches, and in a stylesheet; the bytes are hashed as they are
        put("scenes/latin.js", b"// caf\xff\nexport default 1;")
        put("scenes/uses.js", b"import './helper.mjs'; // \xff\nexport const f = () => import('./latin.js');\nexport default {};")
        got = render.sources(self.root, "scenes/uses.js")
        self.assertIn(helper, got)
        self.assertIn(os.path.join("scenes", "latin.js"), got)
        self.assertIn(b"\xff", got[os.path.join("scenes", "uses.js")])
        put("library/ok.png", "x")
        put("library/caf\u00e9.png", "x")
        put("library/foo\ufffd.png", "x")
        put("library/base.css", b"/* \xff */ a { background: url(ok.png); }")
        self.assertIn(os.path.join("library", "ok.png"), render.sources(self.root, "scenes/other.js"))
        # a stylesheet's @charset is read, as the browser reads it: one that is not UTF-8, with
        # bytes past ASCII, by Chromium itself (GPT's review R28-F2)
        put("library/base.css", b'@charset "windows-1252";\nb { background: url(caf\xe9.png); }')
        if chromium_launches():
            self.assertIn(os.path.join("library", "caf\u00e9.png"), render.sources(self.root, "scenes/other.js"))
        else:
            with self.assertRaisesRegex(RuntimeError, "Chromium"):
                render.sources(self.root, "scenes/other.js")
        self.assertEqual(imports.read([("css", b'@charset "utf-16";\n\xc3\xa9', ("=utf-8",))]),
                         [('@charset "utf-16";\n\u00e9', ("=utf-8",))])
        # F3: an escaped ")" in a bad url, a control character in a bare url, and a url( string
        # followed by anything but ")" give no address; a comment before the ")" is fine
        self.assertEqual(imports.css_specs("a { b: url(bad url\\) url(gone3.png)); c: url(gone2\x01.png); "
                                           "d: url(\"gone1.png\" junk); f: url(\"ok.png\" /* c */ ) }"),
                         ["ok.png"])
        self.assertEqual(imports.css_specs("e { b: url(\"gone4.png\n\") }"), [])     # a line end: a bad string
        # F4: U+0000 is U+FFFD before the tokens, as the browser fetches it
        self.assertEqual(imports.css_specs("a { b: url(foo\x00.png) }"), ["foo\ufffd.png"])
        put("library/base.css", "a { background: url(foo\x00.png); }")
        self.assertIn(os.path.join("library", "foo\ufffd.png"), render.sources(self.root, "scenes/other.js"))
        # F5: a file a stylesheet names is fetched only when the page draws with it: missing, it is
        # left out, not refused; there, the render stops at the request (renderer.mjs)
        put("library/base.css", "@media print { #stage { background-image: url(missing.png); } }")
        got = render.sources(self.root, "scenes/other.js")
        self.assertNotIn(os.path.join("library", "missing.png"), got)
        # a module the page loads statically and that is missing is still refused
        put("scenes/static.js", "import './gone.js';\nexport default {};")
        with self.assertRaisesRegex(FileNotFoundError, "gone.js"):
            render.sources(self.root, "scenes/static.js")

    def test_a_stylesheet_is_read_in_the_encoding_the_browser_reads_it_in(self):
        # GPT review R27: each scene rendered in Chromium from its own folder and failed from the
        # snapshot, which lacked a file the stylesheet names (F1 to F3)
        def put(rel, data):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "wb") as f:
                f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        def got(css):
            put("library/base.css", css)
            return render.sources(self.root, "scenes/other.js")
        # F1: the Encoding Standard's mappings, as Chromium has them, not Python's codecs of the
        # same names; F2: an @import'd sheet with no @charset takes its importer's encoding. Where
        # Chromium cannot be launched, such a sheet cannot be read, as it cannot be rendered
        put("library/caf\u00e9.png", "x")
        put("library/sub.css", b"b { background: url(caf\xe9.png); }")
        for name, css, image in (("Shift_JIS", b'@charset "shift_jis";\na { background: url(\x87\x40.png); }', "\u2460.png"),
                                 ("GBK", b'@charset "gbk";\na { background: url(\x80.png); }', "\u20ac.png"),
                                 ("an import", b'@charset "windows-1252";\n@import "sub.css";', "caf\u00e9.png")):
            with self.subTest(name):
                put("library/" + image, "x")
                if chromium_launches():
                    self.assertIn(os.path.join("library", image), got(css))
                else:
                    with self.assertRaisesRegex(RuntimeError, "Chromium"):
                        got(css)
        # an ASCII sheet reads alike in every such encoding, and needs no browser; the sheet it
        # imports takes its encoding all the same
        self.assertEqual(imports.read([("css", b'@charset "windows-1252";\n@import "sub.css";', ("=utf-8",))]),
                         [('@charset "windows-1252";\n@import "sub.css";', ("windows-1252", "=utf-8"))])
        self.assertNotIn(os.path.join("library", "caf\u00e9.png"), got(b'@import "sub.css";'))      # from UTF-8: U+FFFD
        # a label of the Encoding Standard's replacement encoding: one U+FFFD, no address
        self.assertEqual(imports.read([("css", b'@charset "iso-2022-kr";\na{b:url(x.png)}', ("=utf-8",))]),
                         [("\ufffd", ("=replacement",))])
        # F3: tokens the end of the sheet closes
        put("library/ok.png", "x")
        self.assertIn(os.path.join("library", "ok.png"), got('body { background-image: url("ok.png"'))
        self.assertEqual(imports.css_specs("a { b: url(ok.png\\"), ["ok.png\ufffd"])     # an escape at the end: U+FFFD
        self.assertEqual(imports.css_specs('@import "x.css\\'), ["x.css"])              # in a string: nothing
        self.assertEqual(imports.css_specs("a { b: url(ok.png"), ["ok.png"])

    @unittest.skipUnless(HAVE_NODE, "needs node")
    def test_a_snapshot_of_a_scene_with_all_its_files_under_root_serves_them(self):
        # GPT review R27-F4: with every file under root, the snapshot's root was dest/., and the
        # renderer, comparing each file it serves with that root, refused library/base.css
        with open(os.path.join(self.root, "library", "base.css"), "w") as f:
            f.write("body { margin: 0; }")                                  # no font from ../V18
        files = render.sources(self.root, "scenes/other.js")
        self.assertFalse(any(rel.startswith("..") for rel in files))
        dest = os.path.join(self.base, "snap")
        snap, routes = render._snapshot(self.root, files, dest)
        self.assertEqual(snap, os.path.normpath(snap))
        probe = ("const { resolveUrl } = await import(process.argv[2]);"
                 "console.log(JSON.stringify(['/library/base.css', '/library/vs.js'].map(p => resolveUrl("
                 "{ root: process.argv[3], routes: JSON.parse(process.argv[4]) }, p))));")
        out = subprocess.run(["node", "--input-type=module", "-e", probe, "-", os.path.join(ROOT, "studio", "renderer.mjs"),
                              snap, json.dumps(routes)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [os.path.join(snap, "library", "base.css"), os.path.join(snap, "library", "vs.js")])

    def test_a_stylesheet_is_decoded_as_chromium_decodes_it(self):
        # GPT review R28: each scene rendered in Chromium from its own folder and failed from the
        # snapshot, which lacked a file the stylesheet names (F1, F2, F5)
        def put(rel, data):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "wb") as f:
                f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        put("library/caf\u00e9.png", "x")
        # F1: Chromium takes no label with white space around it: the sheet is UTF-8
        put("library/base.css", '@charset " windows-1252 ";\nb { background: url(caf\u00e9.png); }')
        self.assertIn(os.path.join("library", "caf\u00e9.png"), render.sources(self.root, "scenes/other.js"))
        # F2: Chromium's own decoders, where Node's differ (windows-1252 80 in Node 20, Big5 FF in
        # Node 24, ISO-8859-16 missing from Node 20)
        cases = [(b'@charset "windows-1252";\na{b:url(\x80.png)}', "a{b:url(\u20ac.png)}"),
                 (b'@charset "big5";\na{b:url(\xff.png)}', "a{b:url(\ufffd.png)}"),
                 (b'@charset "iso-8859-16";\na{b:url(\xa4.png)}', "a{b:url(\u20ac.png)}")]
        for css, want in cases:
            with self.subTest(css=css):
                if chromium_launches():
                    text, enc = imports.read([("css", css, ("=utf-8",))])[0]
                    self.assertEqual(text.split("\n", 1)[1], want)
                else:
                    with self.assertRaisesRegex(RuntimeError, "Chromium"):
                        imports.read([("css", css, ("=utf-8",))])
        # F5: a sheet a module imports as a CSS module is UTF-8 whatever its @charset says, and its
        # @import is not followed
        put("library/theme.css", '@charset "windows-1252";\n@import "gone.css";\na { background: url(caf\u00e9.png); }')
        put("library/gone.css", "b { background: url(never.png); }")
        put("library/never.png", "x")
        put("scenes/mod.js", "import sheet from '../library/theme.css' with { type: 'css' };\nexport default { sheet };")
        got = render.sources(self.root, "scenes/mod.js")
        self.assertIn(os.path.join("library", "caf\u00e9.png"), got)
        self.assertNotIn(os.path.join("library", "gone.css"), got)
        self.assertEqual(imports.css_specs('@import "a.css"; @import url(b.css); x { y: url(c.png) }', at_import=False),
                         ["c.png"])

    def test_the_break_test_scenes_are_read_as_chromium_reads_them(self):
        # The break test of 0e91881: each scene's files are what Chromium fetches from its folder,
        # and the scan refused the scene or left a file out of the snapshot
        from unittest import mock
        def put(rel, data):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "wb") as f:
                f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        put("scenes/helper.mjs", "export default 1;")
        put("scenes/dep.js", "export default 2;")
        # Node 22's V8 is older than Chromium's and refuses a regular expression's modifiers;
        # acorn reads the module then, and its imports are followed, behind a dynamic import too
        put("scenes/uses.js", "const re = /(?i:a)/;\nimport './helper.mjs';\nexport default { re };")
        self.assertIn(os.path.join("scenes", "helper.mjs"), render.sources(self.root, "scenes/uses.js"))
        put("scenes/late.js", "const re = /(?i:a)/;\nimport './dep.js';\nexport default 1;")
        put("scenes/uses.js", "export const f = () => import('./late.js');\nexport default {};")
        self.assertIn(os.path.join("scenes", "dep.js"), render.sources(self.root, "scenes/uses.js"))
        put("scenes/bad.js", "this is not javascript (")
        put("scenes/uses.js", "import './bad.js';\nexport default {};")
        with self.assertRaisesRegex(ValueError, "bad.js"):              # what neither reads is refused
            render.sources(self.root, "scenes/uses.js")
        # the page's own origin, http://vs.local/, is the page's server
        put("scenes/uses.js", "import h from 'http://vs.local/scenes/helper.mjs';\nexport default { h };")
        self.assertIn(os.path.join("scenes", "helper.mjs"), render.sources(self.root, "scenes/uses.js"))
        self.assertIsNone(render._local("http://vs.localhost/x.js", "scenes/a.js", "/scenes/a.js", self.root))
        self.assertIsNone(render._local("https://vs.local/x.js", "scenes/a.js", "/scenes/a.js", self.root))
        # in a stylesheet, ".." at the root stays at the root, as the URL standard has it; a
        # module's import that climbs above the root is still refused
        put("ok.png", "x")
        put("library/base.css", "a { background: url(../../ok.png) }")
        self.assertIn("ok.png", render.sources(self.root, "scenes/other.js"))
        put("scenes/uses.js", "import '../../ok.mjs';\nexport default {};")
        with self.assertRaisesRegex(ValueError, "climbs above"):
            render.sources(self.root, "scenes/uses.js")
        # a string in a custom property may reach an image-set() through var()
        put("library/ok.png", "x")
        put("library/base.css", '#stage { --bg: "ok.png"; background-image: image-set(var(--bg) 1x); }')
        self.assertIn(os.path.join("library", "ok.png"), render.sources(self.root, "scenes/other.js"))
        # a file the page need not load, gone between the look and the read, is left out
        put("library/base.css", "@media print { a { background: url(gone.png) } }")
        real = os.path.isfile
        with mock.patch.object(render.os.path, "isfile", lambda p: True if p.endswith("gone.png") else real(p)):
            self.assertNotIn(os.path.join("library", "gone.png"), render.sources(self.root, "scenes/other.js"))

    def test_a_scene_is_given_from_the_folder_without_dots_or_a_root(self):
        # GPT review R21-F4: with alias -> real/sub, the system read alias/../intro.js as
        # real/intro.js, which validation took, while the key and the page took ".." away first and
        # used intro.js, another file. R21-F5: an absolute path to a scene in V40 passed, and became
        # //project/... in the browser, another host; on Windows C:\\... led outside the snapshot
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        put("intro.js", "export default { name: 'root' };")
        put("real/intro.js", "export default { name: 'real' };")
        os.makedirs(os.path.join(self.root, "real", "sub"))
        os.symlink(os.path.join(self.root, "real", "sub"), os.path.join(self.root, "alias"))
        with open(os.path.join(self.root, "alias", "..", "intro.js")) as f:
            self.assertIn("real", f.read())                                   # the case is as GPT's
        bad = {"alias/../intro.js": '".."', "scenes/../scenes/a.js": '".."', "./x/../scenes/a.js": '".."',
               os.path.join(self.root, "scenes", "a.js"): "absolute"}
        for scene, why in bad.items():
            with self.subTest(scene):
                errs = filmlib.validate({**self.film, "shots": [{**self.shot, "scene": scene}]}, self.root)
                self.assertTrue(any(why in e for e in errs), errs)
                with self.assertRaisesRegex(ValueError, why):
                    render.sources(self.root, scene)
        import ntpath, posixpath
        for scene in ("C:\\project\\V40\\scenes\\intro.js", "C:scenes\\intro.js", "\\\\server\\share\\intro.js",
                      "\\scenes\\intro.js", "scenes\\..\\intro.js", "scenes/../intro.js"):
            with self.subTest(windows=scene):
                self.assertIsNotNone(filmlib.scene_problem(scene, ntpath))
        for scene in ("scenes/intro.js", "./scenes/intro.js", "scenes\\intro.js", "scenes/a..b.js", "alias/intro.js"):
            with self.subTest(fine=scene):
                self.assertIsNone(filmlib.scene_problem(scene, posixpath))
        self.assertIsNone(filmlib.scene_problem("scenes\\intro.js", ntpath))
        self.assertIsNotNone(filmlib.scene_problem("scenes\\..\\intro.js", ntpath))
        self.assertIsNone(filmlib.scene_problem("scenes\\..\\intro.js", posixpath))   # one name on Linux
        # a symlink with no ".." is the file both read
        put("real/sub/s.js", "export default {};")
        errs = filmlib.validate({**self.film, "shots": [{**self.shot, "scene": "alias/s.js"}]}, self.root)
        self.assertFalse([e for e in errs if "scene" in e], errs)
        self.assertIn(os.path.join("alias", "s.js"), render.sources(self.root, "alias/s.js"))

    def test_a_scene_path_reaches_the_page_with_slashes_on_every_system(self):
        # GPT review R20-F5: on Windows, scenes\\intro.js was sent to the page as it was; its
        # backslash, URL-encoded, was part of the file's name, so the scene's import of ./helper.js
        # was fetched from the root, not from scenes
        import ntpath, posixpath
        self.assertEqual(filmlib.scene_path("scenes\\intro.js", ntpath), "scenes/intro.js")
        self.assertEqual(filmlib.scene_path("scenes/./sub\\intro.js", ntpath), "scenes/sub/intro.js")
        self.assertEqual(filmlib.scene_path("scenes/intro.js", ntpath), "scenes/intro.js")
        self.assertEqual(filmlib.scene_path("scenes\\intro.js", posixpath), "scenes\\intro.js")   # a name, on Linux
        self.assertEqual(filmlib.scene_path("./scenes/../scenes/intro.js", posixpath), "scenes/intro.js")
        self.assertEqual(filmlib.routed(filmlib.scene_path("fonts\\intro.js", ntpath)), "fonts")
        probe = ("const { sceneUrl } = await import(process.argv[2]);"
                 "console.log(JSON.stringify(process.argv.slice(3).map(s => new URL('./helper.js', 'http://127.0.0.1:1' + sceneUrl(s)).pathname)));")
        script = os.path.join(ROOT, "studio", "renderer.mjs")
        out = subprocess.run(["node", "--input-type=module", "-e", probe, "-", script, filmlib.scene_path("scenes\\intro.js", ntpath),
                              "scenes\\intro.js"], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), ["/scenes/helper.js", "/helper.js"])     # as sent now, and as before
        # the job and the key name the scene by that address; on this system, as before
        self.assertEqual(render.shot_key(self.root, self.film, {**self.shot, "scene": "./" + self.shot["scene"]}, "draft"),
                         render.shot_key(self.root, self.film, self.shot, "draft"))

    def test_a_param_that_is_not_text_gets_a_message_that_is(self):
        # GPT review R20-F6: params {"\ud800": "\ud801"} were refused, but the message for the
        # value named it under its key as it was, so the message could not be written as UTF-8
        for params in ({"\ud800": "\ud801"}, {"a": {"\udfff\u00e9": ["\ud83d"]}}, {"\ud800": {"\ud801": 1}}, {"ok": "\ud800"}):
            with self.subTest(params=ascii(params)):
                errs = filmlib.validate({**self.film, "shots": [{**self.shot, "params": params}]}, self.root)
                self.assertTrue(any("surrogate" in e for e in errs), errs)
                for e in errs:
                    e.encode("utf-8")                  # raises where a message holds a surrogate
                    self.assertFalse(filmlib.has_surrogate(e), ascii(e))
        errs = filmlib.validate({**self.film, "shots": [{**self.shot, "params": {"\ud800": "\ud801"}}]}, self.root)
        self.assertTrue(any("params.\\ud800" in e for e in errs), errs)
        # a key that is text is named as it is
        errs = filmlib.validate({**self.film, "shots": [{**self.shot, "params": {"\u05e9\u05dc\u05d5\u05dd": "\ud800"}}]}, self.root)
        self.assertTrue(any("params.\u05e9\u05dc\u05d5\u05dd is" in e for e in errs), errs)

    def test_two_scenes_that_import_each_other_have_their_own_keys(self):
        # Both reach the same files, so only the entry point tells them apart.
        self.edit("scenes/a.js", "import './b.js';\nexport default { name: 'a' };")
        self.edit("scenes/b.js", "import './a.js';\nexport default { name: 'b' };")
        self.assertEqual(render.dependencies(self.root, "scenes/a.js"), render.dependencies(self.root, "scenes/b.js"))
        ka = render.shot_key(self.root, self.film, self.shot, "draft")
        kb = render.shot_key(self.root, self.film, {**self.shot, "scene": "scenes/b.js"}, "draft")
        self.assertNotEqual(ka, kb)
        # the same file spelled another way is the same scene
        self.assertEqual(render.shot_key(self.root, self.film, {**self.shot, "scene": "scenes/./a.js"}, "draft"), ka)

    def test_a_render_from_before_params_were_sorted_is_reused_only_where_order_cannot_matter(self):
        # GPT review R13-F8: R12-F1 hands the scene its params sorted, but the key did not change,
        # so a render made before, of {red, blue} in that order, was still taken for {blue, red}
        from unittest import mock
        work = os.path.join(self.base, "work")
        lg = Ledger(os.path.join(work, "ledger.json"))
        rendered = []
        def fake(film, shot, tier, key, frames, w, h, stem, *rest):
            rendered.append(shot["id"])
            return {}
        def old_marker(shot):
            key = render.shot_key(self.root, self.film, shot, "draft")
            stem = os.path.join(work, "draft", "shots", f"{shot['id']}-{key}")
            os.makedirs(os.path.dirname(stem), exist_ok=True)
            for ext in (".mp4", ".telemetry.jsonl"):
                with open(stem + ext, "w") as f:
                    f.write("")
            with open(stem + ".meta.json", "w") as f:
                json.dump({"key": key, "seconds": 1.0, "frames": 30, "size": [1, 1]}, f)
            return stem
        colours = {**self.shot, "id": "c", "params": {"look": {"red": 1, "blue": 2}}}
        with mock.patch.object(render, "_render", fake):
            old_marker(colours)
            self.assertFalse(render.render_shot(self.root, self.film, colours, "draft", work, lg)["cached"])
            self.assertEqual(rendered, ["c"])
            # where no object has two keys, the order could not differ: the film's {t0} is reused
            old_marker(self.shot)
            self.assertTrue(render.render_shot(self.root, self.film, self.shot, "draft", work, lg)["cached"])
            # a marker written since names the order, and is reused whatever the params
            stem = old_marker(colours)
            with open(stem + ".meta.json") as f:
                marker = json.load(f)
            with open(stem + ".meta.json", "w") as f:
                json.dump({**marker, "params_order": render.PARAMS_ORDER}, f)
            self.assertTrue(render.render_shot(self.root, self.film, colours, "draft", work, lg)["cached"])
            self.assertEqual(rendered, ["c"])
        self.assertTrue(render._order_free({"t0": 0}) and render._order_free({"a": [{"b": 1}, {"c": 2}]}))
        self.assertFalse(render._order_free({"a": [{"b": 1, "c": 2}]}))

    def test_an_object_in_a_tuple_has_an_order_too(self):
        # GPT review R14-F3: a film spec handed to the cut as a dict may hold a tuple, which JSON
        # writes as an array, but the rule for old markers looked into lists only, so {red, blue}
        # inside a tuple was taken as having no order, and the old render was reused
        from unittest import mock
        work = os.path.join(self.base, "work")
        lg = Ledger(os.path.join(work, "ledger.json"))
        shot = {**self.shot, "id": "t", "params": {"look": ({"red": 1, "blue": 2},)}}
        self.assertEqual(filmlib.validate({**self.film, "title": "t", "shots": [shot]}, self.root), [])
        key = render.shot_key(self.root, self.film, shot, "draft")
        stem = os.path.join(work, "draft", "shots", f"t-{key}")
        os.makedirs(os.path.dirname(stem), exist_ok=True)
        for ext in (".mp4", ".telemetry.jsonl"):
            with open(stem + ext, "w") as f:
                f.write("")
        with open(stem + ".meta.json", "w") as f:
            json.dump({"key": key, "seconds": 1.0, "frames": 30, "size": [1, 1]}, f)
        rendered = []
        with mock.patch.object(render, "_render", lambda film, shot, *rest: rendered.append(shot["id"]) or {}):
            self.assertFalse(render.render_shot(self.root, self.film, shot, "draft", work, lg)["cached"])
        self.assertEqual(rendered, ["t"])
        self.assertFalse(render._order_free({"a": ({"b": 1, "c": 2},)}))
        self.assertTrue(render._order_free({"a": ({"b": 1}, ({"c": 2},))}))

    def test_params_must_be_what_json_holds(self):
        # GPT review R15-F6: the spec took params JSON cannot hold as they are: keys of two kinds
        # made the key's sorting fail, NaN and Infinity wrote a job the renderer's JSON.parse
        # refuses, and an integer key became a string one. A tuple is still an array
        def errs(params):
            return filmlib.validate({**self.film, "title": "t", "shots": [{**self.shot, "id": "t", "params": params}]}, self.root)
        self.assertEqual(errs({"a": 1, 2: "b"}), ["t: params has a key 2 that is not a string"])
        self.assertEqual(errs({1: "a"}), ["t: params has a key 1 that is not a string"])
        self.assertEqual(errs({"x": float("nan")}), ["t: params.x is nan, not a finite number"])
        self.assertEqual(errs({"x": [1.0, ({"y": float("-inf")},)]}), ["t: params.x[1][0].y is -inf, not a finite number"])
        self.assertEqual(errs({"x": {1, 2}}), ["t: params.x is a set, which JSON cannot hold"])
        self.assertEqual(errs([1, 2]), ["t: params must be an object"])
        self.assertEqual(errs({"look": ({"red": 1, "blue": 2},), "t0": 0, "s": "x", "b": True, "n": None, "f": 0.5}), [])
        # a spec read from a file: Python's JSON reader takes NaN, which the renderer's refuses
        path = os.path.join(self.base, "nan.json")
        with open(path, "w") as f:
            f.write(json.dumps({**self.film, "title": "t", "shots": [{**self.shot, "id": "t", "params": {"x": float("nan")}}]}))
        self.assertEqual(filmlib.validate(filmlib.load(path), self.root), ["t: params.x is nan, not a finite number"])

    def test_params_integers_must_be_ones_the_scene_reads_as_themselves(self):
        # GPT review R16-F3: the spec took 9007199254740993, which the scene reads as
        # 9007199254740992, and 10**400, which it reads as Infinity and writes back as null; and
        # Python will not write 10**4500 at all, as a value or, found while fixing it, as a key
        def errs(params):
            return filmlib.validate({**self.film, "title": "t", "shots": [{**self.shot, "id": "t", "params": params}]}, self.root)
        beyond = ", beyond the integers JavaScript holds exactly (±9007199254740991); give an exact larger number as a string"
        self.assertEqual(errs({"n": 9007199254740993}), ["t: params.n is 9007199254740993" + beyond])
        self.assertEqual(errs({"n": [-2 ** 53]}), [f"t: params.n[0] is {-2 ** 53}" + beyond])
        self.assertEqual(errs({"n": 10 ** 400}), ["t: params.n is an integer of 401 digits" + beyond])
        self.assertEqual(errs({"n": 10 ** 4500}), ["t: params.n is an integer of over 4000 digits" + beyond])
        self.assertEqual(errs({10 ** 4500: 1}), ["t: params has a key an integer of over 4000 digits that is not a string"])
        # the safe integers, booleans and large floats are what the scene reads
        self.assertEqual(errs({"n": 2 ** 53 - 1, "m": -(2 ** 53 - 1), "b": True, "f": 1e300, "s": str(10 ** 400)}), [])

    def test_params_must_be_text_without_surrogate_code_points(self):
        # GPT review R19-F5: "\U0001f600" and "\ud83d\ude00" are two keys to Python and one to
        # JSON and JavaScript, which join the surrogate pair, so canonical_params kept one of
        # the two labels and dropped the other unseen
        def errs(params):
            return filmlib.validate({**self.film, "title": "t", "shots": [{**self.shot, "id": "t", "params": params}]}, self.root)
        not_text = "holds a surrogate code point (U+D800 to U+DFFF), which is not text"
        gpt = {"labels": {"\U0001f600": "A", "\ud83d\ude00": "B"}}
        self.assertEqual(errs(gpt), [f"t: params.labels has a key '\\ud83d\\ude00' that {not_text}: give the character itself"])
        with self.assertRaisesRegex(ValueError, "params.labels key .* " + re.escape(not_text)):
            render.canonical_params(gpt)
        for params, where in (({"s": "a\ud83d"}, "params.s"), ({"a": ["x", {"b": "\ude00"}]}, "params.a[1].b"),
                              ({"\ud800": 1}, "params key")):
            with self.subTest(params=params):
                found = errs(params)
                self.assertEqual(len(found), 1)
                self.assertIn(not_text, found[0])
                with self.assertRaisesRegex(ValueError, re.escape(where)):
                    render.canonical_params(params)
        # the characters themselves, outside the BMP too, are text, and both reach the scene
        fine = {"labels": {"\U0001f600": "A", "\u00e9": "B"}, "s": "\U0001f600 and \uffff"}
        self.assertEqual(errs(fine), [])
        self.assertEqual(render.canonical_params(fine), fine)
        # a spec read from a file: a JSON escape of a lone surrogate is refused, a pair is one character
        path = os.path.join(self.base, "surrogate.json")
        for text, refused in (('"\\ud83d"', True), ('"\\ud83d\\ude00"', False)):
            with open(path, "w") as f:
                f.write(json.dumps({**self.film, "title": "t", "shots": [{**self.shot, "id": "t"}]})[:-3]
                        + ', "params": {"label": ' + text + '}}]}')
            self.assertEqual(bool(filmlib.validate(filmlib.load(path), self.root)), refused, text)

    def test_imports_outside_root_or_missing_are_refused(self):
        self.edit("scenes/a.js", "import '../../escape.js';")
        with self.assertRaises(ValueError):
            render.dependencies(self.root, "scenes/a.js")
        self.edit("scenes/a.js", "import './gone.js';")
        with self.assertRaises(FileNotFoundError):
            render.dependencies(self.root, "scenes/a.js")


class TestWorst(unittest.TestCase):
    def test_one_per_check_and_shot(self):
        d = [{"check": "grounding", "shot": "a", "severity": 2, "t": 1}, {"check": "grounding", "shot": "a", "severity": 2, "t": 2},
             {"check": "stall", "shot": "a", "severity": 3, "t": 5}, {"check": "grounding", "shot": "b", "severity": 2, "t": 3},
             {"check": "stutter", "shot": "a", "severity": 1, "t": 0}]
        self.assertEqual([(x["check"], x["shot"], x["t"]) for x in checks.worst({"defects": d})],
                         [("stall", "a", 5), ("grounding", "a", 1), ("grounding", "b", 3)])

    def test_checks_md_names_the_three_to_fix_first(self):
        d = [{"check": c, "shot": "a", "severity": s, "t": t, "t_shot": t, "message": m, "fix": f}
             for c, s, t, m, f in (("stall", 3, 5.0, "it stops", "keep it moving"), ("grounding", 2, 1.0, "it floats", "put it down"),
                                   ("stutter", 2, 2.0, "it jerks", "smooth it"), ("flicker", 1, 0.0, "it blinks", "hold the light"))]
        md = checks.markdown({"tier": "draft", "defects": d, "worst": checks.worst({"defects": d})}, "t")
        first = md.split("## Fix first", 1)[1].split("##", 1)[0]
        self.assertEqual([l.split(". ", 1)[1].split(":")[0] for l in first.splitlines() if l[:2] in ("1.", "2.", "3.")],
                         ["stall", "grounding", "stutter"])
        self.assertNotIn("flicker", first)
        clean = checks.markdown({"tier": "draft", "defects": [], "worst": []}, "t")
        self.assertNotIn("Fix first", clean)
        self.assertIn("\n4 problems. ", md)
        one = checks.markdown({"tier": "draft", "defects": d[:1], "worst": d[:1]}, "t")
        self.assertIn("\n1 problem. ", one)
        self.assertEqual((checks.count(1, "picture tile"), checks.count(0, "problem")), ("1 picture tile", "0 problems"))


def lights(h=285, w=160, n=60, seed=1):
    """Soft point lights on black, like the film's night frames at analysis size."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    img = np.zeros((h, w))
    for y, x in rng.uniform([0, 0], [h, w], size=(n, 2)):
        img += np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / (2 * 1.5 ** 2))
    return img / img.max()


class TestReference(unittest.TestCase):
    def test_a_flash_frame_is_not_two_cuts(self):
        fr = drift()
        fr[40] = 1.0                                            # one white frame in a moving shot
        self.assertEqual(reference.cut_frames(fr, 30), [])
        cut = fr.copy()
        cut[41:] = 0.2 + 0.1 * cut[41:]                          # through a white frame into another picture
        self.assertEqual(reference.cut_frames(cut, 30), [41])
        plain = drift()
        plain[45:] = 0.2 + 0.1 * plain[45:]
        self.assertEqual(reference.cut_frames(plain, 30), [45])

    def test_still_frames_have_no_zoom(self):
        img = lights()
        self.assertAlmostEqual(reference.scale_change(img, img), 1.0, places=6)
        # with independent noise in each frame (about 2.5/255), as in a real encode: the
        # one-way fit reads 0.00027 a frame here, above the still threshold; both ways stay below
        still = reference.ZOOM_STILL / 30
        for seed in range(6):
            rng = np.random.default_rng(seed)
            a, b = img + rng.normal(0, 0.01, img.shape), img + rng.normal(0, 0.01, img.shape)
            self.assertLess(abs(reference.scale_change(a, b) - 1), still, seed)

    def test_zoom_is_measured_not_shrunk(self):
        img = lights()
        for true in (1.002, 1.005, 0.996):
            est = reference.scale_change(img, reference._scaled(img, true))
            self.assertLess(abs((est - 1) - (true - 1)), 0.25 * abs(true - 1), (true, est))

    def test_a_push_in_is_not_a_hold(self):
        n = 60
        cam = reference.classify(np.zeros(n), np.zeros(n), np.full(n, 1.002), 30, 160)
        self.assertEqual((cam["move"], cam["longest_hold_s"]), ("push-in", 0))
        still = reference.classify(np.zeros(n), np.zeros(n), np.ones(n), 30, 160)
        self.assertEqual((still["move"], still["longest_hold_s"]), ("static", 2.0))

    def test_slow_moves_at_60_fps_are_not_holds(self):
        # the same speeds per second must count as moving at any frame rate
        n = 120
        zoom = reference.classify(np.zeros(n), np.zeros(n), np.full(n, 1.00015), 60, 160)   # 0.9% a second
        pan = reference.classify(np.full(n, 0.16), np.zeros(n), np.ones(n), 60, 160)        # 6% of the width a second
        self.assertEqual((zoom["longest_hold_s"], pan["longest_hold_s"]), (0, 0))


@unittest.skipUnless(shutil.which("python3.11"), "needs python3.11, the oldest Python the README supports")
class TestOldestPython(unittest.TestCase):
    def test_every_module_compiles_on_3_11(self):
        # ast.parse(feature_version=...) does not reject 3.12-only f-string syntax; only 3.11 itself does.
        files = [os.path.join(d, f) for top in ("studio", "tests", "productions")
                 for d, _, fs in os.walk(os.path.join(ROOT, top)) for f in fs if f.endswith(".py")]
        code = "import sys\nfor f in sys.argv[1:]:\n    compile(open(f, encoding='utf-8').read(), f, 'exec')"
        r = subprocess.run([shutil.which("python3.11"), "-c", code, *files], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])


@unittest.skipUnless(HAVE_NODE, "needs node")
class TestJsMaths(unittest.TestCase):
    def test_motion_and_path(self):
        r = subprocess.run(["node", os.path.join(ROOT, "tests", "js_maths.mjs")], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
