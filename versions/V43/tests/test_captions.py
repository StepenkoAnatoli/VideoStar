"""Caption rules and formats. Standard library only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import captions as C  # noqa: E402


def words(spec):
    """'Hello 0 0.4, world. 0.5 0.9' style helper: list of (text, start, end)."""
    return [C.Word(t, s, e) for t, s, e in spec]


class Wrap(unittest.TestCase):
    def test_one_line_when_it_fits(self):
        self.assertEqual(C.wrap(["Hold", "short."], 32, 2), ["Hold short."])

    def test_two_balanced_lines(self):
        ws = "it was the best of times it was the worst".split()
        lines = C.wrap(ws, 24, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(len(x) <= 24 for x in lines))
        self.assertLessEqual(abs(len(lines[0]) - len(lines[1])), 6)
        self.assertEqual(" ".join(lines), " ".join(ws))

    def test_none_when_too_long(self):
        self.assertIsNone(C.wrap(["x" * 10] * 8, 20, 2))


class BuildCues(unittest.TestCase):
    def test_sentence_end_closes_a_cue(self):
        cues = C.build_cues(words([("Hold", 0.3, 0.6), ("short.", 0.6, 1.0),
                                   ("Check", 1.4, 1.7), ("first.", 1.7, 2.1)]))
        self.assertEqual([c.text for c in cues], ["Hold short.", "Check first."])

    def test_pause_closes_a_cue(self):
        cues = C.build_cues(words([("one", 0, 0.3), ("two", 0.35, 0.6), ("three", 1.5, 1.9)]))
        self.assertEqual([c.text for c in cues], ["one two", "three"])

    def test_length_closes_a_cue_and_lines_stay_in_limit(self):
        ws, t = [], 0.0
        for w in ("it was the best of times it was the worst of times it was the age of wisdom "
                  "it was the age of foolishness").split():
            ws.append(C.Word(w, t, t + 0.25))
            t += 0.27
        rules = C.CueRules(max_chars=24)
        cues = C.build_cues(ws, rules)
        self.assertGreater(len(cues), 1)
        self.assertEqual(" ".join(c.text for c in cues), " ".join(w.text for w in ws))
        for c in cues:
            self.assertLessEqual(len(c.lines), 2)
            self.assertTrue(all(len(x) <= 24 for x in c.lines))

    def test_comma_carries_the_clause_over(self):
        # "we had everything before us," fills the first cue; "we had nothing" should not be split
        # from its clause when it can move to the next cue.
        text = "we had everything before us, we had nothing before us"
        ws, t = [], 0.0
        for w in text.split():
            ws.append(C.Word(w, t, t + 0.3))
            t += 0.32
        cues = C.build_cues(ws, C.CueRules(max_chars=20, max_lines=2))
        self.assertEqual([c.text for c in cues],
                         ["we had everything before us,", "we had nothing before us"])

    def test_times_never_overlap_and_short_cues_are_held(self):
        cues = C.build_cues(words([("Go.", 0.0, 0.2), ("Now.", 2.0, 2.2), ("Again.", 2.45, 2.7)]))
        self.assertAlmostEqual(cues[0].end - cues[0].start, 0.8)
        self.assertLessEqual(cues[1].end, cues[2].start - 0.04 + 1e-9)
        self.assertEqual(C.check_cues(cues), [])

    def test_normalise_fixes_order_and_overlap(self):
        ws = C.normalise_words([C.Word("b", 1.0, 1.5), C.Word(" ", 0, 1), C.Word("a", 0.2, 1.2)])
        self.assertEqual([w.text for w in ws], ["a", "b"])
        self.assertLessEqual(ws[0].end, ws[1].start)


class Formats(unittest.TestCase):
    def setUp(self):
        self.cues = [C.Cue(0.3, 1.3, ["Hold short."]), C.Cue(3661.005, 3662.5, ["Check", "first."])]

    def test_srt_round_trip(self):
        srt = C.to_srt(self.cues)
        self.assertIn("01:01:01,005 --> 01:01:02,500", srt)
        back = C.parse_srt(srt)
        self.assertEqual([c.lines for c in back], [c.lines for c in self.cues])
        for a, b in zip(back, self.cues):
            self.assertAlmostEqual(a.start, b.start, places=3)
            self.assertAlmostEqual(a.end, b.end, places=3)

    def test_vtt(self):
        vtt = C.to_vtt(self.cues)
        self.assertTrue(vtt.startswith("WEBVTT\n\n"))
        self.assertIn("00:00:00.300 --> 00:00:01.300\nHold short.", vtt)

    def test_ass_escapes_and_breaks_lines(self):
        ass = C.to_ass([C.Cue(0, 1, ["a {b}", "c\\d"])])
        self.assertIn("Dialogue: 0,0:00:00.00,0:00:01.00,Cap,,0,0,0,,a \\{b\\}\\Nc\\\\d", ass)
        self.assertIn("PlayResX: 1080", ass)
        self.assertIn("Space Grotesk", ass)

    def test_words_json_round_trip(self):
        ws = words([("a", 0, 0.5), ("b", 0.5, 1)])
        self.assertEqual(C.words_from_json(C.words_to_json(ws)), ws)


class Checks(unittest.TestCase):
    def test_flags_fast_long_overlapping_and_wide(self):
        cues = [C.Cue(0, 0.5, ["this line is far too long to read in half a second"]),
                C.Cue(0.4, 9, ["a", "b", "c"])]
        probs = " | ".join(C.check_cues(cues))
        for needle in ("characters a second", "line of", "overlaps", "3 lines", "on screen"):
            self.assertIn(needle, probs)


class Script(unittest.TestCase):
    SHEET = {"duration": 4.0, "lines": [{"start": 0.3, "text": "Hold short."},
                                        {"start": 1.4, "text": "Check first."},
                                        {"start": 2.6, "text": "Then go."}]}
    HEARD = words([("hold", 0.35, 0.6), ("short", 0.6, 1.0), ("check", 1.45, 1.8),
                   ("first", 1.8, 2.2), ("then", 2.7, 2.9), ("go", 2.9, 3.2)])

    def test_all_lines_heard_on_time(self):
        rep = C.compare_script(self.SHEET, self.HEARD)
        self.assertTrue(rep["ok"], rep)
        self.assertEqual([r["wer"] for r in rep["lines"]], [0, 0, 0])

    def test_missing_and_wrong_lines_fail(self):
        heard = self.HEARD[:2] + words([("chuck", 1.45, 1.8), ("fast", 1.8, 2.2)])
        rep = C.compare_script(self.SHEET, heard)
        self.assertFalse(rep["ok"])
        self.assertEqual([r["ok"] for r in rep["lines"]], [True, False, False])
        self.assertIsNone(rep["lines"][2]["late"])

    def test_late_line_fails(self):
        heard = words([("hold", 1.0, 1.3), ("short", 1.3, 1.39)]) + self.HEARD[2:]
        rep = C.compare_script(self.SHEET, heard)
        self.assertFalse(rep["lines"][0]["ok"])
        self.assertAlmostEqual(rep["lines"][0]["late"], 0.7)

    def test_speech_after_the_last_line_does_not_count(self):
        heard = self.HEARD + words([("and", 3.3, 3.5), ("then", 3.5, 3.7), ("more", 3.7, 3.9)])
        rep = C.compare_script(self.SHEET, heard)
        self.assertTrue(rep["ok"], rep)
        self.assertEqual(rep["lines"][2]["after"], "and then more")

    def test_a_different_line_of_the_same_length_fails(self):
        heard = self.HEARD[:2] + words([("check", 1.45, 1.8), ("later", 1.8, 2.2)]) + self.HEARD[4:]
        self.assertFalse(C.compare_script(self.SHEET, heard)["lines"][1]["ok"])

    def test_captions_from_script_keep_its_spelling(self):
        cues = C.cues_from_script(self.SHEET["lines"], self.HEARD)
        self.assertEqual([c.text for c in cues], ["Hold short.", "Check first.", "Then go."])
        self.assertAlmostEqual(cues[0].start, 0.35)
        self.assertEqual(C.check_cues(cues), [])

    def test_unheard_script_line_keeps_sheet_time(self):
        cues = C.cues_from_script(self.SHEET["lines"], self.HEARD[:2])
        self.assertAlmostEqual(cues[1].start, 1.4)

    def test_long_script_line_is_split(self):
        lines = [{"start": 0.0, "text": "it was the best of times it was the worst of times it was "
                                        "the age of wisdom it was the age of foolishness"}]
        ws, t = [], 0.0
        for w in lines[0]["text"].split():
            ws.append(C.Word(w, t, t + 0.25))
            t += 0.27
        cues = C.cues_from_script(lines, ws, C.CueRules(max_chars=24))
        self.assertGreater(len(cues), 1)
        self.assertEqual(C.check_cues(cues, C.CueRules(max_chars=24)), [])


if __name__ == "__main__":
    unittest.main()
