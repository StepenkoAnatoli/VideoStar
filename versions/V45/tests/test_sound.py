import os, shutil, tempfile, unittest
import numpy as np
from director import score, sound, soundtrack, voice

SR = sound.SR


def tone(d, f=220.0, rate=24000):
    t = np.arange(int(d * rate)) / rate
    return 0.3 * np.sin(2 * np.pi * f * t)


def script(*lines, **k):
    return {"lines": [{"id": i, "text": t, "at": a, "by": b, **x} for i, t, a, b, x in lines], **k}


ONE = script(("could", "This could be Grok.", 1.0, 3.0, {"critical": ["Grok"], "accept": {"Grok": ["groc"]}}))


class Files(unittest.TestCase):
    def test_a_file_reads_back_and_clipping_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a", "x.wav")
            x = np.stack([tone(.2, rate=SR), -tone(.2, rate=SR)], 1)
            sound.write(p, x)
            self.assertLess(np.abs(sound.read(p) - x).max(), 1e-4)
            with self.assertRaises(ValueError):
                sound.write(p, x * 4)

    def test_resample_keeps_length_level_and_pitch(self):
        y = sound.resample(tone(1), 24000, SR)
        self.assertEqual(len(y), SR)
        self.assertAlmostEqual(np.abs(y[SR // 4:-SR // 4]).max(), 0.3, 2)
        self.assertAlmostEqual(np.argmax(np.abs(np.fft.rfft(y))), 220, delta=1)


class Voice(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = d.name

    def test_trims_and_times_a_line(self):
        r = voice.make(ONE, self.d, lambda t, o: (np.concatenate([np.zeros(12000), tone(1), np.zeros(12000)]), 24000))
        self.assertEqual(r["problems"], [])
        self.assertAlmostEqual(r["lines"]["could"], 1.0, 2)

    def test_a_lower_voice_is_longer(self):
        r = voice.make({**ONE, "semitones": -12}, self.d, lambda t, o: (tone(.9), 24000))
        self.assertAlmostEqual(r["lines"]["could"], 1.8, 2)

    def test_too_long_overlapping_and_silent_lines(self):
        s = script(("a", "One", 0, 1, {}), ("b", "Two", 1.05, 3, {}), ("c", "Three", 4, 5, {}))
        r = voice.make(s, self.d, lambda t, o: ({"One": tone(1), "Two": tone(2.5), "Three": np.zeros(99)}[t], 24000))
        self.assertEqual([p.split(":")[0] for p in r["problems"]], ["c", "a", "b"])

    def test_says_the_phonemes_when_given(self):
        said = []
        voice.make(script(("a", "Grok", 0, 2, {"say": "ɡɹˈɑːk"})), self.d, lambda t, o: (said.append(t), (tone(1), 24000))[1])
        self.assertEqual(said, ["ɡɹˈɑːk"])

    def test_bad_scripts(self):
        for s in ({}, script(("A b", "x", 0, 1, {})), script(("a", "", 0, 1, {})), script(("a", "x", 1, 1, {})), script(("a", "x", 0, 1, {"critical": ["y"]})),
                  script(("a", "x", 0, 1, {}), ("a", "x", 2, 3, {}))):
            self.assertTrue(voice.validate(s), s)

    def test_the_fault_this_was_written_for(self):
        p = voice.compare(ONE["lines"][0], " This could be wrong.")
        self.assertEqual((p["severity"], p["lost"]), (3, ["grok"]))

    def test_an_accepted_spelling_and_case(self):
        for heard in ("this could be GROC", "This could be Grok!"):
            self.assertIsNone(voice.compare(ONE["lines"][0], heard))

    def test_a_dropped_word_is_allowed_a_dropped_line_is_not(self):
        l = {"id": "a", "text": "Another that learned to reason"}
        self.assertIsNone(voice.compare(l, "another learned to reason"))
        self.assertEqual(voice.compare(l, "")["severity"], 2)

    def test_one_word_missing_from_a_short_line(self):
        # review of #38: "Grok powerful" passed for "Grok is powerful"
        for text, heard, ok in (("Grok is powerful", "Grok powerful", False), ("Grok is very powerful", "Grok is powerful", False),
                                ("Grok is very very powerful", "Grok is very powerful", True), ("Grok is very very powerful", "Grok is powerful", False)):
            p = voice.compare({"id": "a", "text": text, "critical": []}, heard)
            self.assertEqual(p is None, ok, (text, heard))

    def test_a_lost_or_added_not_is_never_allowed(self):
        l = {"id": "a", "text": "Not to win a race", "critical": []}
        self.assertEqual(voice.compare(l, "to win a race")["lost"], ["not"])
        self.assertEqual(voice.compare({**l, "text": "We are here to win a race"}, "we are not here to win a race")["severity"], 3)
        self.assertIsNone(voice.compare(l, "not to win a race"))

    def test_a_word_added_inside_a_line_counts_but_one_at_its_ends_does_not(self):
        l = {"id": "a", "text": "For the one", "critical": []}
        self.assertIsNotNone(voice.compare(l, "for the wrong one"))
        self.assertIsNone(voice.compare(l, "so for the one and"))

    def test_a_not_at_either_end_needs_a_neighbour_that_says_it(self):
        # second review of #38: every word added at an end was ignored, a "not" too
        l = {"id": "a", "text": "We are here to win a race", "critical": []}
        for heard in ("Not we are here to win a race", "we are here to win a race not", "never we are here to win a race"):
            self.assertEqual(voice.compare(l, heard)["severity"], 3, heard)
        self.assertIsNone(voice.compare(l, "or not we are here to win a race", before="Ready or not"))
        self.assertIsNone(voice.compare(l, "we are here to win a race not", after="Not promised"))
        self.assertIsNotNone(voice.compare(l, "we are here to win a race never", after="Not promised"), "another word than the neighbour's")
        self.assertIsNotNone(voice.compare(l, "not we are here to win a race", after="Not promised"), "the neighbour on the other side")
        self.assertIsNotNone(voice.compare(l, "we are here to win a race not not promised", after="Not promised"), "one too many")
        self.assertIsNotNone(voice.compare(l, "we are here to win a race not", after="Proven, not promised"), "too deep in the next line")

    def test_listening_to_neighbouring_lines(self):
        script = {"lines": [{"id": "tested", "text": "Tested by independent minds", "at": 1, "by": 2, "critical": []},
                            {"id": "proven", "text": "Not promised", "at": 2.2, "by": 3},
                            {"id": "far", "text": "Not to win a race", "at": 5, "by": 6, "critical": []},
                            {"id": "end", "text": "For everyone", "at": 7, "by": 8}]}
        mix, lengths = np.zeros((9 * SR, 2)), {"tested": 1.0, "proven": .8, "far": 1.0, "end": .8}
        right = {"tested": "tested by independent minds not", "proven": "minds not promised", "far": "not to win a race", "end": "for everyone"}

        def faults(**k):
            said = iter({**right, **k}.values())
            return [p["line"] for p in voice.listen(mix, script, lengths, lambda x: next(said))]
        self.assertEqual(faults(), [])                                     # the next line's "Not" is in the first line's window
        self.assertEqual(faults(tested="not tested by independent minds not"), ["tested"])
        self.assertEqual(faults(tested="tested by independent minds not not promised"), ["tested"])
        self.assertEqual(faults(end="not for everyone"), ["end"])          # "Not to win a race" is over long before this window
        self.assertEqual(faults(end="for everyone not"), ["end"])

    def test_an_accepted_spelling_of_several_words(self):
        l = {"id": "a", "text": "Grok is here", "critical": ["Grok"], "accept": {"Grok": ["gee rock"]}}
        self.assertIsNone(voice.compare(l, "gee rock is here"))
        self.assertEqual(voice.compare(l, "rock is here")["lost"], ["grok"])

    def test_an_accepted_spelling_cannot_stand_in_for_another_word(self):
        # second review of #38: with "is" accepted for "Grok", "is here now today" passed
        base = {"id": "a", "text": "Grok AI is here now today", "at": 0, "by": 2, "critical": ["Grok"]}
        for accept in ({"Grok": ["is"]}, {"Grok": ["is here"]}, {"Grok AI": ["Grok"]}, {"Grok": ["not"]}, {"Grok": ["rock"], "now": ["rock"]},
                       {"Claude": ["cloud"]}, {"Grok": "groc"}, {"Grok": [""]}, ["groc"]):
            self.assertTrue(any("accept" in e for e in voice.validate({"lines": [{**base, "accept": accept}]})), accept)
        for accept in ({"Grok": ["gee rock", "groc"]}, {"Grok AI": ["Grok A I"]}, {"now": ["gnaw"]}, {"Grok": ["here we"]}):
            self.assertEqual(voice.validate({"lines": [{**base, "accept": accept}]}), [], accept)
        self.assertEqual(voice.validate({"lines": [{**base, "text": "We can't stop here now", "critical": [], "accept": {"can't": ["cannot"]}}]}), [])

    def test_a_spelling_may_share_a_word_with_the_line(self):
        # third review of #38: this script was refused, because "rock" is also a word of the line
        l = {"id": "a", "text": "Grok threw a rock", "at": 0, "by": 3, "critical": ["Grok"], "accept": {"Grok": ["gee rock"]}}
        self.assertEqual(voice.validate({"lines": [l]}), [])
        self.assertIsNone(voice.compare(l, "gee rock threw a rock"))
        self.assertEqual(voice.compare(l, "threw a rock")["lost"], ["grok"])
        self.assertEqual(voice.compare(l, "gee rock threw a")["severity"], 2)
        # but not when the line, or the line with the word lost, says the whole spelling itself
        for text, spelling in (("Grok, gee rock on", "gee rock"), ("Gee Grok rock", "gee rock"), ("Gee Grok, Grok rock", "gee rock")):
            self.assertTrue(voice.validate({"lines": [{**l, "text": text, "accept": {"Grok": [spelling]}}]}), text)
        self.assertTrue(voice.validate({"lines": [{**l, "text": "The Grok AI rocks", "accept": {"Grok AI": ["the AI"]}}]}))

    def test_several_neighbours_inside_one_window(self):
        script = {"lines": [{"id": "a", "text": "Ready or not", "at": 1, "by": 1.9}, {"id": "b", "text": "Go", "at": 2, "by": 2.2},
                            {"id": "c", "text": "Not yet", "at": 2.25, "by": 3}]}
        said = {"a": "ready or not go not", "b": "not go not yet", "c": "go not yet"}
        lengths = {"a": .9, "b": .2, "c": .5}
        hear = iter(said.values())
        self.assertEqual(voice.listen(np.zeros((4 * SR, 2)), script, lengths, lambda x: next(hear)), [])
        hear = iter({**said, "b": "never go not yet"}.values())
        self.assertEqual([p["line"] for p in voice.listen(np.zeros((4 * SR, 2)), script, lengths, lambda x: next(hear))], ["b"])

    def test_a_critical_word_said_twice_must_be_heard_twice(self):
        l = {"id": "a", "text": "Grok can make a better Grok", "critical": ["Grok"]}
        self.assertEqual(voice.compare(l, "grok can make a better")["lost"], ["grok"])

    def test_a_line_long_enough_to_lose_a_word_says_which_words_matter(self):
        l = {"id": "a", "text": "What if they came together", "at": 0, "by": 2}
        self.assertTrue(any("critical" in e for e in voice.validate({"lines": [l]})))
        self.assertEqual(voice.validate({"lines": [{**l, "critical": []}]}), [])
        self.assertEqual(voice.validate({"lines": [{**l, "text": "For everyone"}]}), [])

    def test_listens_to_each_lines_own_place_in_the_mix(self):
        mix = np.zeros((6 * SR, 2)); mix[SR:2 * SR] = 0.5
        got = []
        voice.listen(mix, ONE, {"could": 1.0}, lambda x: (got.append(x), "this could be grok")[1])
        self.assertAlmostEqual(len(got[0]) / 16000, 1.65, 2)
        self.assertGreater(np.abs(got[0]).max(), 0.4)
        with self.assertRaises(ValueError):
            voice.listen(mix, ONE, {}, lambda x: "")


class Score(unittest.TestCase):
    def test_every_mood_sounds_and_repeats_exactly(self):
        for mood in score.MOODS:
            cue = [{"mood": mood, "at": 0, "to": 2}]
            x = score.compose(cue, 2.5)
            self.assertEqual(x.shape, (int(2.5 * SR), 2), mood)
            self.assertTrue(np.isfinite(x).all() and np.abs(x).max() > 0.02, mood)
            self.assertTrue(np.array_equal(x, score.compose(cue, 2.5)), mood)

    def test_a_silence_before_a_strong_section(self):
        x = np.ones((SR, 2)); score.breath(x, 0.5, 0.1)
        self.assertAlmostEqual(x[int(.49 * SR), 0], 0.05)
        self.assertEqual((x[int(.39 * SR), 0], x[int(.5 * SR), 0]), (1, 1))

    def test_bad_cue_sheets(self):
        ok = {"mood": "dark", "at": 0, "to": 2}
        for cues in ([], [{**ok, "mood": "x"}], [{**ok, "to": .1}], [ok, {**ok, "at": 1, "to": 3}], [{**ok, "to": 9}]):
            self.assertTrue(score.validate(cues, 4), cues)

    def test_the_music_drops_under_the_voice(self):
        music = np.full((4 * SR, 2), 0.2)
        v = np.random.default_rng(1).normal(0, .2, SR)
        with_v = score.mix(music, [(v, 1.5)])
        same = score.mix(music, [(v, 1.5)], duck=0)
        mean = lambda x, a, b: x[int(a * SR):int(b * SR)].mean()
        self.assertAlmostEqual(mean(with_v, .3, .9), mean(same, .3, .9), 3)
        self.assertLess(mean(with_v, 1.8, 2.3), .65 * mean(same, 1.8, 2.3))

    def test_the_average(self):
        x = np.zeros(1000); x[500] = 1
        for n in (10, 11):
            y = score._average(x, n)
            self.assertEqual(len(y), 1000)
            self.assertAlmostEqual(y.sum(), 1)
            self.assertAlmostEqual(np.flatnonzero(y > 1e-9).mean(), 500, delta=.6)


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class Soundtrack(unittest.TestCase):
    spec = {"duration": 4, "cues": [{"mood": "quiet", "at": 0, "to": 4}], "script": ONE}

    def make(self, hear, speak=lambda t, o: (tone(1), 24000)):
        with tempfile.TemporaryDirectory() as d:
            r = soundtrack.make(self.spec, d, speak, hear)
            self.assertEqual(len(sound.read(r["master"])), 4 * SR)
            return r

    def test_reports_a_lost_word(self):
        r = self.make(lambda x: "this could be wrong")
        self.assertEqual([p["line"] for p in r["lost"]], ["could"])

    def test_says_when_nobody_listened(self):
        self.assertFalse(self.make(None)["listened"])
        self.assertTrue(self.make(lambda x: "this could be grok")["listened"])

    def test_a_line_that_does_not_fit_stops_it(self):
        with self.assertRaisesRegex(ValueError, "after its limit"):
            self.make(None, lambda t, o: (tone(3), 24000))
