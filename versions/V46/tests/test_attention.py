"""Tests of the attention checks: one small film that keeps the rules and one that breaks them, each with its sheet
and stems, made here from numbers. Run in versions/V46: python -m unittest tests.test_attention -v"""
import contextlib
import copy
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
import cv2
import numpy as np
from attention import __main__ as command, levels, measure, notes, plan, rules
from director import checks, sound

W, H, FPS, SR = 270, 480, 24, levels.SR
BOX = [0.2, 0.33, 0.6, 0.3]                                 # where the thing to look at is, in every shot
TUNED = copy.deepcopy(rules.RULES)
TUNED["R20"]["limits"]["mbps_min"] = 0.2                    # the films here are small


def frame(shot: int, t: float, still: bool = False) -> np.ndarray:
    """A dark ground, different in each shot, and in BOX a patch of soft moving blobs."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    ground = 14 + 18 * (np.sin(x / 40 * (1 + shot % 3) + shot * 2) * np.cos(y / (90 - 20 * (shot % 2)) + shot * 3) > 0)
    a, b, w, h = BOX
    t = 0 if still else t
    blobs = 95 + 28 * np.sin(x / 17 + 5 * t + shot) * np.sin(y / 21 - 4 * t)
    inside = (x > a * W) & (x < (a + w) * W) & (y > b * H) & (y < (b + h) * H)
    return np.repeat(np.where(inside, blobs, ground)[..., None], 3, 2).astype(np.uint8)


def write(img: np.ndarray, e: dict, color: tuple) -> None:
    x, y, _, h = e["box"]
    cv2.putText(img, e["text"], (int(x * W) + 3, int((y + h) * H) - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)


def tone(n: float, f: float, amp: float, wobble: float = 0.0) -> np.ndarray:
    t = np.arange(int(n * SR)) / SR
    return amp * np.sin(2 * np.pi * f * t) * (1 - wobble * (0.5 + 0.5 * np.sin(2 * np.pi * 5 * t))) * np.clip(np.minimum(t, n - t) / 0.01, 0, 1)


def put(x: np.ndarray, y: np.ndarray, at: float) -> None:
    a = int(at * SR)
    x[a:a + len(y)] += y[:len(x) - a, None]


def knock(f: float, amp: float) -> np.ndarray:
    t = np.arange(int(0.6 * SR)) / SR
    return amp * np.sin(2 * np.pi * f * t) * np.exp(-t * 5)


def make(folder: str, frames, stems: dict, gop: int, lufs: float = -14.0, crf: int = 4) -> str:
    """Encode the frames with the sum of the stems, set to a loudness; the stems go beside it, at the same gain."""
    os.makedirs(os.path.join(folder, "stems"), exist_ok=True)
    wav, path = os.path.join(folder, "mix.wav"), os.path.join(folder, "film.mp4")
    sound.write(wav, sum(stems.values()) * 0.25)
    gain = 0.25 * 10 ** ((lufs - levels.loudness(wav)["integrated_lufs"]) / 20)
    sound.write(wav, sum(stems.values()) * gain)
    for k, x in stems.items():
        sound.write(os.path.join(folder, "stems", k + ".wav"), x * gain)
    tags = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-shortest",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-crf", str(crf),
                          "-g", str(gop), "-sc_threshold", "0", *(tags if gop < 100 else []), "-c:a", "aac", "-b:a", "192k", path], stdin=subprocess.PIPE)
    for img in frames:
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    return path


def good_sheet() -> dict:
    shot = lambda i, a, b, **k: {"id": f"s{i}", "from": a, "to": b, "job": "attention", "viewer_now": "knows more", "look_at": {"what": "the patch", "box": BOX}, "joins_by": "but", "new": "an action", **k}
    return {"title": "Good", "size": [W, H], "premise": {"text": "A patch must cross the dark.", "by": 2.0},
            "questions": [{"q": "Will it cross?", "open": 1.0, "close": 11.0}], "payoff": 11.0, "peak": 10.5,
            "shots": [shot(1, 0, 3), shot(2, 3, 6, cut="continue"), shot(3, 6, 9, cut="new", job="emotion", face=BOX), shot(4, 9, 12, cut="continue")],
            "lines": [{"id": "a", "text": "It has to go", "from": 0.8, "to": 2.6, "face": BOX}, {"id": "b", "text": "Now it goes", "from": 6.5, "to": 8.5, "key": True, "face": BOX}],
            "texts": [{"text": "IT HAS TO GO", "from": 0.8, "to": 2.6, "line": "a", "lines": 1, "box": [0.25, 0.5, 0.5, 0.07], "color": "#ffffff"},
                      {"text": "NOW IT GOES", "from": 6.5, "to": 8.5, "line": "b", "lines": 1, "box": [0.25, 0.5, 0.5, 0.07], "color": "#ffffff"},
                      {"text": "LATER", "kind": "title", "from": 4.0, "to": 5.2, "lines": 1, "box": [0.25, 0.5, 0.5, 0.07], "color": "#ffffff"}],
            "sounds": [{"id": "knock", "at": 4.0, "job": "information", "viewer_now": "something is there", "hit": True, "picture_at": 4.0},
                       {"id": "boom", "at": 10.5, "job": "emotion", "viewer_now": "it is over", "hit": True, "picture_at": 10.5}],
            "posting": {"ai_label": {"instagram": True, "youtube": False}, "recordings": [{"url": "u", "author": "a", "licence": "CC0", "date": "2026-12-23"}]}}


def bad_sheet() -> dict:
    """The same film's plan with nearly everything wrong, for a film of 16 s."""
    s = good_sheet()
    s.update(title="Bad", premise={"text": "A patch.", "by": 5}, questions=[{"q": "Will it?", "open": 6.0, "close": 7.0}, {"q": "And then?", "open": 9.0, "close": 12.0}], payoff=12.0, peak=2.0,
             posting={"ai_label": {"instagram": None}, "recordings": [{"url": "u", "author": "a", "licence": "CC BY-NC 4.0", "date": "2026-12-23"}]})
    small = [0.05, 0.05, 0.1, 0.08]
    s["shots"] = [{"id": "s1", "from": 0, "to": 8, "job": "", "look_at": {"box": small}, "new": "a place"},
                  {"id": "s2", "from": 8, "to": 16, "cut": "continue", "job": "emotion", "look_at": {"box": [0.7, 0.8, 0.2, 0.1]}, "face": small, "viewer_now": "x"}]
    s["lines"] = [{"id": "a", "text": "It has to go", "from": 1.0, "to": 3.0, "face": small}, {"id": "b", "text": "Now it goes", "from": 6.0, "to": 7.8, "key": True, "face": small}]
    s["texts"] = [{"text": "IT HAS TO GO", "kind": "title", "from": 1.0, "to": 7.0, "lines": 3, "box": [0.25, 0.5, 0.5, 0.07], "color": "#8c8c8c"},
                  {"text": "ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT", "kind": "title", "from": 8.32, "to": 8.92, "box": [0.0, 0.8, 0.5, 0.07], "color": "#ffffff"}]
    s["sounds"] = [{"id": "thud", "at": 4.0, "job": "information", "viewer_now": "x", "hit": True, "picture_at": 4.3},
                   {"id": "hum", "at": 9.5, "job": "information", "viewer_now": "x", "picture_at": None}]
    return s


class Films(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        d = cls.tmp.name
        # The good film: 12 s, four shots.
        s, n = good_sheet(), 12
        frames = []
        for k in range(n * FPS):
            t = k / FPS
            img = frame(int(t // 3), t)
            for e in s["texts"]:
                if e["from"] <= t < e["to"]:
                    write(img, e, (255, 255, 255))
            frames.append(img)
        stems = {k: np.zeros((n * SR, 2)) for k in measure.STEMS}
        for l in s["lines"]:
            put(stems["voice"], tone(l["to"] - l["from"], 1000, 0.3, 0.5), l["from"])
        put(stems["music"], tone(6.1, 440, 0.03), 0)
        put(stems["music"], tone(1.5, 440, 0.03), 10.5)
        stems["ambience"] += np.random.default_rng(1).normal(0, 0.002, (n * SR, 1))
        put(stems["effects"], knock(700, 0.4), 4.0)
        put(stems["effects"], knock(500, 0.6), 10.5)
        cls.good = make(os.path.join(d, "good"), frames, stems, 2 * FPS)
        cls.good_stems = os.path.join(d, "good", "stems")
        cls.right = measure.film(cls.good, s, cls.good_stems, TUNED)
        # The bad film: 16 s, a flat first frame, still, flashing from 10 to 11.5 s, black at the end, silent for 3.5 s.
        s, n = bad_sheet(), 16
        frames = []
        for k in range(n * FPS):
            t = k / FPS
            img = np.full((H, W, 3), 100, np.uint8) if t < 8 else frame(1, 0, still=True)
            if 10 <= t < 11.5 and k % 4 < 2:
                img[:] = 230
            for e in s["texts"]:
                if e["from"] <= t < e["to"]:
                    write(img, e, (140, 140, 140) if t < 8 else (255, 255, 255))
            if t >= 13:
                img[:] = 0
            frames.append(img)
        stems = {k: np.zeros((n * SR, 2)) for k in measure.STEMS}
        for l in s["lines"]:
            put(stems["voice"], tone(l["to"] - l["from"], 1000, 0.1, 0.5), l["from"])
        put(stems["music"], tone(7.8, 440, 0.1), 0)
        put(stems["music"], tone(4.3, 440, 0.4), 8.2)
        stems["music"][:, 1] *= -1                          # out of phase: gone in mono
        stems["ambience"][:int(7.8 * SR)] += np.random.default_rng(1).normal(0, 0.05, (int(7.8 * SR), 1))
        put(stems["effects"], knock(45, 0.6), 4.0)
        put(stems["effects"], knock(45, 0.6), 9.5)
        cls.bad = make(os.path.join(d, "bad"), frames, stems, 1000, lufs=-20.0, crf=40)
        cls.bad_stems = os.path.join(d, "bad", "stems")
        cls.wrong = measure.film(cls.bad, s, cls.bad_stems, TUNED)

    def said(self, rep, rule, *status):
        return " | ".join(f["text"] for f in rep.found if f["rule"] == rule and f["status"] in status)

    def test_the_good_film_has_no_faults_or_warnings(self):
        self.assertEqual([(f["rule"], f["text"]) for f in self.right.of("fault") + self.right.of("warning")], [])

    def test_each_measured_rule_passes_on_the_good_film_and_fails_on_the_bad_one(self):
        """rule: what the bad film's report must say of it. The good film's report must hold a pass of the same rule."""
        for rule, parts in {
            "R01": ["clear by 5 s"],
            "R02": ["light spreads", "the subject is 8%"],
            "R03": ["opens at 6 s", "no question is open"],
            "R04": ["line b has text for 0%", "thud is seen at 4.30 s", "nothing is seen with it"],
            "R05": ["of the picture changes"],
            "R06": ["for 0% of the shot"],
            "R07": ["line a: the face is 8%", "shot s2: the face is 8%"],
            "R08": ["characters a second", "is up for 0.60 s", "has 8 words", "has 3 lines", "leaves the safe area", "has contrast"],
            "R09": ["nothing new for 16.0 s"],
            "R11": ["folded to mono", "thud loses", "hum loses"],
            "R12": ["over the music", "over the ambience"],
            "R13": ["the eye has to move", "after a cut, outside the central third"],
            "R14": ["the peak comes at 12%", "25% of the film comes after", "3.0 s without picture"],
            "R15": ["the sound stops for", "nothing moves"],
            "R16": ["before its picture"],
            "R17": ["the music goes down by", "of total silence"],
            "R18": ["above the second before it"],
            "R19": ["job, viewer_now, joins_by missing"],
            "R20": ["colour tags", "of picture", "between keyframes", "LUFS"],
            "R21": ["more than 3 flashes"],
            "R22": ["AI label is not set", "no usable licence"],
            "R24": ["titles are on screen for", "repeats 1 of 2 lines"],
        }.items():
            with self.subTest(rule):
                bad = self.said(self.wrong, rule, "fault", "warning")
                for part in parts:
                    self.assertIn(part, bad)
                self.assertTrue(self.said(self.right, rule, "pass"), "nothing passed on the good film")

    def test_every_rule_is_in_every_report_and_what_was_not_measured_is_said(self):
        bare = measure.film(self.bad, rules=TUNED)
        for rep in (self.right, self.wrong, bare):
            self.assertEqual({f["rule"] for f in rep.found}, set(rules.RULES))
        silent = {f["rule"] for f in bare.of("not checked")}
        self.assertLessEqual({"R01", "R03", "R04", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R19", "R22", "R23", "R24"}, silent)
        for r in ("R10", "R23"):                            # these need people
            self.assertTrue(self.said(self.right, r, "not checked"))

    def test_shot_changes_are_found_and_a_flash_is_not_one(self):
        pictures = [cv2.resize(np.random.default_rng(i).integers(20, 200, (8, 6), np.uint8), (300, 480)) for i in range(3)]
        img = lambda k: np.repeat(pictures[k // 48][:, k % 48 // 2:][:, :270, None], 3, 2)      # three shots of 2 s, each a slow pan
        g = np.array([measure.grid(img(k)) for k in range(144)])
        g[70:72] = 230                                       # lightning, inside the second shot
        self.assertEqual(measure.find_cuts(g, FPS), [2.0, 4.0])

    def test_without_the_effects_stem_a_plot_sound_that_seems_to_pass_is_not_passed(self):
        rep = measure.film(self.good, {k: v for k, v in good_sheet().items() if k != "lines"}, rules=TUNED)
        self.assertIn("give the effects stem", self.said(rep, "R11", "not checked"))
        self.assertNotIn("knock", self.said(rep, "R11", "pass"))

    def test_an_exception_names_its_rule_and_reason_and_covers_only_its_time(self):
        s = bad_sheet()
        s["exceptions"] = [{"rule": "R05", "from": 0, "to": 9, "why": "a held breath"}, {"rule": "R20", "why": "a draft for the owner"}, {"rule": "R10", "why": "left over"}]
        rep = measure.film(self.bad, s, self.bad_stems, TUNED)
        self.assertEqual([f["why"] for f in rep.of("exception") if f["rule"] == "R05"], ["a held breath"])
        self.assertNotIn("R20", {f["rule"] for f in rep.faults})
        self.assertEqual([x["rule"] for x in rep.idle], ["R10"])
        self.assertIn("Meant: a held breath", rep.markdown("bad"))

    def test_a_sheet_or_stems_of_another_film_are_refused(self):
        with self.assertRaisesRegex(ValueError, "not this film's sheet"):
            measure.film(self.bad, good_sheet())
        with self.assertRaisesRegex(ValueError, "not this film's stem"):
            measure.film(self.bad, None, self.good_stems)
        with self.assertRaisesRegex(ValueError, "loud_at .*after the film's end"):
            measure.film(self.good, {"loud_at": 1000})

    def test_a_sheet_a_little_longer_than_the_film_cannot_name_moments_after_it(self):
        """The film is 12 s. Its sheet may say 12.2, but nothing in it may happen at 12.1."""
        s = good_sheet()
        s["shots"][-1]["to"] = 12.2
        first = lambda kind, **k: {kind: [{**s[kind][0], **k}, *s[kind][1:]]}
        last = s["shots"][-1]
        for change, part in (({"payoff": 12.1}, "payoff"), ({"peak": 12.1}, "peak"), ({"loud_at": 12.1}, "loud_at"), (first("questions", close=12.1), "close"), (first("questions", open=12.1, close=12.2), "open"),
                             (first("sounds", at=12.1), "at"), (first("sounds", picture_at=12.1), "picture_at"), (first("lines", **{"from": 12.1, "to": 12.2}), "from"), (first("texts", **{"from": 12.1, "to": 12.2}), "from"),
                             ({"shots": [*s["shots"][:-1], {**last, "new": [{"at": 12.1, "what": "a door"}]}]}, "new"),
                             ({"shots": [*s["shots"][:-1], {**last, "to": 12.1}, {**last, "id": "s5", "from": 12.1}]}, "shots s5: from")):
            with self.subTest(part=part, change=str(change)[:60]), self.assertRaisesRegex(ValueError, f"{part} .*after the film's end, 12 s"):
                measure.film(self.good, {**s, **change})
        measure.film(self.good, s)
        frame_over = 12 + 0.9 / FPS                         # a moment on the last picture, rounded up
        measure.film(self.good, {**s, "payoff": frame_over, **first("questions", close=frame_over)})

    def test_the_command_says_faults_by_its_exit_code(self):
        d, out = self.tmp.name, io.StringIO()
        paths = {}
        for name, sheet in (("good", good_sheet()), ("bad", bad_sheet()), ("broken", {"shot": []})):
            paths[name] = os.path.join(d, name + ".json")
            with open(paths[name], "w", encoding="utf-8") as f:
                json.dump(sheet, f)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(command.main(["film", self.bad, "--cues", paths["bad"], "--stems", self.bad_stems, "--out", os.path.join(d, "r.md")]), 1)
            self.assertEqual(command.main(["plan", paths["good"]]), 0)
            self.assertEqual(command.main(["plan", paths["bad"]]), 1)
            self.assertEqual(command.main(["plan", paths["broken"]]), 2)
            self.assertEqual(command.main(["notes", "hook"]), 0)
            self.assertEqual(command.main(["film", os.path.join(d, "none.mp4")]), 2)
        for part in ("## Faults", "## Warnings", "## Not checked", "(*guess*)"):
            self.assertIn(part, out.getvalue())
        with open(os.path.join(d, "r.md"), encoding="utf-8") as f:
            self.assertIn("## Faults", f.read())


class Plan(unittest.TestCase):
    def rules_with(self, status, **change):
        return {f["rule"] for f in plan.check({**good_sheet(), **change}).of(status)}

    def test_a_whole_plan_passes_and_says_what_needs_the_film(self):
        rep = plan.check(good_sheet())
        self.assertEqual(rep.of("fault") + rep.of("warning"), [])
        self.assertEqual({f["rule"] for f in rep.found}, set(rules.RULES))
        self.assertIn("R05", {f["rule"] for f in rep.of("not checked")})

    def test_a_premise_needs_words_and_a_time(self):
        for p in (None, "A patch must cross.", {"text": "", "by": 1}, {"text": "A patch.", "by": 3.5}):
            self.assertIn("R01", self.rules_with("fault", premise=p), p)

    def test_a_question_stays_open_until_the_payoff(self):
        q = lambda *spans: [{"q": "Why?", "open": a, "close": b} for a, b in spans]
        self.assertIn("R03", self.rules_with("fault", questions=[]))
        self.assertIn("R03", self.rules_with("fault", questions=q((5.5, 11))))
        self.assertIn("R03", self.rules_with("fault", questions=q((1, 4), (5, 11))))
        self.assertIn("R03", self.rules_with("fault", questions=q((1, 9))))
        self.assertNotIn("R03", self.rules_with("fault", questions=q((1, 5), (4, 11))))
        self.assertNotIn("R03", self.rules_with("fault", questions=q((1, None))))

    def test_every_field_of_a_shot_and_a_sound_is_asked_for(self):
        for kind, fields in (("shots", ("job", "viewer_now", "look_at", "joins_by")), ("sounds", ("job", "viewer_now"))):
            for k in fields:
                s = good_sheet()
                del s[kind][0][k]
                self.assertTrue(any(k in f["text"] for f in plan.check(s).faults if f["rule"] == "R19"), (kind, k))
        s = good_sheet()
        s["shots"][0]["joins_by"] = "and then"
        self.assertIn("R19", {f["rule"] for f in plan.check(s).faults})

    def test_something_new_comes_at_least_every_six_seconds(self):
        s = good_sheet()
        for x in s["shots"][1:]:
            x["new"] = ""
        self.assertIn("R09", self.rules_with("warning", shots=s["shots"]))
        long = {**s["shots"][0], "to": 12}                  # one shot as long as the film may list more
        self.assertIn("R09", self.rules_with("warning", shots=[long]))
        long["new"] = [{"at": 0, "what": "a patch"}, {"at": 5.5, "what": "a turn"}, {"at": 10, "what": "the end"}]
        self.assertNotIn("R09", self.rules_with("warning", shots=[long]))

    def test_a_sheet_with_a_mistake_in_its_form_is_refused(self):
        for change, part in (({"exceptions": [{"rule": "R05"}]}, "say why"), ({"exceptions": [{"why": "x"}]}, "name the rule"),
                             ({"exceptions": [{"rule": "R21", "why": "x"}]}, "no exceptions"), ({"shotz": []}, "shotz"),
                             ({"lines": [{"from": 2, "to": 1}]}, "after from"), ({"sounds": [{"at": 1, "hitt": True}]}, "hitt"),
                             ({"texts": [{"text": "A", "from": 0, "to": 1, "box": [200, 300, 400, 50]}]}, "shares")):
            with self.assertRaisesRegex(ValueError, part):
                rules.load({**good_sheet(), **change})

    def test_null_says_the_same_as_leaving_a_field_out(self):
        for kind, field in (("texts", "line"), ("texts", "text"), ("texts", "lines"), ("lines", "text"), ("shots", "job"), ("shots", "look_at"), ("sounds", "hit"), ("shots", "cut")):
            out, null = good_sheet(), good_sheet()
            for s in (out, null):
                s[kind][0].pop(field, None)
            null[kind][0][field] = None
            self.assertEqual(rules.load(null), rules.load(out), (kind, field))
        s = good_sheet()                                        # here null is an answer: no face, nothing seen
        s["shots"][0]["face"], s["sounds"][0]["picture_at"], s["questions"][0]["close"] = None, None, None
        got = rules.load(s)
        self.assertEqual((got["shots"][0]["face"], got["sounds"][0]["picture_at"], got["questions"][0]["close"]), (None, None, None))

    def test_a_posting_record_without_its_facts_is_a_fault(self):
        whole = good_sheet()["posting"]
        for bad in ({**whole, "recordings": [{"x": 1}]}, {**whole, "recordings": [{"url": 5}]}, {**whole, "recordings": None}, {**whole, "ai_label": 5}, {**whole, "ai_label": {}}):
            with self.subTest(bad):
                rep = rules.Report()
                measure.posting(rules.load({**good_sheet(), "posting": bad}), rep)
                self.assertEqual([f["rule"] for f in rep.faults], ["R22"])

    def test_a_question_says_when_it_closes_or_that_it_does_not(self):
        q = {"q": "Will it cross?", "open": 1.0}
        for bad in ({}, {"close": "unknown"}, {"close": -1}, {"close": True}, {"close": float("nan")}, {"close": 0.5}):
            with self.subTest(bad), self.assertRaisesRegex(ValueError, "questions 1: close"):
                plan.check({**good_sheet(), "questions": [{**q, **bad}]})
        for close in (11, 11.0, None):
            rep = plan.check({**good_sheet(), "questions": [{**q, "close": close}]})
            self.assertEqual({f["status"] for f in rep.found if f["rule"] == "R03"}, {"pass"}, close)

    def test_a_time_that_is_no_time_is_refused_wherever_it_stands(self):
        sound = good_sheet()["sounds"][0]
        for change, part in (({"payoff": -5}, "payoff"), ({"peak": -1}, "peak"), ({"sounds": [{**sound, "picture_at": "late"}]}, "picture_at"),
                             ({"premise": {"text": "A patch.", "by": -5}}, None)):
            with self.subTest(part or "premise"):
                if part is None:
                    self.assertIn("R01", self.rules_with("fault", **change))
                    continue
                with self.assertRaisesRegex(ValueError, part):
                    plan.check({**good_sheet(), **change})

    def test_a_blank_new_is_nothing_new(self):
        for blank in ("", " ", "\n"):
            with self.subTest(blank):
                self.assertIn("nothing new for 8.0 s", str(plan.check({"shots": [{"seconds": 8, "new": blank}]}).found))

    def test_what_is_new_is_words_or_events_inside_their_own_shot(self):
        def of(k, new):
            s = good_sheet()
            s["shots"][k]["new"] = new
            return s
        for k, new in ((0, 123), (0, True), (0, {"at": 1, "what": "a door"}), (0, ["a door"]), (0, [{"what": "a door"}]), (0, [{"at": 1}]), (0, [{"at": 1, "what": " "}]), (0, [{"at": 1, "what": 5}]),
                       (0, [{"at": "1", "what": "a door"}]), (0, [{"at": 1, "what": "a door", "wat": 1}]), (0, [{"at": 0, "what": "a door"}, {"at": 5.5, "what": "a turn"}]), (1, [{"at": 2.9, "what": "a door"}])):
            with self.subTest(new), self.assertRaisesRegex(ValueError, f"shots s{k + 1}: new"):
                plan.check(of(k, new))
        for k, new in ((0, "a door"), (0, ""), (0, []), (0, [{"at": 0, "what": "a door"}, {"at": 3, "what": "a turn"}]), (1, [{"at": 3, "what": "a door"}])):
            with self.subTest(new):
                plan.check(of(k, new))

    def test_nothing_happens_after_the_film_has_ended(self):
        s = good_sheet()
        first = lambda kind, **k: {kind: [{**s[kind][0], **k}, *s[kind][1:]]}
        for change, part in (({"payoff": 1000}, "payoff"), ({"peak": 12.1}, "peak"), ({"loud_at": 1000}, "loud_at"), (first("questions", close=1000), "close"), (first("questions", open=13, close=14), "open"),
                             (first("sounds", at=13), "at"), (first("sounds", picture_at=13), "picture_at"), (first("lines", **{"from": 13, "to": 14}), "from"), (first("texts", **{"from": 13, "to": 14}), "from")):
            with self.subTest(part), self.assertRaisesRegex(ValueError, f"{part} .*after the film's end"):
                plan.check({**s, **change})
        plan.check({**s, "payoff": 12, "peak": 12, "loud_at": 12, **first("questions", close=12)})

    def test_no_field_takes_nonsense_in_silence(self):
        """Every field of the sheet in turn gets a value it cannot hold: the sheet is refused, or a rule finds fault."""
        def seen(rep):
            return sorted((f["rule"], f["status"]) for f in rep.found)

        def places(o, at=()):
            for k, v in (o.items() if isinstance(o, dict) else enumerate(o[:1]) if isinstance(o, list) else ()):
                yield at + (k,)
                yield from places(v, at + (k,))
        whole = good_sheet()
        whole.update(title="Good", loud_at=10.5)
        whole["texts"][0].update(kind="caption", large=True)
        whole["shots"][0].update(seconds=3)
        right = seen(plan.check(copy.deepcopy(whole)))
        for at in dict.fromkeys(places(whole)):
            if at[0] == "posting" and len(at) > 1 and at[1:] != ("recordings", 0):
                continue                                    # R22 judges what a posting record says, in the finished film
            for bad in (["x"], {"x": 1}, -5, float("nan"), True):
                s = copy.deepcopy(whole)
                o = s
                for k in at[:-1]:
                    o = o[k]
                if o[at[-1]] is bad or at[-1] in ("id", "line") and bad == -5 or at[0] == "posting" and len(at) > 1 and isinstance(bad, dict):
                    continue                                # these are right, or R22's to judge
                o[at[-1]] = bad
                with self.subTest(at=at, bad=bad):
                    try:
                        self.assertNotEqual(seen(plan.check(s)), right)
                    except ValueError as e:
                        self.assertIn("sheet: ", str(e))

    def test_a_payoff_before_the_first_question_is_no_pass(self):
        rep = plan.check({**good_sheet(), "questions": [{"q": "Will it cross?", "open": 1.0, "close": None}], "payoff": 0.5})
        self.assertTrue(any(f["rule"] == "R03" and f["status"] != "pass" for f in rep.found))


class Notes(unittest.TestCase):
    def test_each_rule_has_a_step_and_each_step_a_few_short_notes(self):
        self.assertEqual({s for r in rules.RULES.values() for s in r["steps"]}, set(notes.STEPS))
        self.assertTrue(all(r["steps"] and r["note"] for r in rules.RULES.values()))
        for s in notes.STEPS:
            self.assertTrue(3 <= len(notes.notes(s).splitlines()) <= 10, s)

    def test_advice_and_check_follow_the_same_number(self):
        """Tune one limit in rules.json: the note, the printed limit and the verdict all move."""
        tuned = copy.deepcopy(rules.RULES)
        tuned["R03"]["limits"]["open_by_s"] = 0.5
        self.assertIn("by 0.5 s", notes.notes("hook", tuned))
        self.assertIn("by 0.5 s", rules.fill(tuned["R03"], "threshold"))
        self.assertIn("R03", {f["rule"] for f in plan.check(good_sheet(), tuned).faults})

    def test_no_number_of_a_limit_is_written_twice(self):
        """A digit in a rule's note or limit must come from its limits, or advice and check could drift apart."""
        free = {"R05": ["half-seconds"], "R08": [":1", "1080x1920"], "R11": [], "R20": ["H.264", "BT.709", "48 kHz"], "R14": []}
        for i, r in rules.RULES.items():
            for k in ("note", "threshold", "rule", "break_when"):
                bare = re.sub(r"\{[^}]*\}|R\d\d", "", r[k])
                for x in free.get(i, []):
                    bare = bare.replace(x, "")
                self.assertNotRegex(bare, r"\d", f"{i} {k}")

    def test_the_flash_limit_is_the_one_v45_checks(self):
        self.assertEqual(rules.RULES["R21"]["limits"]["per_second"], checks.FLASHES)


class Levels(unittest.TestCase):
    def test_loudness_agrees_with_the_meter(self):
        with tempfile.TemporaryDirectory() as d:
            for f in (60, 997, 5000):
                x, wav = np.stack([tone(4, f, 0.2)] * 2, 1), os.path.join(d, "x.wav")
                sound.write(wav, x)
                self.assertAlmostEqual(levels.lufs(levels.weighted(x)), levels.loudness(wav)["integrated_lufs"], delta=0.2)

    def test_the_start_of_a_sound_is_found_and_silence_has_none(self):
        x = np.random.default_rng(1).normal(0, 0.002, (3 * SR, 2))
        self.assertIsNone(levels.onset(x, 1.0))
        for at in (0.0, 1.0):
            y = x.copy()
            put(y, knock(300, 0.5), at)
            self.assertAlmostEqual(levels.onset(y, at + (0.1 if at else 0)), at, delta=0.011)

    def test_holes_are_measured_to_a_hundredth(self):
        x = np.full((SR, 2), 0.1)
        x[int(0.4 * SR):int(0.6 * SR)] = 0
        self.assertEqual(levels.holes(x, -60, 0.1), [(0.4, 0.6)])
        self.assertEqual(levels.holes(x, -60, 0.3), [])


class Pictures(unittest.TestCase):
    def test_a_text_is_read_only_while_the_film_lasts(self):
        from attention import measure
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "f.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=90x160:r=10:d=4", "-f", "lavfi", "-i", "sine=d=4", "-pix_fmt", "yuv420p", "-shortest", path], check=True)
            for at, to, ok in ((3.8, 4.8, False), (2.8, 4.8, True), (2.0, 3.2, True)):
                rep = measure.film(path, {"texts": [{"text": "Goodbye", "from": at, "to": to, "line": "a"}], "lines": [{"id": "a", "text": "Goodbye", "from": at, "to": to}]})
                said = [f for f in rep.found if f["rule"] == "R08" and "Goodbye" in f["text"]]
                self.assertEqual([f["status"] == "pass" for f in said][:1], [ok], said)
                self.assertTrue(all(f["to"] <= 4.0 + 1e-6 for f in said), said)
            self.assertIn("is up for 0.20 s", " ".join(f["text"] for f in measure.film(path, {"texts": [{"text": "Goodbye", "from": 3.8, "to": 4.8}]}).found))

    def test_a_title_over_a_line_is_not_its_caption(self):
        from attention import measure
        line = {"id": "b", "text": "It has to go tonight.", "from": 1.0, "to": 3.0}
        span = {"from": 0.0, "to": 4.0}

        def share(line, *texts):
            rep = measure.Report()
            measure.muted({"grids": [], "fps": 30}, {"lines": [line], "texts": [{**span, **t} for t in texts]}, rep)
            return [f["status"] for f in rep.found if f["rule"] == "R04" and f["text"].startswith("line")]
        bare = {k: v for k, v in line.items() if k != "id"}
        for l, t, status in ((line, {"text": "THE LAST OVEN"}, "fault"), (line, {"text": "THE LAST OVEN", "kind": "title"}, "fault"), (bare, {"text": "THE LAST OVEN"}, "fault"),
                             (line, {"text": "Somebody else says this", "kind": "caption"}, "fault"), (line, {"text": "It has to go", "line": "a"}, "fault"),
                             (line, {"text": "It has to go", "line": "b"}, "pass"), (line, {"text": "IT HAS TO GO", "kind": "caption"}, "pass"), (bare, {"text": "it has to go", "kind": "caption"}, "pass")):
            self.assertEqual(share(l, t), [status], (l, t))

    def test_contrast_is_that_of_the_letters_against_what_is_round_them(self):
        for ground, low, high in ((0, 15, 21.1), (120, 3.5, 5), (235, 1, 1.4)):
            img = np.full((60, 300, 3), ground, np.uint8)
            cv2.putText(img, "WORDS", (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 5)
            got = measure.contrast(img, "#ffffff")
            self.assertTrue(low <= got <= high, (ground, got))
        self.assertIsNone(measure.contrast(np.zeros((60, 300, 3), np.uint8), "#ffffff"))


if __name__ == "__main__":
    unittest.main()
