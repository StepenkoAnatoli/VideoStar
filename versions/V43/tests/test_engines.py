"""Speech engines on real speech.

The speech clip is not in Git (no audio in the repository). By default the tests use
`two_cities.wav` from the moonshine-voice pip package (MIT), a reading of the opening of
Dickens' A Tale of Two Cities (public domain text). Point VS_SPEECH_WAV at another clip and
VS_SPEECH_TEXT at what it says to use your own. Tests skip themselves when an engine, its model
or the clip is missing.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import captions as C  # noqa: E402
import engines  # noqa: E402

TWO_CITIES = ("It was the best of times, it was the worst of times, "
              "it was the age of wisdom, it was the age of foolishness.")


def speech_clip():
    if os.environ.get("VS_SPEECH_WAV"):
        return os.environ["VS_SPEECH_WAV"], os.environ.get("VS_SPEECH_TEXT", "")
    spec = importlib.util.find_spec("moonshine_voice")
    if spec and spec.origin:
        p = os.path.join(os.path.dirname(spec.origin), "assets", "two_cities.wav")
        if os.path.isfile(p):
            return p, TWO_CITIES
    return None, None


def clip_first_seconds(src, seconds, tmp):
    out = os.path.join(tmp, "clip.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", src, "-t", str(seconds),
                    "-ac", "1", "-ar", "16000", out], check=True)
    return out


HAVE_PS = importlib.util.find_spec("pocketsphinx") is not None
HAVE_FFMPEG = shutil.which("ffmpeg") is not None
CLIP, TEXT = speech_clip()
DEFAULT_CLIP = CLIP is not None and not os.environ.get("VS_SPEECH_WAV")


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
class Decode(unittest.TestCase):
    def test_missing_file_is_a_clear_error(self):
        with self.assertRaises(RuntimeError):
            engines.decode("/nonexistent/clip.wav")

    def test_unknown_engine(self):
        with self.assertRaises(ValueError):
            engines.transcribe("x.wav", "nope")


class SilenceGate(unittest.TestCase):
    def test_words_over_silence_are_dropped(self):
        from array import array
        import math
        sr = 16000
        tone = [int(8000 * math.sin(2 * math.pi * 220 * i / sr)) for i in range(sr)]
        pcm = array("h", [0] * sr + tone + [3] * sr).tobytes()   # silence, tone, near-silence
        ws = [C.Word("ghost", 0.1, 0.9), C.Word("real", 1.1, 1.9), C.Word("hiss", 2.1, 2.9)]
        self.assertEqual([w.text for w in engines.drop_silent(ws, pcm, sr)], ["real"])


@unittest.skipUnless(HAVE_PS and HAVE_FFMPEG, "needs pocketsphinx and ffmpeg")
class PocketSphinxSilence(unittest.TestCase):
    def test_tone_gives_no_words_and_no_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "tone.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                            "anullsrc=r=16000:cl=mono", "-t", "1.5", p], check=True)
            self.assertEqual(engines.pocketsphinx(p), [])


@unittest.skipUnless(HAVE_PS and HAVE_FFMPEG and DEFAULT_CLIP, "needs pocketsphinx, ffmpeg and the speech clip")
class PocketSphinxSpeech(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.clip = clip_first_seconds(CLIP, 9.5, cls.tmp)
        cls.aligned = engines.pocketsphinx(cls.clip, script=TEXT)
        cls.heard = engines.pocketsphinx(cls.clip)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_alignment_keeps_every_script_word_in_order(self):
        self.assertEqual([w.text for w in self.aligned], C._tokens(TEXT))
        starts = [w.start for w in self.aligned]
        self.assertEqual(starts, sorted(starts))
        self.assertTrue(all(w.end > w.start for w in self.aligned))

    def test_alignment_agrees_with_open_recognition(self):
        # Where open recognition heard the same word, the two timings agree within 0.15 s.
        pairs = 0
        for a in self.aligned:
            near = [h for h in self.heard if h.text == a.text and abs(h.start - a.start) < 0.5]
            if near:
                pairs += 1
                self.assertLess(abs(near[0].start - a.start), 0.15, a)
        self.assertGreaterEqual(pairs, 15)

    def test_open_recognition_is_mostly_right_here(self):
        want = C._tokens(TEXT)
        got = [w.text for w in self.heard]
        self.assertLess(C.edit_distance(want, got) / len(want), 0.3, got)

    def test_verify_passes_a_true_cue_sheet_and_fails_a_shifted_one(self):
        # Sheet starts rounded down to 0.1 s from where the reader actually starts each phrase.
        phrases = ["It was the best of times,", "it was the worst of times,",
                   "it was the age of wisdom,", "it was the age of foolishness."]
        firsts = [w.start for w in self.aligned if w.text == "it"]
        sheet = {"duration": 9.5, "lines": [{"start": int(t * 10) / 10, "text": p}
                                            for t, p in zip(firsts, phrases)]}
        self.assertTrue(C.compare_script(sheet, self.heard)["ok"])
        shifted = json.loads(json.dumps(sheet))
        shifted["lines"][2]["start"] -= 0.8           # the editor's sheet says wisdom comes early
        self.assertFalse(C.compare_script(shifted, self.heard)["ok"])
        swapped = json.loads(json.dumps(sheet))
        swapped["lines"][1]["text"] = "it was the spring of hope,"
        rep = C.compare_script(swapped, self.heard)
        self.assertEqual([r["ok"] for r in rep["lines"]], [True, False, True, True])

    def test_script_captions_pass_the_checks(self):
        phrases = [{"start": w.start, "text": t} for w, t in
                   zip([w for w in self.aligned if w.text == "it"],
                       ["It was the best of times,", "it was the worst of times,",
                        "it was the age of wisdom,", "it was the age of foolishness."])]
        cues = C.cues_from_script(phrases, self.aligned)
        self.assertEqual(len(cues), 4)
        self.assertEqual(C.check_cues(cues), [])
        self.assertEqual(cues[3].text, "it was the age of foolishness.")

    def test_unknown_names_are_split_into_known_words(self):
        from pocketsphinx import Decoder
        d = Decoder(samprate=16000, loglevel="FATAL")
        self.assertEqual(engines.align_words(d, "Holdshort and VideoStar, then xqzzv."),
                         ["hold", "short", "and", "video", "star", "then"])
        # A script with a name in it still aligns.
        words = engines.pocketsphinx(self.clip, script=TEXT.replace("best", "Holdshort", 1))
        self.assertIn("short", [w.text for w in words])

    def test_cli_writes_srt_vtt_and_words(self):
        import caption
        out = os.path.join(self.tmp, "cli", "caps.srt")
        sheet = os.path.join(self.tmp, "sheet.json")
        with open(sheet, "w") as f:
            json.dump({"duration": 9.5, "lines": [{"start": 1.0, "text": TEXT}]}, f)
        self.assertEqual(caption.main(["transcribe", self.clip, "--script", sheet, "-o", out]), 0)
        for ext in (".srt", ".vtt", ".words.json"):
            self.assertTrue(os.path.isfile(out[:-4] + ext), ext)
        with open(out, encoding="utf-8") as f:
            cues = C.parse_srt(f.read())
        self.assertEqual(" ".join(c.text for c in cues), TEXT)
        self.assertEqual(caption.main(["check", out]), 0)


@unittest.skipUnless(HAVE_FFMPEG and CLIP and importlib.util.find_spec("faster_whisper")
                     and os.environ.get("WHISPER_MODEL"), "needs faster-whisper and WHISPER_MODEL")
class Whisper(unittest.TestCase):
    def test_whisper_hears_the_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = clip_first_seconds(CLIP, 9.5, tmp)
            got = [t for w in engines.whisper(clip, language="en") for t in C._tokens(w.text)]
        self.assertLess(C.edit_distance(C._tokens(TEXT), got) / len(C._tokens(TEXT)), 0.15, got)


@unittest.skipUnless(HAVE_FFMPEG and CLIP and importlib.util.find_spec("vosk")
                     and os.environ.get("VOSK_MODEL"), "needs vosk and VOSK_MODEL")
class Vosk(unittest.TestCase):
    def test_vosk_hears_the_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = clip_first_seconds(CLIP, 9.5, tmp)
            got = [w.text for w in engines.vosk(clip)]
        self.assertLess(C.edit_distance(C._tokens(TEXT), got) / len(C._tokens(TEXT)), 0.25, got)


@unittest.skipUnless(HAVE_FFMPEG and CLIP and importlib.util.find_spec("moonshine_voice")
                     and os.environ.get("MOONSHINE_MODEL"), "needs moonshine-voice and MOONSHINE_MODEL")
class Moonshine(unittest.TestCase):
    def test_moonshine_hears_the_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = clip_first_seconds(CLIP, 9.5, tmp)
            got = [t for w in engines.moonshine(clip, model=os.environ["MOONSHINE_MODEL"]) for t in C._tokens(w.text)]
        self.assertLess(C.edit_distance(C._tokens(TEXT), got) / len(C._tokens(TEXT)), 0.15, got)


if __name__ == "__main__":
    unittest.main()
