"""V44 tests. Run from versions/V44: python -m unittest -v"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import clips  # noqa: E402
import effects  # noqa: E402
import publish  # noqa: E402

HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))

SRT = """1
00:00:00,500 --> 00:00:04,000
Welcome to the long recording.

2
00:00:04,500 --> 00:00:09,000
This part is slow and quiet

3
00:00:09,000 --> 00:00:14,000
and it keeps going for a while.

4
00:00:15,000 --> 00:00:20,000
Here is the big reveal of Holdshort!

5
00:00:20,000 --> 00:00:27,000
It cuts review time in half, and everyone talks about it.

6
00:00:28,000 --> 00:00:36,000
Then we wind down slowly.
"""


def _write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def make_video(path, seconds=36, size="320x180", loud=(15, 27)):
    """Test card with a quiet tone, a loud tone in `loud`, short silences and a colour change."""
    a, b = loud
    vol = (f"volume='if(between(t,{a},{b}),1.0,0.05)':eval=frame,"
           f"volume='if(lt(mod(t,7),0.6),0,1)':eval=frame")
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "lavfi", "-i", f"color=c=blue:s={size}:r=25:d={seconds}",
           "-f", "lavfi", "-i", f"color=c=orange:s={size}:r=25:d={seconds}",
           "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={seconds}",
           "-filter_complex",
           f"[0:v][1:v]overlay=enable='gte(t,{a})'[v];[2:a]{vol}[a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path]
    subprocess.run(cmd, check=True)
    return path


# ---------------------------------------------------------------- clips
class TranscriptTests(unittest.TestCase):
    def test_srt_and_vtt(self):
        with tempfile.TemporaryDirectory() as d:
            cues = clips.read_transcript(_write(os.path.join(d, "a.srt"), SRT))
            self.assertEqual(len(cues), 6)
            self.assertAlmostEqual(cues[0].start, 0.5)
            self.assertEqual(cues[3].text, "Here is the big reveal of Holdshort!")
            vtt = "WEBVTT\n\nintro\n00:01.000 --> 00:02.500 align:start\n<v Ana>Hello there.\n"
            v = clips.read_transcript(_write(os.path.join(d, "a.vtt"), vtt))
            self.assertEqual([(c.start, c.end, c.text) for c in v], [(1.0, 2.5, "Hello there.")])

    def test_clip_srt_shifts_and_trims(self):
        cues = [clips.Cue(9.0, 14.0, "a"), clips.Cue(15.0, 20.0, "b"), clips.Cue(26.0, 30.0, "c")]
        out = clips.clip_srt(cues, 15.0, 27.0)
        self.assertIn("00:00:00,000 --> 00:00:05,000\nb", out)
        self.assertIn("00:00:11,000 --> 00:00:12,000\nc", out)  # trimmed at the clip end
        self.assertNotIn("\na\n", out)


class PlanTests(unittest.TestCase):
    def signals(self):
        levels = np.full(360, -30.0)  # 36 s at 0.1 s
        levels[150:270] = -10.0  # loud from 15 s to 27 s
        levels[140:150] = -80.0  # a pause just before
        with tempfile.TemporaryDirectory() as d:
            cues = clips.read_transcript(_write(os.path.join(d, "a.srt"), SRT))
        return clips.Signals(duration=36.0, levels=levels, cues=cues, scenes=[15.0])

    def test_pauses(self):
        lv = np.array([-20] * 5 + [-60] * 6 + [-20] * 3 + [-60] * 2, float)
        self.assertEqual(clips.pauses(lv, -45, 0.4), [0.8])

    def test_picks_loud_part_between_sentences(self):
        sig = self.signals()
        picked = clips.choose(sig, n=1, min_len=5, max_len=13)
        self.assertEqual(len(picked), 1)
        c = picked[0]
        self.assertGreaterEqual(c["start"], 14.0)
        self.assertLessEqual(c["end"], 28.5)
        self.assertTrue(clips.between_sentences(sig, c["start"]))
        self.assertTrue(clips.between_sentences(sig, c["end"]))
        self.assertGreater(c["why"]["loudness"], 0.5)
        self.assertIn(c["title"], ("Here is the big reveal of Holdshort!",
                                   "It cuts review time in half, and everyone talks about it."))

    def test_no_overlap_sorted_and_deterministic(self):
        sig = self.signals()
        a = clips.choose(sig, n=3, min_len=5, max_len=13)
        b = clips.choose(sig, n=3, min_len=5, max_len=13)
        self.assertEqual(a, b)
        for x, y in zip(a, a[1:]):
            self.assertLessEqual(x["end"], y["start"])
        self.assertEqual([c["id"] for c in a], [f"clip{i:02d}" for i in range(1, len(a) + 1)])

    def test_keyword_moves_the_pick(self):
        sig = self.signals()
        sig.levels[:] = -30.0  # flat audio: only words decide
        plain = clips.choose(sig, n=1, min_len=4, max_len=9)
        kw = clips.choose(sig, n=1, min_len=4, max_len=9, keywords=["wind", "slowly"])
        self.assertNotEqual(plain[0]["start"], kw[0]["start"])
        self.assertEqual(kw[0]["start"], 28.0)

    def test_without_transcript_or_audio_still_plans(self):
        sig = clips.Signals(duration=50.0)
        picked = clips.choose(sig, n=2, min_len=10, max_len=20)
        self.assertTrue(picked)
        for c in picked:
            self.assertLessEqual(c["end"], 50.0)

    def test_ends_never_fall_inside_a_sentence(self):
        sig = self.signals()
        # Cue 3 starts at 9 s inside the sentence that runs 4.5-14 s; it must not be a cut.
        self.assertFalse(clips.between_sentences(sig, 9.0))
        for lo, hi in ((3, 6), (4, 9), (5, 13), (2, 30)):
            for c in clips.choose(sig, n=5, min_len=lo, max_len=hi):
                self.assertTrue(clips.between_sentences(sig, c["start"]), (lo, hi, c))
                self.assertTrue(clips.between_sentences(sig, c["end"]), (lo, hi, c))

    def test_no_legal_cut_is_reported(self):
        sig = self.signals()
        with self.assertRaises(ValueError) as e:
            clips.choose(sig, n=1, min_len=40, max_len=50)  # longer than the 36 s video
        self.assertIn("between sentences", str(e.exception))

    def test_audio_shorter_than_video(self):
        levels = np.full(200, -20.0)  # audio stops at 20 s; video runs 60 s
        sig = clips.Signals(duration=60.0, levels=levels, scenes=[30.0, 45.0])
        r = clips.score_window(sig, 40.0, 55.0, [])
        self.assertEqual(r["why"], {"loudness": -1.0, "speech": 0.0, "hook": 0.0})
        picked = clips.choose(sig, n=3, min_len=10, max_len=20)
        json.dumps(picked, allow_nan=False)  # strict JSON: no NaN anywhere
        self.assertTrue(all(np.isfinite(c["score"]) for c in picked))

    def test_window_partly_past_the_sound_counts_the_silence(self):
        sig = clips.Signals(duration=60.0, levels=np.full(200, -20.0))  # sound for 20 of 60 s
        part = clips.score_window(sig, 10.0, 60.0, [])["why"]
        self.assertAlmostEqual(part["speech"], 0.2, places=2)  # 10 of 50 s have sound
        self.assertEqual(part["loudness"], -1.0)
        full = clips.score_window(sig, 0.0, 20.0, [])["why"]
        self.assertEqual(full["speech"], 1.0)
        self.assertGreater(clips.score_window(sig, 0.0, 20.0, [])["score"],
                           clips.score_window(sig, 10.0, 60.0, [])["score"])

    def test_fallback_windows_respect_min(self):
        # No transcript and no cut points: windows still have to be --min long.
        with self.assertRaises(ValueError) as e:
            clips.choose(clips.Signals(duration=8.0), n=1, min_len=15, max_len=60)
        self.assertIn("shorter than --min", str(e.exception))
        picked = clips.choose(clips.Signals(duration=50.0), n=5, min_len=15, max_len=20)
        self.assertTrue(picked)
        self.assertTrue(all(c["end"] - c["start"] >= 15 - 1e-6 for c in picked), picked)

    def test_full_width_and_arabic_sentence_ends(self):
        for end in ("。", "！", "？", "؟", "｡"):
            cues = [clips.Cue(i * 3.0, i * 3.0 + 2.5, f"part {i}{end}") for i in range(20)]
            picked = clips.choose(clips.Signals(duration=60.0, cues=cues), n=1, min_len=10, max_len=20)
            self.assertEqual(len(picked), 1, end)

    def test_video_end_stays_a_cut_point_after_rounding(self):
        # round(20.0337, 3) is 20.034, above the end; it used to be dropped as out of range.
        for dur in (20.0337, 20.0332, 20.9996):
            sig = clips.Signals(duration=dur, cues=[clips.Cue(0, 4, "Hi there.")])
            picked = clips.choose(sig, n=1, min_len=15, max_len=30)
            self.assertEqual(len(picked), 1, dur)
            self.assertLessEqual(picked[0]["end"], dur)
            self.assertEqual(clips.check({"clips": picked}, dur), [], dur)

    def test_arabic_sentence_ends_with_direction_marks(self):
        for text in ("مرحبا؟\u200f", "\u202bمرحبا؟\u202c", "سلام۔", "مرحبا.\u200e"):
            self.assertTrue(clips.SENTENCE_END.search(clips.clean_text(text)), repr(text))

    def test_bad_lengths(self):
        with self.assertRaises(ValueError):
            clips.choose(clips.Signals(duration=10), min_len=10, max_len=5)

    def test_check_finds_problems(self):
        good = {"sha256": "x", "clips": [{"id": "a", "start": 1, "end": 5}, {"id": "b", "start": 6, "end": 9}]}
        self.assertEqual(clips.check(good, 10, "x"), [])
        bad = {"sha256": "x", "clips": [{"id": "a", "start": 1, "end": 5}, {"id": "a", "start": 4, "end": 12},
                                        {"id": "c/..", "start": 2, "end": 2.5}, {"start": "x"}]}
        text = " | ".join(clips.check(bad, 10, "y"))
        for needle in ("different file", "outside", "id used twice", "overlap", "letters, digits",
                       "shorter than 1 s", "must be numbers"):
            self.assertIn(needle, text)
        self.assertEqual(clips.check({"clips": []}, 10), ["plan has no clips"])

    def test_check_rejects_bad_shapes_instead_of_crashing(self):
        self.assertEqual(clips.check([], 10), ["plan must be a JSON object"])
        self.assertEqual(clips.check(None, 10), ["plan must be a JSON object"])
        for bad in (None, "clip", [1, 2], 7):
            text = " | ".join(clips.check({"clips": [bad]}, 10))
            self.assertIn("must be an object", text, bad)
        for bad_id in ([1], 3, {"a": 1}, 2.5):
            text = " | ".join(clips.check({"clips": [{"id": bad_id, "start": 1, "end": 5}]}, 10))
            self.assertIn("id must be text", text, bad_id)

    def test_check_rejects_odd_numbers(self):
        for start in (10 ** 400, True, "1", 1e999, float("nan")):
            text = " | ".join(clips.check({"clips": [{"start": start, "end": 2}]}, 5))
            self.assertRegex(text, "must be (numbers|finite)", start)

    def test_check_uses_the_same_default_ids_as_render(self):
        # The first clip has no id and renders as clip01; a second clip named clip01 would
        # overwrite its file.
        plan = {"clips": [{"start": 1, "end": 4}, {"id": "clip01", "start": 5, "end": 9}]}
        self.assertIn("id used twice", " | ".join(clips.check(plan, 10)))
        self.assertEqual(clips.clip_id(plan["clips"][0], 1), "clip01")
        same_but_case = {"clips": [{"id": "Intro", "start": 1, "end": 4}, {"id": "intro", "start": 5, "end": 9}]}
        self.assertIn("ignoring case", " | ".join(clips.check(same_but_case, 10)))
        ok = {"clips": [{"start": 1, "end": 4}, {"start": 5, "end": 9}]}
        self.assertEqual(clips.check(ok, 10), [])


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg and ffprobe")
class ClipMediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="v44-")
        cls.video = make_video(os.path.join(cls.dir, "long.mp4"))
        cls.srt = _write(os.path.join(cls.dir, "long.srt"), SRT)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_loudness_and_scenes(self):
        lv = clips.loudness(self.video)
        self.assertAlmostEqual(len(lv) * clips.HOP, 36.0, delta=0.3)
        self.assertGreater(np.median(lv[160:260]) - np.median(lv[20:120]), 20)
        scenes = clips.scene_changes(self.video)
        self.assertTrue(any(abs(s - 15.0) < 0.2 for s in scenes), scenes)

    def test_plan_and_render(self):
        data = clips.plan(self.video, self.srt, n=1, min_len=5, max_len=13)
        c = data["clips"][0]
        self.assertGreaterEqual(c["start"], 14.0)
        self.assertLessEqual(c["end"], 28.5)
        out = os.path.join(self.dir, "out")
        res = clips.render(self.video, data, out, size=(360, 640), fill="blur", fps=30,
                           transcript=self.srt)
        info = clips.probe(os.path.join(out, res[0]["file"]))
        self.assertEqual((info["width"], info["height"]), (360, 640))
        self.assertAlmostEqual(info["fps"], 30.0)
        self.assertAlmostEqual(info["duration"], c["end"] - c["start"], delta=0.15)
        self.assertTrue(info["audio"])
        with open(os.path.join(out, res[0]["captions"]), encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("1\n00:00:00,000 --> "))
        with open(os.path.join(out, "clips.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["clips"][0]["id"], "clip01")

    def test_crop_fill_and_hand_written_plan(self):
        plan = {"clips": [{"id": "intro", "start": 0.0, "end": 3.0}]}  # no sha: written by hand
        res = clips.render(self.video, plan, os.path.join(self.dir, "crop"), size=(180, 320), fill="crop")
        info = clips.probe(os.path.join(self.dir, "crop", res[0]["file"]))
        self.assertEqual((info["width"], info["height"]), (180, 320))

    def test_video_shorter_than_audio(self):
        # 2 s of picture, 5 s of sound: the file says 5 s, but only 2 s can be cut.
        src = os.path.join(self.dir, "short_video.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=160x90:r=10:d=2",
                        "-f", "lavfi", "-i", "sine=d=5", "-c:v", "libx264", "-c:a", "aac", src], check=True)
        info = clips.probe(src)
        self.assertAlmostEqual(info["duration"], 2.0, delta=0.05)
        self.assertAlmostEqual(info["file_duration"], 5.0, delta=0.1)
        tail = {"clips": [{"id": "tail", "start": 3, "end": 5}]}
        self.assertIn("outside", " | ".join(clips.check(tail, info["end"], None, info["start"])))
        with self.assertRaises(ValueError):
            clips.render(src, tail, os.path.join(self.dir, "short_out"))
        out = clips.render(src, {"clips": [{"id": "head", "start": 0, "end": 2}]},
                           os.path.join(self.dir, "short_out"), size=(90, 160), fps=10)
        self.assertAlmostEqual(out[0]["duration"], 2.0, delta=0.15)
        p = clips.plan(src, n=1, min_len=1, max_len=5, scenes=False)
        self.assertTrue(all(c["end"] <= 2.0 + 1e-6 for c in p["clips"]))

    def test_matroska_without_stream_duration(self):
        src = os.path.join(self.dir, "short_video.mkv")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=160x90:r=10:d=2",
                        "-f", "lavfi", "-i", "sine=d=5", "-c:v", "libx264", "-c:a", "libopus", src], check=True)
        self.assertAlmostEqual(clips.probe(src)["duration"], 2.0, delta=0.05)

    def test_audio_shorter_than_real_video(self):
        src = os.path.join(self.dir, "short_audio.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=160x90:r=10:d=6",
                        "-f", "lavfi", "-i", "sine=d=2", "-c:v", "libx264", "-c:a", "aac", src], check=True)
        info = clips.probe(src)
        self.assertAlmostEqual(info["duration"], 6.0, delta=0.05)
        p = clips.plan(src, n=2, min_len=2, max_len=3, scenes=False)
        json.dumps(p, allow_nan=False)
        self.assertEqual(clips.check(p, info["end"], clips.sha256(src), info["start"]), [])
        out = clips.render(src, p, os.path.join(self.dir, "short_audio_out"), size=(90, 160), fps=10)
        self.assertEqual(len(out), len(p["clips"]))

    def _delayed(self, ext, audio_codec):
        """5 s of sound from 0 s; 2 s of picture that starts at 3 s."""
        v = os.path.join(self.dir, "pic.mp4")
        a = os.path.join(self.dir, "snd.m4a")
        out = os.path.join(self.dir, f"delayed.{ext}")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=160x90:r=10:d=2",
                        "-c:v", "libx264", v], check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=d=5", "-c:a", "aac", a],
                       check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-itsoffset", "3", "-i", v, "-i", a, "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-c:a", audio_codec, out], check=True)
        return out

    def test_video_that_starts_after_the_sound(self):
        for ext, codec in (("mp4", "copy"), ("mkv", "libopus")):
            with self.subTest(ext):
                src = self._delayed(ext, codec)
                info = clips.probe(src)
                self.assertAlmostEqual(info["start"], 3.0, delta=0.05)
                self.assertAlmostEqual(info["end"], 5.0, delta=0.05)
                self.assertAlmostEqual(info["duration"], 2.0, delta=0.05)
                head = {"clips": [{"id": "head", "start": 0, "end": 2}]}
                self.assertIn("outside the picture", " | ".join(clips.check(head, info["end"], None, info["start"])))
                with self.assertRaises(ValueError):
                    clips.render(src, head, os.path.join(self.dir, f"delayed_{ext}"))
                pic = {"clips": [{"id": "pic", "start": 3, "end": 5}]}
                self.assertEqual(clips.check(pic, info["end"], None, info["start"]), [])
                out = clips.render(src, pic, os.path.join(self.dir, f"delayed_{ext}"), size=(90, 160), fps=10)
                self.assertAlmostEqual(out[0]["duration"], 2.0, delta=0.15)
                p = clips.plan(src, n=1, min_len=1, max_len=5, scenes=False)
                for c in p["clips"]:
                    self.assertGreaterEqual(c["start"], info["start"] - 1e-6)
                    self.assertLessEqual(c["end"], info["end"] + 1e-6)
                self.assertEqual(clips.check(p, info["end"], clips.sha256(src), info["start"]), [])
                # Loudness is laid on the file's timeline from 0 s: 5 s of tone, 50 values.
                self.assertAlmostEqual(len(clips.loudness(src)), 50, delta=1)

    def test_sound_that_starts_after_the_picture(self):
        src = os.path.join(self.dir, "late_sound.mp4")
        v = os.path.join(self.dir, "pic6.mp4")
        a = os.path.join(self.dir, "snd2.m4a")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=160x90:r=10:d=6",
                        "-c:v", "libx264", v], check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=d=2", "-c:a", "aac", a],
                       check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", v, "-itsoffset", "3", "-i", a, "-map", "0:v",
                        "-map", "1:a", "-c", "copy", src], check=True)
        lv = clips.loudness(src)
        self.assertGreater(len(lv), 45)  # silence padded in front of the late sound
        self.assertLess(float(np.max(lv[:25])), -60)  # first 2.5 s are silent
        self.assertGreater(float(np.min(lv[32:48])), -30)  # tone (about -21 dB) from 3 s to 5 s

    def test_anamorphic_source_keeps_its_shape(self):
        # 144x108 stored with 4:3 pixels is a 16:9 picture (192x108 on screen).
        src = os.path.join(self.dir, "anamorphic.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=white:s=144x108:r=10:d=2",
                        "-vf", "setsar=4/3", "-c:v", "libx264", "-pix_fmt", "yuv420p", src], check=True)
        out = clips.render(src, {"clips": [{"id": "wide", "start": 0, "end": 1.5}]},
                           os.path.join(self.dir, "anamorphic_out"), size=(180, 320), fill="blur", fps=10)
        mp4 = os.path.join(self.dir, "anamorphic_out", out[0]["file"])
        p = subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.5", "-i", mp4, "-frames:v", "1",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
        frame = np.frombuffer(p.stdout, np.uint8).reshape(320, 180)
        band = int(np.sum(frame[:, 90] > 235))  # rows of the sharp white foreground
        self.assertAlmostEqual(band, 180 * 9 / 16, delta=6)  # about 101 rows, not 135 (4:3)

    def test_clip_from_a_silent_source_says_so(self):
        src = os.path.join(self.dir, "no_sound.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=160x90:r=10:d=3",
                        "-c:v", "libx264", src], check=True)
        out = clips.render(src, {"clips": [{"id": "quiet", "start": 0, "end": 2}]},
                           os.path.join(self.dir, "no_sound_out"), size=(90, 160), fps=10)
        self.assertIs(out[0]["audio"], False)

    def test_clip_without_sound_says_so(self):
        src = os.path.join(self.dir, "early_sound.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=160x90:r=10:d=10",
                        "-f", "lavfi", "-i", "sine=d=3", "-c:v", "libx264", "-c:a", "aac", src], check=True)
        out = clips.render(src, {"clips": [{"id": "late", "start": 5, "end": 9}, {"id": "early", "start": 0, "end": 2.5}]},
                           os.path.join(self.dir, "early_sound_out"), size=(90, 160), fps=10)
        by_id = {c["id"]: c for c in out}
        self.assertIs(by_id["late"]["audio"], False)
        self.assertIs(by_id["early"]["audio"], True)

    def test_render_refuses_bad_plan(self):
        with self.assertRaises(ValueError):
            clips.render(self.video, {"clips": [{"start": 30, "end": 50}]}, os.path.join(self.dir, "bad"))

    def test_cli_check(self):
        p = _write(os.path.join(self.dir, "p.json"), json.dumps({"clips": [{"start": 1, "end": 4}]}))
        self.assertEqual(clips.main(["check", self.video, p]), 0)


# ---------------------------------------------------------------- effects
class TrackTests(unittest.TestCase):
    def test_constant_and_keys(self):
        self.assertEqual(effects.Track(3)(10), 3.0)
        t = effects.Track([[0, 0], [1, 10, "easeInOutCubic"], [2, 10]])
        self.assertEqual(t(-1), 0)
        self.assertEqual(t(0.5), 5.0)
        self.assertLess(t(0.25), 2.5)  # slow start
        self.assertEqual(t(1.5), 10)
        self.assertEqual(t(9), 10)

    def test_all_easings_hit_ends(self):
        for name, f in effects.EASINGS.items():
            if name == "hold":
                continue
            self.assertAlmostEqual(f(0.0), 0.0, places=6, msg=name)
            self.assertAlmostEqual(f(1.0), 1.0, places=6, msg=name)

    def test_hold(self):
        t = effects.Track([[0, 1], [1, 5, "hold"]])
        self.assertEqual(t(0.99), 1)
        self.assertEqual(t(1.0), 5)

    def test_interior_hold_keyframe_has_its_own_value(self):
        t = effects.Track([[0, 0], [1, 1, "hold"], [2, 2]])
        self.assertEqual(t(0.5), 0)
        self.assertEqual(t(1.0), 1)
        self.assertEqual(t(1.5), 1.5)
        lin = effects.Track([[0, 0], [1, 10], [2, 0]])
        self.assertEqual((lin(1.0), lin(0.5), lin(1.5)), (10, 5, 5))

    def test_errors(self):
        for bad in ([], [[1, 0], [0, 1]], [[0, 1, "wobble"]], [[0]], "x"):
            with self.assertRaises(ValueError, msg=bad):
                effects.Track(bad)


class SimulationTests(unittest.TestCase):
    scene = {"duration": 1.0, "seed": 3, "emitters": [
        {"preset": "sparks", "x": [[0, 0.2], [1, 0.8, "easeOutCubic"]], "y": 0.7},
        {"preset": "magic", "start": 0.2}]}

    def digest(self, scene, size=(90, 160)):
        h = hashlib.sha256()
        for fr in effects.Simulation(scene, size, 15).run():
            h.update(fr.tobytes())
        return h.hexdigest()

    def test_same_seed_same_frames(self):
        self.assertEqual(self.digest(self.scene), self.digest(self.scene))
        other = dict(self.scene, seed=4)
        self.assertNotEqual(self.digest(self.scene), self.digest(other))

    def test_frames_have_alpha_and_start_empty(self):
        sim = effects.Simulation({"duration": 1.0, "emitters": [{"preset": "magic", "start": 0.5}]},
                                 (90, 160), 10)
        frames = list(sim.run())
        self.assertEqual(len(frames), 10)
        self.assertEqual(frames[0].shape, (160, 90, 4))
        self.assertEqual(int(frames[2][..., 3].max()), 0)  # before the burst
        self.assertGreater(int(frames[6][..., 3].max()), 100)

    def test_burst_dies_out(self):
        sim = effects.Simulation({"duration": 2.0, "emitters": [{"preset": "magic"}]}, (90, 160), 10)
        frames = list(sim.run())
        self.assertEqual(int(frames[-1][..., 3].max()), 0)
        self.assertEqual(len(sim.parts[0]["x"]), 0)

    def test_rate_track_stops_emitting(self):
        scene = {"duration": 2.0, "emitters": [{"preset": "fire", "rate": [[0, 400], [0.5, 0, "linear"]]}]}
        sim = effects.Simulation(scene, (90, 160), 10)
        list(sim.run())
        self.assertEqual(len(sim.parts[0]["x"]), 0)

    def test_confetti_paints_palette_colours(self):
        sim = effects.Simulation({"duration": 0.4, "seed": 1, "emitters": [
            {"preset": "confetti", "y": 0.5, "burst": 6, "spread": 120}]}, (360, 640), 10)
        fr = list(sim.run())[-1]
        solid = fr[fr[..., 3] > 0][:, :3].astype(int)
        self.assertGreater(len(solid), 0)
        palette = np.array(effects.PRESETS["confetti"]["palette"])
        dist = np.abs(solid[:, None, :] - palette[None, :, :]).max(axis=2).min(axis=1)
        # Pieces are painted in their own colours; only overlaps mix two of them.
        self.assertGreater(float(np.mean(dist <= 2)), 0.9)

    def test_scene_errors(self):
        for scene in ({"emitters": []}, {"emitters": [{"preset": "smoke"}]},
                      {"emitters": [{"preset": "fire", "wind": 3}]}, {"duration": 0, "emitters": [{"preset": "fire"}]}):
            with self.assertRaises(ValueError, msg=scene):
                effects.Simulation(scene, (10, 10), 5)


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg and ffprobe")
class EffectMediaTests(unittest.TestCase):
    def test_render_overlay_with_alpha_and_apply(self):
        with tempfile.TemporaryDirectory() as d:
            scene = {"duration": 1.0, "seed": 2, "emitters": [{"preset": "sparks", "y": 0.8}]}
            mov = os.path.join(d, "fx.mov")
            self.assertEqual(effects.render(scene, mov, (90, 160), 15), 15)
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                                "-show_entries", "stream=pix_fmt,nb_read_frames,width,height",
                                "-of", "json", mov], capture_output=True, text=True, check=True)
            s = json.loads(r.stdout)["streams"][0]
            self.assertEqual((s["pix_fmt"], int(s["nb_read_frames"]), s["width"], s["height"]),
                             ("argb", 15, 90, 160))
            src = os.path.join(d, "in.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=90x160:r=15:d=2", "-pix_fmt", "yuv420p", src], check=True)
            out = effects.apply(src, scene, os.path.join(d, "out.mp4"), at=0.5)
            info = clips.probe(out)
            self.assertAlmostEqual(info["duration"], 2.0, delta=0.1)
            # Frame at 1.0 s has sparks; frame at 0.2 s (before `at`) is still black.
            def frame_max(t):
                p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", out, "-frames:v", "1",
                                    "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
                return max(p.stdout)
            self.assertLess(frame_max(0.2), 30)
            self.assertGreater(frame_max(1.0), 100)

    def test_apply_removes_its_temporary_overlay(self):
        with tempfile.TemporaryDirectory() as d:
            scene = {"duration": 0.5, "seed": 1, "emitters": [{"preset": "sparks"}]}
            src = os.path.join(d, "in.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=64x64:r=10:d=1", "-pix_fmt", "yuv420p", src], check=True)
            scratch = os.path.join(d, "tmp")
            os.mkdir(scratch)
            old, tempfile.tempdir = tempfile.tempdir, scratch
            try:
                effects.apply(src, scene, os.path.join(d, "ok.mp4"))
                self.assertEqual(os.listdir(scratch), [])
                with self.assertRaises(RuntimeError):  # FFmpeg cannot write here
                    effects.apply(src, scene, os.path.join(d, "missing", "out.mp4"))
                self.assertEqual(os.listdir(scratch), [])
            finally:
                tempfile.tempdir = old
            keep = os.path.join(d, "keep.mov")
            effects.apply(src, scene, os.path.join(d, "ok2.mp4"), overlay_path=keep)
            self.assertTrue(os.path.exists(keep))

    def test_overlay_follows_rotation_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            plain = os.path.join(d, "plain.mp4")
            src = os.path.join(d, "rotated.mp4")  # stored 96x64, plays as 64x96
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=96x64:r=10:d=1", "-pix_fmt", "yuv420p", plain], check=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-display_rotation", "90", "-i", plain,
                            "-c", "copy", src], check=True)
            self.assertEqual(effects.display_size(src), (64, 96, 10))
            self.assertEqual(effects.display_size(plain), (96, 64, 10))
            mov = os.path.join(d, "fx.mov")
            out = effects.apply(src, {"duration": 0.5, "emitters": [{"preset": "sparks"}]},
                                os.path.join(d, "out.mp4"), overlay_path=mov)
            def size(path):
                r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height", "-of", "csv=p=0", path],
                                   capture_output=True, text=True, check=True)
                return r.stdout.strip()
            self.assertEqual(size(mov), "64,96")
            self.assertEqual(size(out), "64,96")

    def test_apply_with_lgpl_encoder(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "in.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=64x64:r=10:d=1", "-pix_fmt", "yuv420p", src], check=True)
            out = effects.apply(src, {"duration": 0.5, "emitters": [{"preset": "sparks"}]},
                                os.path.join(d, "out.mp4"), vcodec="mpeg4")
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=codec_name", "-of", "csv=p=0", out], capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), "mpeg4")


# ---------------------------------------------------------------- publish
@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg and ffprobe")
class PublishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="v44pub-")
        for name, size, dur in (("clip01.mp4", "108x192", 3), ("clip02.mp4", "192x108", 2)):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            f"color=c=gray:s={size}:r=10:d={dur}", "-pix_fmt", "yuv420p",
                            os.path.join(cls.dir, name)], check=True)
        _write(os.path.join(cls.dir, "clips.json"), json.dumps({"clips": [
            {"id": "clip01", "file": "clip01.mp4", "title": "Here is the big reveal"},
            {"id": "clip02", "file": "clip02.mp4"}]}))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_limits_file_names_its_source(self):
        lim = publish.load_platforms()
        self.assertIn("socialync.io", lim["source"])
        self.assertEqual(set(lim["platforms"]), {"tiktok", "reels", "shorts"})

    def test_plan_checks_and_calendar(self):
        data = publish.plan(self.dir, dt.date(2026, 12, 21), "18:00", ["tiktok", "shorts"],
                            hashtags=["videostar", "#holdshort"])
        self.assertEqual(len(data["posts"]), 4)
        first = data["posts"][0]
        self.assertEqual(first["when"], "2026-12-21T18:00:00+02:00")
        self.assertEqual(data["posts"][2]["when"], "2026-12-22T18:00:00+02:00")
        self.assertTrue(first["caption"].endswith("#videostar #holdshort"))
        res = {c["check"]: c["ok"] for c in first["checks"]}
        self.assertTrue(res["length"] and res["aspect"] and res["caption"] and res["hashtags"])
        landscape = {c["check"]: c["ok"] for c in data["posts"][2]["checks"]}
        self.assertFalse(landscape["aspect"])

        ics = publish.calendar(data, stamp=dt.datetime(2026, 12, 18, tzinfo=dt.timezone.utc))
        self.assertEqual(ics.count("BEGIN:VEVENT"), 4)
        self.assertIn("DTSTART:20261221T160000Z", ics)  # 18:00 in Jerusalem in winter
        self.assertTrue(all(len(line.encode()) <= 75 for line in ics.split("\r\n")))
        self.assertEqual(ics, publish.calendar(data, stamp=dt.datetime(2026, 12, 18, tzinfo=dt.timezone.utc)))

    def test_calendar_uids_differ_between_projects(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        post = {"clip": "clip01.mp4", "platform": "tiktok", "when": "2026-12-21T18:00:00+02:00",
                "caption": "hi"}
        def uids(folder):
            ics = publish.calendar({"clips_dir": folder, "posts": [dict(post)]}, stamp=stamp)
            return [line for line in ics.splitlines() if line.startswith("UID:")]
        a, b = uids("/work/project-a/clips"), uids("/work/project-b/clips")
        self.assertNotEqual(a, b)
        self.assertEqual(a, uids("/work/project-a/clips"))  # stable on a second export

    def test_moved_post_keeps_its_uid_and_raises_sequence(self):
        post = {"clip": "clip01.mp4", "platform": "tiktok", "caption": "hi"}
        def export(when, stamp):
            ics = publish.calendar({"clips_dir": "/work/p/clips", "posts": [dict(post, when=when)]},
                                   stamp=stamp)
            lines = ics.splitlines()
            return ([x for x in lines if x.startswith("UID:")], int(next(x for x in lines if x.startswith("SEQUENCE:"))[9:]),
                    next(x for x in lines if x.startswith("DTSTART:")))
        first = export("2026-12-21T18:00:00+02:00", dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))
        moved = export("2026-12-21T19:00:00+02:00", dt.datetime(2026, 12, 2, tzinfo=dt.timezone.utc))
        self.assertEqual(first[0], moved[0])
        self.assertGreater(moved[1], first[1])
        self.assertEqual((first[2], moved[2]), ("DTSTART:20261221T160000Z", "DTSTART:20261221T170000Z"))

    def test_calendar_reads_a_time_without_offset_in_the_plan_zone(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        data = {"clips_dir": "/x", "timezone": "Asia/Jerusalem",
                "posts": [{"clip": "c.mp4", "platform": "tiktok", "when": "2026-12-21T18:00:00", "caption": "x"}]}
        old = os.environ.get("TZ")
        try:
            for tz in ("UTC", "America/New_York"):
                os.environ["TZ"] = tz
                time.tzset()
                ics = publish.calendar(data, stamp=stamp)
                self.assertIn("DTSTART:20261221T160000Z", ics, tz)  # 18:00 in Jerusalem
        finally:
            if old is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old
            time.tzset()

    def test_calendar_refuses_an_offset_that_does_not_match_the_zone(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        data = {"clips_dir": "/x", "timezone": "Asia/Jerusalem",
                "posts": [{"clip": "c.mp4", "platform": "tiktok", "when": "2027-04-01T18:00:00+02:00", "caption": "x"}]}
        with self.assertRaises(ValueError) as e:  # Jerusalem is +03:00 on 1 April 2027
            publish.calendar(data, stamp=stamp)
        self.assertIn("+03:00", str(e.exception))
        data["posts"][0]["when"] = "2027-04-01T18:00:00+03:00"
        self.assertIn("DTSTART:20270401T150000Z", publish.calendar(data, stamp=stamp))

    def test_calendar_needs_the_zone_only_for_times_without_offset(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        data = {"clips_dir": "/x", "timezone": "IST",
                "posts": [{"clip": "c.mp4", "platform": "tiktok", "when": "2026-12-21T18:00:00+02:00", "caption": "x"}]}
        self.assertIn("DTSTART:20261221T160000Z", publish.calendar(data, stamp=stamp))

    def test_unknown_zone_with_a_time_without_offset_is_explained(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        data = {"clips_dir": "/x", "timezone": "IST",
                "posts": [{"clip": "c.mp4", "platform": "tiktok", "when": "2026-12-21T18:00:00", "caption": "x"}]}
        with self.assertRaises(ValueError) as e:
            publish.calendar(data, stamp=stamp)
        self.assertIn("not a known time zone", str(e.exception))

    def test_calendar_takes_utc_times_and_refuses_times_in_the_spring_gap(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        def cal(when):
            return publish.calendar({"clips_dir": "/x", "timezone": "Asia/Jerusalem", "posts": [
                {"clip": "c.mp4", "platform": "tiktok", "when": when, "caption": "x"}]}, stamp=stamp)
        self.assertIn("DTSTART:20261221T160000Z", cal("2026-12-21T16:00:00Z"))
        self.assertIn("DTSTART:20261221T160000Z", cal("2026-12-21T16:00:00+00:00"))
        for when in ("2027-03-26T02:30:00+03:00", "2027-03-26T02:30:00+02:00"):
            with self.assertRaises(ValueError) as e:  # 02:30 is skipped that night
                cal(when)
            self.assertIn("use 03:30", str(e.exception))

    def test_calendar_keeps_seconds_of_a_time_without_offset(self):
        stamp = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        data = {"clips_dir": "/x", "timezone": "Asia/Jerusalem",
                "posts": [{"clip": "c.mp4", "platform": "tiktok", "when": "2026-12-21T18:00:45", "caption": "x"}]}
        self.assertIn("DTSTART:20261221T160045Z", publish.calendar(data, stamp=stamp))

    def test_check_reports_a_clip_missing_from_a_moved_plan(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "A"), os.path.join(d, "B")
            shutil.copytree(self.dir, a)
            data = publish.plan(a, dt.date(2026, 12, 21), "18:00", ["tiktok"])
            shutil.copytree(a, b)
            os.remove(os.path.join(b, "clip02.mp4"))
            fails = publish.recheck(json.loads(json.dumps(data)), b)
            self.assertTrue(any("clip02.mp4" in x and "missing" in x for x in fails), fails)

    def test_check_reads_the_clips_beside_a_moved_plan(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "A"), os.path.join(d, "B")
            shutil.copytree(self.dir, a)
            data = publish.plan(a, dt.date(2026, 12, 21), "18:00", ["tiktok"])
            with open(os.path.join(a, "posts.json"), "w", encoding="utf-8") as f:
                json.dump(data, f)
            shutil.copytree(a, b)
            # In the copy, clip01 is re-rendered landscape: its check has to fail.
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=192x108:r=10:d=3",
                            "-pix_fmt", "yuv420p", os.path.join(b, "clip01.mp4")], check=True)
            with open(os.path.join(b, "posts.json"), encoding="utf-8") as f:
                moved = json.load(f)
            fails = publish.recheck(moved, b)
            self.assertTrue(any("clip01.mp4" in x and "aspect" in x for x in fails), fails)

    def test_recheck_catches_edited_caption(self):
        data = publish.plan(self.dir, dt.date(2026, 12, 21), "09:30", ["reels"])
        data["posts"][0]["caption"] = "x" * 2201 + " " + " ".join(f"#t{i}" for i in range(31))
        fails = publish.recheck(data, self.dir)
        text = " ".join(fails)
        self.assertIn("caption", text)
        self.assertIn("hashtags", text)
        self.assertIn("clip02.mp4 on reels: aspect", text)

    def test_shorts_title_and_long_warning(self):
        spec = publish.load_platforms()["platforms"]["shorts"]
        post = {"caption": "ok", "title": "t" * 101}
        checks = publish.check_post(post, spec, {"duration": 75.0, "width": 1080, "height": 1920})
        got = {c["check"]: c["ok"] for c in checks}
        self.assertFalse(got["title"])
        self.assertIsNone(got["length warning"])
        self.assertTrue(got["length"])

    def test_unknown_platform(self):
        with self.assertRaises(ValueError):
            publish.plan(self.dir, dt.date(2026, 12, 21), "18:00", ["myspace"])


if __name__ == "__main__":
    unittest.main()


class DaylightSavingTests(unittest.TestCase):
    """Asia/Jerusalem: clocks went back on 2026-10-25 at 02:00 and go forward on 2027-03-26."""

    zone = publish.ZoneInfo("Asia/Jerusalem")

    def test_time_in_the_spring_gap_moves_forward(self):
        when, note = publish.local_time(dt.date(2027, 3, 26), 2, 30, self.zone)
        self.assertEqual(when.strftime("%H:%M %z"), "03:30 +0300")
        self.assertIn("does not exist", note)
        # The moved time is a real one: round trip through UTC gives it back.
        self.assertEqual(when.astimezone(dt.timezone.utc).astimezone(self.zone), when)

    def test_time_in_the_autumn_overlap_takes_the_first(self):
        when, note = publish.local_time(dt.date(2026, 10, 25), 1, 30, self.zone)
        self.assertEqual(when.strftime("%H:%M %z"), "01:30 +0300")
        self.assertIn("happens twice", note)

    def test_ordinary_time_has_no_note(self):
        when, note = publish.local_time(dt.date(2026, 12, 21), 18, 0, self.zone)
        self.assertEqual((when.strftime("%H:%M %z"), note), ("18:00 +0200", None))
        _, note = publish.local_time(dt.date(2027, 3, 26), 18, 0, self.zone)
        self.assertIsNone(note)
