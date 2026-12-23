import copy, json, os, tempfile, unittest
from director import brief

GOOD = {"title": "A light", "intent": "vision", "audience": "people on X", "feeling": "hope", "takeaway": "It could help everyone.",
        "length_s": 12, "beats": [
            {"id": "storm", "picture": "A figure in a storm", "change": "lightning strikes", "feeling": "awe", "words": "Imagine.", "seconds": 4, "hook_s": 1, "who": "a lone figure"},
            {"id": "meet", "picture": "Two rivers of light", "change": "they join", "feeling": "wonder", "words": "What if they came together?", "seconds": 4},
            {"id": "dawn", "picture": "A crowd at sunrise", "change": "the storm is over", "feeling": "hope", "words": "For everyone.", "seconds": 4}]}


def but(**k):
    b = copy.deepcopy(GOOD)
    for key, v in k.items():
        if "__" in key:
            i, f = key.split("__")
            b["beats"][int(i[1:])][f] = v
        else:
            b[key] = v
    return b


class Validate(unittest.TestCase):
    def one(self, b, text):
        errs = brief.validate(b)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn(text, errs[0])

    def test_a_good_brief(self):
        self.assertEqual(brief.validate(GOOD), [])

    def test_a_vision_gives_no_orders(self):
        for w in ("Buy one.", "Elon, buy GPT.", "Make it happen.", "It is late. Make it better."):
            self.one(but(b2__words=w), "is an order")

    def test_a_request_may(self):
        self.assertEqual(brief.validate(but(intent="request", b2__words="Make it happen.")), [])

    def test_these_are_not_orders(self):
        for w in ("Imagine.", "What if they came together?", "Not to win a race.", "Let there be light?", "They make it.", ""):
            self.assertEqual(brief.orders(w), [], w)

    def test_a_slow_start(self):
        self.one(but(b0__hook_s=3), "hook_s")

    def test_nobody_in_it(self):
        self.one(but(b0__who=""), "nobody is in the film")
        self.assertEqual(brief.validate(but(b0__who="", no_people_because="it is a map")), [])

    def test_three_beats_that_feel_the_same(self):
        self.one(but(b0__feeling="Hope", b1__feeling="hope "), "third beat in a row")

    def test_too_many_words_to_read(self):
        self.one(but(b1__words=" ".join(["word"] * 13)), "at most 12 can be read")

    def test_the_lengths_must_add_up(self):
        self.one(but(length_s=20), "the beats last 12 s")

    def test_bad_types_are_reported_not_raised(self):
        for b in ({}, [], {"beats": [1, 2, 3]}, but(length_s=True), but(b0__seconds="4"), but(b0__words=4), but(b1__feeling=None), but(b0__id=None)):
            self.assertTrue(brief.validate(b))


class Approval(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.p = os.path.join(self.d.name, "brief.json")
        self.save(GOOD)

    def save(self, b, **k):
        with open(self.p, "w") as f:
            json.dump(b, f, **k)

    def shown(self):
        with open(self.p) as f:
            return brief.code(json.load(f))

    def test_the_yes_is_for_the_page_they_saw(self):
        self.assertIn(brief.code(GOOD), brief.board(GOOD))
        self.save(but(b0__picture="Something else"))         # edited between the page and the yes
        with self.assertRaisesRegex(ValueError, "no longer the storyboard"):
            brief.approve(self.p, "Owner", "Yes", brief.code(GOOD))
        self.assertIn("nobody", brief.approved(self.p))

    def test_none_then_yes_then_changed(self):
        self.assertIn("nobody", brief.approved(self.p))
        brief.approve(self.p, "Owner", "Yes", self.shown())
        self.assertIsNone(brief.approved(self.p))
        self.save(GOOD, indent=4, sort_keys=True)       # the same brief, laid out differently
        self.assertIsNone(brief.approved(self.p))
        self.save(but(takeaway="Something else."))
        self.assertIn("changed", brief.approved(self.p))

    def test_a_bad_brief_cannot_be_approved(self):
        self.save(but(title=""))
        with self.assertRaises(ValueError):
            brief.approve(self.p, "Owner", "Yes", self.shown())
        self.assertIsNotNone(brief.approved(self.p))

    def test_needs_the_owners_words(self):
        with self.assertRaises(ValueError):
            brief.approve(self.p, "Owner", " ", brief.code(GOOD))


class Board(unittest.TestCase):
    def test_other_words_are_on_the_page_and_part_of_the_yes(self):
        b = {**GOOD, "also": ["@someone", "Another way to <say> it"]}
        self.assertEqual(brief.validate(b), [])
        self.assertIn("@someone", brief.board(b)); self.assertIn("&lt;say&gt;", brief.board(b))
        self.assertNotEqual(brief.code(b), brief.code(GOOD))
        for bad in ("@someone", [""], [3], ["Buy it now"]):
            self.assertTrue(any("also" in e for e in brief.validate({**GOOD, "also": bad})), bad)

    def test_the_page_shows_which_lines_may_stand_alone(self):
        self.assertIn("Not promised.<br>Proven &amp; tested.", brief.board(but(b1__words="Not promised.\nProven & tested.")))
        self.assertIn("One<br>Two", brief.board({**GOOD, "also": ["One\nTwo"]}))

    def test_shows_the_story_and_escapes_it(self):
        page = brief.board(but(title="<script>x</script>", b1__words='"Two" & <b>three</b>'))
        self.assertNotIn("<script>", page)
        self.assertNotIn("<b>three", page)
        for t in ("A crowd at sunrise", "8–12 s", "a lone figure", "&amp;"):
            self.assertIn(t, page)
