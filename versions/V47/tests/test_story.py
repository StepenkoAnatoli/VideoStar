"""A film from one sentence that sells nothing: "The AIs fight for world domination" was refused, because the writer asked
what the product was. Run in versions/V47: python -m unittest -v"""
import json
import os
import unittest
from maker import board, folder, story
from writer import llm
from tests import test_maker
from tests.test_maker import shots

GOOD = """(A dark hall with one empty throne)
Five machines woke up on the same night.
(Five giant kings in black armour stand around the throne)
RED KING: There is only one throne.
(Two swords crash together in a storm of sparks)
They fought with our lights.
(One king sits alone on the throne above a dead dark city)
WHITE KING: The world is mine.
(One small light deep in his helmet, and nothing answers)
WHITE KING: Hello?
SHOW: THE LAST KING"""
WANT = "The AIs fight for world domination"


def three(**k):
    return {"said_back": "AIs fight each other to rule the world.", "stories": [{"kind": x, "title": f"Story {i}", "idea": "The winner is alone.", "script": GOOD.replace("LAST", ("LAST", "FIRST", "LONE")[i]), **k} for i, x in enumerate(story.KINDS)]}


def read(**k):
    return {"about": "Machines fight to rule the world", "turn": "He wins and nobody is left", "best": "Hello?", "unclear": [], "said_twice": [], "belittling": [], "known": [], **k}


class Story(unittest.TestCase):
    setUp, maker = test_maker.Film.setUp, test_maker.Film.maker

    def film(self, brain, eyes):
        self.b, self.e = (llm.Scripted({k: [json.dumps(x) for x in v] for k, v in d.items()}) for d in (brain, eyes))
        self.maker().new(WANT)

    def go(self):
        m = self.maker()
        m.brain, m.eyes = self.b, self.e
        with self.assertRaises(folder.Stop) as s:
            m.go()
        return str(s.exception)

    READS = {f"story-{k}-read{x}": [v] for k in story.KINDS for x, v in (("", read()), ("-same", {"same": True, "why": ""}))}

    def test_a_sentence_becomes_three_stories_and_the_one_he_chooses_a_film(self):
        self.film({"story": [three()], "shots": []}, self.READS)
        said = self.go()
        self.assertIn("AIs fight each other", said)
        self.assertIn("3. Story 2", said)
        with open(os.path.join(self.dir, "room", "page.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertTrue("THE LONE KING" in page and "RED KING" in page)
        self.assertIn("Three stories", self.go())                       # nothing is asked twice
        self.assertEqual(len(self.b.requests), 1)
        self.assertEqual(self.maker().yes("2 please", 2), "words")
        b = shots()
        b["people"], b["voices"] = {}, {"RED KING": "man", "WHITE KING": "man"}
        ids = [x["id"] for x in board.lines_of(GOOD)]
        one = lambda i, ls, size: {**b["shots"][0], "id": f"s{i}", "lines": ls, "who": [], "size": size}
        b["shots"] = [one(i, ids[2 * i:2 * i + 2] + (ids[-1:] if i == 4 else []), ("medium", "full")[i % 2]) for i in range(5)]
        with self.assertRaisesRegex(folder.Stop, "5 pictures are ready"):
            self.maker(b).go()
        self.assertEqual(self.maker().f.read("lines.json")[-1]["show"], "THE FIRST KING")

    def test_a_story_that_is_about_something_else_is_written_again(self):
        """Remarks on the earlier films: it lost the plot, and it belittled those who saw it."""
        eyes = {**self.READS, "story-inside-read": [read(about="Knights quarrel about a chair", belittling=["Still small?"])], "story-inside-read-same": [{"same": False, "why": "There are no machines."}],
                "story-inside-read-again": [read()], "story-inside-read-again-same": [{"same": True, "why": ""}]}
        self.film({"story": [three()], "story-inside-again": [{"script": GOOD.replace("LAST", "NEW")}]}, eyes)
        self.go()
        asked = self.b.requests[-1].text()
        self.assertTrue(all(x in asked for x in ("There are no machines", "Still small?", WANT)))
        self.assertIn("THE NEW KING", self.maker().f.read("room", "script-1.json")["text"])
        self.assertEqual(self.maker().f.read("room", "script-1.json")["notes"], [])

    def test_a_second_writing_that_is_no_better_is_not_taken(self):
        bad = read(unclear=["who the kings are"])
        eyes = {**self.READS, "story-inside-read": [bad], "story-inside-read-again": [bad], "story-inside-read-again-same": [{"same": True, "why": ""}]}
        self.film({"story": [three()], "story-inside-again": [{"script": GOOD.replace("LAST", "NEW")}]}, eyes)
        self.go()
        got = self.maker().f.read("room", "script-1.json")
        self.assertIn("THE LAST KING", got["text"])
        self.assertIn("who the kings are", got["notes"][0])

    def test_code_stops_what_cannot_be_filmed(self):
        ok = lambda lines: None
        self.assertEqual(story.faults(GOOD, 25, ok), [])
        for text, part in ((GOOD.replace("(A dark hall with one empty throne)\n", ""), "begin with"), (GOOD.rsplit("\n", 1)[0], "end with SHOW"), ("(A hall)\nOne.\nSHOW: A", "1 lines in brackets"),
                           (GOOD + "\nBOB: No.\nEVE: No.\nSHOW: X", "speak"), (GOOD.replace("Hello?", "one two three four five six seven eight nine ten eleven twelve thirteen"), "one breath"),
                           (GOOD.replace("Hello?", "It is over now. " * 25), "say less"), ("", "missing"), (None, "missing")):
            self.assertTrue(any(part in f for f in story.faults(text, 25, ok)), (part, story.faults(text, 25, ok)))

    def test_a_story_that_breaks_a_rule_is_asked_again(self):
        self.film({"story": [three(script="(A hall)\nOne.\nSHOW: A"), three()]}, self.READS)
        self.go()
        self.assertIn("1 lines in brackets", self.b.requests[-1].text())
