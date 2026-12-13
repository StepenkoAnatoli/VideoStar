import json, os, subprocess, tempfile, unittest
import numpy as np
from videostar.interpret import draft_production, split_actions, detect_format, detect_duration
from videostar.spec import Production
from videostar.compile import compile_jobs
from videostar.styles import match_style, load_styles
from videostar import rubric, memory, audio, qc, finish

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPTS = [
    "A young adult woman stands in a beautiful garden during golden hour. A butterfly rests on a flower. She notices it and smiles.",
    "Vertical short: a tired developer in a dark office stares at a failing test, takes a breath, types a fix and leans back relieved.",
    "An anime girl on a rainy rooftop opens an umbrella over a stray cat, then laughs as the cat shakes water on her.",
    "A grandfather in a workshop carefully hands a wooden toy train to his granddaughter, who gasps.",
]


class TestInterpret(unittest.TestCase):
    def test_any_prompt_yields_valid_plan(self):
        for p in PROMPTS:
            prod = draft_production(p)
            self.assertEqual(prod.validate(), [], p)
            self.assertGreaterEqual(len(prod.shots[0].beats), 2, p)

    def test_format_style_duration_detection(self):
        self.assertEqual(detect_format(PROMPTS[1]), "short")
        self.assertEqual(draft_production(PROMPTS[1]).size, (1080, 1920))
        self.assertEqual(match_style(PROMPTS[2]), "anime")
        self.assertEqual(detect_duration("a 12-second shot of rain"), 12.0)
        self.assertEqual(detect_duration("an eight-second take"), 8.0)

    def test_slow_actions_get_more_time(self):
        prod = draft_production("She notices it. She slowly and carefully raises her hand.")
        b = prod.shots[0].beats
        self.assertGreater(b[-1].duration, b[0].duration)

    def test_engine_has_no_story_specific_strings(self):
        src = ""
        for root, _, files in os.walk(os.path.join(HERE, "videostar")):
            for f in files:
                if f.endswith(".py"):
                    src += open(os.path.join(root, f)).read().lower()
        for word in ("butterfly", "cosmos", "golden hour", "holdshort", "fetchproof"):
            self.assertFalse(word in src, f"story word {word!r} hardcoded in engine")


class TestProductionAndCompile(unittest.TestCase):
    def setUp(self):
        self.prod = Production.load(os.path.join(HERE, "productions", "first-light.json"))

    def test_production_file_valid(self):
        self.assertEqual(self.prod.validate(), [])
        self.assertEqual(self.prod.size, (1920, 1080))
        self.assertGreaterEqual(self.prod.fps, 24)

    def test_validate_catches_gaps(self):
        bad = Production.load(os.path.join(HERE, "productions", "first-light.json"))
        bad.shots[0].beats[1].start += 0.5
        self.assertTrue(any("gap" in e for e in bad.validate()))

    def test_compile_uses_plan_and_lessons(self):
        lessons = memory.applicable(memory.load(os.path.join(HERE, "lessons.jsonl")), " ".join(b.action for b in self.prod.shots[0].beats) + " ".join(self.prod.props))
        jobs = compile_jobs(self.prod, lessons)
        shot = [j for j in jobs if j["kind"] == "shot"][0]
        self.assertIn("6.4-8s", shot["prompt"])
        self.assertIn("MUST move", shot["prompt"])
        self.assertIn("no captions", shot["prompt"])
        self.assertEqual(shot["resolution"], "1080p")
        self.assertEqual(jobs[0]["kind"], "keyframe")

    def test_every_style_has_required_fields(self):
        for name, s in load_styles().items():
            for k in ("look", "keyframe", "backend", "keywords"):
                self.assertIn(k, s, name)


class TestRubric(unittest.TestCase):
    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(rubric.WEIGHTS.values()), 1.0)

    def test_inflation_is_rejected(self):
        e = rubric.Evaluation("x", {k: 9.5 for k in rubric.WEIGHTS}, [rubric.Defect(4.0, "physical_interaction", "hover", 3)], inspected_frames=10)
        errs = e.validate()
        self.assertTrue(any("cap" in x for x in errs))
        self.assertTrue(any("inspected" in x for x in errs))

    def test_recorded_scores_obey_rules(self):
        data = json.load(open(os.path.join(HERE, "evaluations", "first-light-scores.json")))
        totals = {}
        for d in data:
            e = rubric.Evaluation(d["take"], d["scores"], [rubric.Defect(**x) for x in d["defects"]], d["inspected_frames"])
            self.assertEqual(e.validate(), [], d["take"])
            totals[d["take"]] = e.total
        self.assertLess(max(totals.values()), 8.0, "no take here is professional quality")
        self.assertEqual(max(totals, key=totals.get)[:11], "Iteration 5")


class TestMemory(unittest.TestCase):
    def test_add_dedupes_and_triggers(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            memory.add(p, "physical_interaction", ["lands"], "keep contact", "t")
            memory.add(p, "physical_interaction", ["lands"], "keep contact", "t")
            self.assertEqual(len(memory.load(p)), 1)
            self.assertEqual(memory.applicable(memory.load(p), "a bird lands on her hand"), ["keep contact"])
            self.assertEqual(memory.applicable(memory.load(p), "she walks away"), [])


class TestAudio(unittest.TestCase):
    def test_cues_land_on_time(self):
        mix = audio.design([{"t": 2.0, "type": "click", "gain": 1.0}], 4.0, ambience="", music=None)
        env = np.abs(mix).sum(1)
        self.assertEqual(mix.shape, (4 * audio.SR, 2))
        peak_t = env.argmax() / audio.SR
        self.assertAlmostEqual(peak_t, 2.0, delta=0.05)

    def test_wav_written_with_headroom(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.wav")
            audio.write_wav(p, audio.design([], 1.0, "garden"))
            import wave
            with wave.open(p) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), "<i2")
            self.assertLess(np.abs(x).max(), 32767 * 10 ** (-2.9 / 20))


def make_clip(path, filt, dur=3):
    sep = ":" if "=" in filt else "="
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{filt}{sep}s=320x180:r=24:d={dur}",
                    "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", path], check=True)


class TestQC(unittest.TestCase):
    def test_static_slideshow_and_cut_detected(self):
        with tempfile.TemporaryDirectory() as d:
            moving, still = os.path.join(d, "m.mp4"), os.path.join(d, "s.mp4")
            make_clip(moving, "testsrc2")
            make_clip(still, "color=c=gray")
            self.assertFalse([f for f in qc.check(moving, min_height=180)["fails"] if "static" in f])
            self.assertTrue([f for f in qc.check(still, min_height=180)["fails"] if "static" in f])
            a, b, cut = os.path.join(d, "a.mp4"), os.path.join(d, "b.mp4"), os.path.join(d, "c.mp4")
            make_clip(a, "color=c=0x202020", 2); make_clip(b, "color=c=0xe0e0e0", 2)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-i", b, "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][aa]", "-map", "[v]", "-map", "[aa]", cut], check=True)
            cuts = qc.check(cut, min_height=180)["cuts"]
            self.assertTrue(any(abs(t - 2.0) < 0.1 for t in cuts), cuts)
            self.assertTrue([f for f in qc.check(moving)["fails"] if "resolution" in f])

    def test_finish_conforms_odd_height(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "src.mp4"), os.path.join(d, "out.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=480x272:r=24:d=2", "-pix_fmt", "yuv420p", src], check=True)
            finish.run(finish.finish_cmd(src, None, out, 480, 270, 24, 2.0))
            info = qc.probe(out)
            self.assertEqual((info["width"], info["height"]), (480, 270))
            self.assertAlmostEqual(info["fps"], 24.0)


if __name__ == "__main__":
    unittest.main()
