"""Tests of the script writer. No model is asked: the answers are scripted. Run in versions/V46:
python -m unittest tests.test_writer -v"""
import contextlib
import copy
import http.client
import io
import json
import os
import tempfile
import unittest
import urllib.error
import urllib.request
from unittest import mock
from writer import __main__ as command, bench, checks, llm, prompts, room       # writer puts V45 on the path
from director import brief as v45

SUBJECT = {"name": "Lumo", "one_line": "A lamp that wakes you gently.", "for_whom": "people who hate mornings", "kind_words": ["lamp"], "not_yet": ["it is not on sale"],
           "owner_said": [{"words": "It help waking up in the morning"}], "avoid_words": ["lumen"], "rejected": [{"line": "Still small.", "why": "it sounds weak"}]}
WRITER = os.path.dirname(checks.__file__)


def said(x, by="narrator"):
    return {"say": x, "by": by}


def shown(x, how="title"):
    return {"show": x, "as": how}


def script(**over):
    s = {"title": "Dawn", "intent": "vision", "audience": "people who hate mornings", "feeling": "relief", "takeaway": "mornings can be kind", "length_s": 13,
         "beats": [{"id": "dark", "seconds": 4, "hook_s": 0.5, "who": "Ada", "picture": "A hand slaps a table in the dark", "lines": [said("Ada has lost this fight 9,000 times.")], "change": "she is up", "feeling": "tired"},
                   {"id": "light", "seconds": 4, "who": "Ada", "picture": "A field of gold spreads over the ceiling", "lines": [said("We're building a lamp that lets her win.")], "change": "the fight is off", "feeling": "wonder", "turn": True},
                   {"id": "end", "seconds": 5, "who": "Ada", "picture": "She opens one eye and smiles", "lines": [said("Good morning, Ada."), shown("Lumo"), shown("In the making.")], "change": "she wants to be up", "feeling": "joy"}]}
    s.update(over)
    return s


def with_lines(i, *ls):
    s = script()
    s["beats"][i]["lines"] = list(ls)
    return s


class Script(unittest.TestCase):
    def faults(self, s, subject=SUBJECT):
        return checks.script(s, subject)[0]

    def notes(self, s):
        return checks.script(s, SUBJECT)[1]

    def test_a_good_script_has_no_faults_and_no_notes(self):
        self.assertEqual(checks.script(script(), SUBJECT), ([], []))

    def test_its_brief_is_one_v45_takes_and_holds_every_word_once(self):
        b = checks.to_brief(with_lines(0, said("Every day."), shown("Every day."), shown("6:00", "in picture")))
        self.assertEqual(v45.validate(b), [])
        self.assertEqual(b["beats"][0]["words"], "Every day.\n6:00")

    def test_the_name_has_to_be_there(self):
        self.assertIn("Lumo is never named", self.faults(with_lines(2, said("Good morning."), shown("In the making."))))

    def test_a_range_of_things_counted_is_clear_and_a_telephone_number_is_not(self):
        for good in ("We expect 5000-12001 people.", "Loans between 5000 and 12001 dollars.", "Orders range from 5000-12001 units.", "We expect 5001-6002 people.", "We sold 12001–15003 tickets.",
                     "5000-12001 guests came.", "A crowd of 999-1001 fans.", "We ship 123456-234567 boxes a year.", "We expect 5,000-12,001 people.", "It costs $5000-$12001.", "It costs $999-1001 now.",
                     "We walk 5001-9999 km.", "For 5000-12001 people, call 555-1234.", "Call 050-1234567 for 5000-12001 people.",
                     "Call 555-1234 evenings.", "Call 555-1234 mornings only.", "Our number 555-1234 rings all day."):
            self.assertEqual(checks.doubtful(good), [], good)
        for bad in ("Orders: 555-1234.", "Questions? 555-1234 operators wait.", "At 555-1234 lines are open.", "Reach us at 98765-98999 always.", "Find us, 98765-98999 is open.", "In 12-2026 orders open.", "Questions? 6231-6942 lines are open.", "We are here: 6231-6942 operators wait.", "Orders: 4455-31686 bakers wait.",
                    
                    "We expect 12001-5000 people.", "Our 555-1234 always works.", "We call 5000-12000 people a day.", "We call 5000-12001 people a day.", "Text 555-1234 people.", "It is 98765-98999, people say.",
                    "One call to 555-1234 gets you a plumber.", "A call to 555-1234 saves the day.", "Bookings 555-1234 evenings.", "Order 1234-5678 ships today."):
            self.assertTrue(checks.doubtful(bad), bad)

    def test_the_line_to_be_chosen_is_the_one_that_is_hidden(self):
        s = {"beats": [{"picture": "A note says Good morning, Ada.", "lines": [{"say": "Good morning, Ada.", "by": "Ben"}]}, {"picture": "The door.", "lines": [{"say": "Good morning, Ada.", "by": "Cleo"}]}]}
        for i, who in enumerate(("Ben", "Cleo")):
            asked = prompts.choose(s, s["beats"][i]["lines"][0], ["Good morning, Ada.", "Hello."]).split("One line is missing")[0]
            self.assertIn(f"A voice ({who}) says: “[ ... ]”", asked)
            self.assertEqual(asked.count("[ ... ]"), 1)
            self.assertIn("A note says Good morning, Ada.", asked)

    def test_a_dash_or_a_closing_sign_beside_a_number_is_no_part_of_it(self):
        for good in ("She slept until 9—nobody called.", "Save up to 50%—today.", "Since 1998—still here.", "Nobody—9 of them—came.", "‘It is 6,’ Ada says.", "“It is 6…”", "She said ‘come at 6…’ and left.", "“‘Come at 6.’”", "‘Come at 6’, she said.", "We open at 9pm—nobody knows.", "In the 1990s—when else?", "Save $5k—a lot.", "The 1st—again."):
            self.assertEqual(checks.doubtful(good), [], good)
        for bad in ("Kids under 5’ ride free.", "Ada’s 5’ ride.", "She said ‘hello’ and carried a 6’ ladder.", "“The tree is 6’ tall,” she said.", "Rock ‘n’ roll on a 12” record.", "‘A 6’ ladder,’ she said.", "‘The wall is 6’, no more,’ she said.", "Back in ‘98 the wall was 6’, no more.",
                    "We are open 9am—noon.", "We are open 9—noon.", "It takes 5—ten years.", "Wait 20—thirty minutes.", "It takes five—6 days.", "Call 1-800—FLOWERS.", "Two 12” pizzas.", "Sale ends 3/4—today."):
            self.assertTrue(checks.doubtful(bad), bad)

    def test_the_brief_holds_every_time_a_line_is_said(self):
        words = lambda *ls: checks.to_brief({**with_lines(0, *ls), "intent": "request"})["beats"][0]["words"]
        self.assertEqual(words(said("Every day.", "Ada"), said("Every day.", "Bo")), "Every day.\nEvery day.")
        self.assertEqual(words(shown("Every day."), said("Every day.", "Ada"), said("Every day.", "Bo"), shown("Every day.")), "Every day.\nEvery day.")       # what is written while it is said counts once
        self.assertEqual(words(shown("Lumo"), shown("Lumo")), "Lumo")
        two = checks.to_brief(with_lines(0, said("Make it 40.", "Ada"), said("Make it 40.", "Bo")))["beats"][0]["words"]
        self.assertEqual(two, "Ada says “Make it 40.”\nBo says “Make it 40.”")

    def test_a_refused_line_does_not_come_back(self):
        self.assertTrue(any("refused" in f for f in self.faults(with_lines(0, said("STILL SMALL!")))))
        self.assertFalse(any("refused" in f for f in self.faults(with_lines(0, said("A small cup, still warm.")))))
        s = {**SUBJECT, "rejected": [{"line": "For the people who open the door.", "why": "unclear"}]}
        self.assertTrue(any("refused" in f for f in self.faults(with_lines(0, said("People who open doors.")), s)))

    def test_a_spoken_line_is_written_as_it_is_said(self):
        for bad in ('Sale ends 12-31-2026.', 'On 25-12-2026.', 'Sale ends 12-31-26.', 'Sale ends 12-31.', 'Call 5551234 today.', 'Call 8005550199.',
                    '1000s of happy customers.', '100s of toys.', "The 80's are back.", "Our 1980's prices.", 'It is –5 outside.', 'Orders: 555-1234.', 'Sale ends 3/4.',
                    'Now 1/2 price.', 'Add 2½ cups.', 'Rated 4.8/5.', 'On 12/05/2026.', 'A No. 1 hit.', 'She said No. 5 minutes later he left.', 'Bus no. 42.',
                    'The No 1 choice in town.', 'Come to No 5 Mill Lane.', 'Open 9 - 5.', '2 pizzas for $20 - 1 free drink.', 'Free for under 5s.', 'Ready in 30s.',
                    'The iPhone 6s.', 'It is 5x faster.', 'A 3 x 5 photo of 3x5.', 'Order w/o a card.', 'From $500-1k.', 'From $2-3M.', 'From $2-$3 million.',
                    'Watch our 30s ad.', 'Try the 30s challenge.', 'Two 12" pizzas for $20.', "Kids under 5' ride free.", 'Dec 24-Jan 2 we are closed.',
                    'We have 5k followers.', 'Run 10K with us.', 'Over 2M sold.', 'A 3bn market.', 'Call 1-800-FLOWERS.', 'Open 9 a.m.-5 p.m.', 'On 2026-12-27.', 'It costs 10,50 today.', 'Odds of 10:1.', 'In her 30s.', 'Rooms from $50 - $100.',
                    'Chapter 3 - 20 years later.'):
            self.assertTrue(checks.doubtful(bad), bad)
        for good in ('Rent is $750-1250 a month.', 'Call now and save $200-1000 on a new sofa.', 'Call us for weddings of 100-1000 guests.',
                    'Call today for loans of 5000-50000 dollars.', 'Flats of 750-1250 square feet.', 'Call 9123-4567 now.', 'Our number is 555-1234.', 'Call 555-1234 or 555-1235.',
                    'Built in 1998-2003.', 'It is −5 outside.', 'Open 9-5, all week, 24/7.', 'It costs $5-$10, or 20% off.', 'The 90s are back.', 'Back in the 80s.',
                    'In the 1990s.', 'Open 9am - 5pm.', 'Open 9 a.m. - 5 p.m. daily.', 'Two for $10 - today only!', 'No. We never close.', 'No, 5 minutes more.',
                    'Number 1 in town.', 'Call 555-1234.', 'Call 050-1234567.', 'Call us at 250-4000.', 'Call 0800-123456 now.', 'Call 1-800-555-0199 now.',
                    'Call (555) 123-4567.', 'At 7:30, or 19:00.', 'At 6.30pm.', 'The 21st of May.', 'May 1st-7th, everything must go.', '$9.99/month.', 'We raised $2M.',
                    'We raised $2M-$3M.', 'Chapter 3. 20 years later.', 'The F-16 - all of it.', 'She said "meet me at 6".', '“Come at 6,” she said, “or 7.”',
                    'A 4-star hotel, 2-for-1.', 'A 5-10-day trip.', 'Pay $20-30 a month, or $20-a-month.', 'We expect 500-1000 people.', 'From 5,000-10,000 cups.',
                    'Mix 200g flour, 2 eggs and 50ml milk.', 'A 1.5L bottle.', 'In 4K, with 5G.', 'Swim 50m.', 'Size M-XL.', 'Rated 4.9 stars by 2,000+ customers.', '(3 left!)',
                    'The score was 3-2, 50-50.', 'The A$50 ticket for $20/hr.', 'Only 99¢ each.', 'At -10 degrees, 25°C.', "We're #1!", 'Use code BREAD15 on the M25.',
                    '7-9pm, 7:30-9:00, 10-2.', 'A 21st-century shop.', "5 stars... 10 of them; 3: that's it?", "It's 2026's best.", 'A 24-hour gym.',
                    'She is 9-year-old Mia.', 'Room 5.', 'no 2 days are alike.'):
            self.assertEqual(checks.doubtful(good), [], good)
        self.assertEqual(checks.doubtful("A No. 1 hit, now 3/4 of it, $2-$3 million."), ["No. 1", "3/4", "$2-$3 million"])
        self.assertTrue(any("as it is said" in f for f in self.faults(with_lines(0, said("Now 1/2 price.")))))
        self.assertFalse(any("as it is said" in f for f in self.faults(with_lines(0, shown("Now 1/2 price.")))))       # what is only written is read by eyes

    def test_what_he_did_not_like_may_be_written_in_plain_words(self):
        """It goes to the writer as it is; only a line he refused can be looked for in a script."""
        for said_ in ("They are all too sad.", ["They are all too sad."], [{"he said": "They are all too sad."}], {"why": "sad"}, [{"line": None}]):
            self.assertEqual(self.faults(with_lines(0, said("A small cup, still warm.")), {**SUBJECT, "rejected": said_}), self.faults(with_lines(0, said("A small cup, still warm.")), {**SUBJECT, "rejected": []}), said_)
        self.assertTrue(any("refused" in f for f in self.faults(with_lines(0, said("Still small.")), {**SUBJECT, "rejected": ["too sad", {"line": "Still small."}]})))

    def test_a_claim_needs_its_frame_in_its_own_sentence(self):
        found = lambda x: [f for f in self.faults(with_lines(1, said(x))) if "today" in f]
        for bad in ("Imagine help. Lumo helps you up.", "Soon. Lumo helps you up.", "Helps you wake up."):
            self.assertTrue(found(bad), bad)
        for good in ("We're building Lumo so it doesn't hurt.", "Soon Lumo helps you up.", "Lumo is a lamp.", "A lamp to help you wake."):
            self.assertEqual(found(good), [], good)

    def test_something_must_say_that_it_is_still_to_come(self):
        s = script()
        s["beats"][1]["lines"], s["beats"][2]["lines"] = [said("One lamp lets her win.")], [shown("Lumo")]
        self.assertTrue(any("still to come" in f for f in self.faults(s)))
        self.assertFalse(any("still to come" in f for f in self.faults(s, {**SUBJECT, "not_yet": []})))

    def test_too_much_is_promised(self):
        self.assertTrue(any("too much" in f for f in self.faults(with_lines(1, said("Lumo and never a bad day.")))))

    def test_the_owners_sentence_is_shown_once_and_never_spoken(self):
        x = "We're building help with waking up in the morning."
        self.assertTrue(any("own sentence" in f for f in self.faults(with_lines(1, said(x)))))
        self.assertFalse(any("own sentence" in f for f in self.faults(with_lines(1, shown(x)))))

    def test_words_of_the_workshop_are_refused(self):
        self.assertTrue(any("means nothing" in f for f in self.faults(with_lines(0, said("800 lumen every morning.")))))

    def test_one_turn_and_not_at_the_edge(self):
        s = script()
        s["beats"][1]["turn"] = False
        self.assertTrue(any("turn" in f for f in self.faults(s)))
        s["beats"][2]["turn"] = True
        self.assertTrue(any("turn" in f for f in self.faults(s)))

    def test_a_script_that_is_accepted_makes_a_brief_v45_accepts(self):
        for ls in ((said("Make it 40.", "a customer"),), (said("Make it 40. Buy it now!", "Bo"), said("No time.")), (said("Ada, make it 40.", "Bo"), shown("Ada, make it 40.")), (said("Is it 40? Make it 40.", "a customer"),)):
            s = with_lines(0, *ls)
            self.assertEqual(self.faults(s), [], ls)
            b = checks.to_brief(s)
            self.assertEqual(v45.validate(b), [], ls)
            for x in ls:
                for w in checks.tokens(checks.text(x)):
                    self.assertIn(w, checks.tokens(b["beats"][0]["words"]))          # nothing he says is left out
        s = with_lines(0, said("She has no time.", "a customer"))
        self.assertEqual(checks.to_brief(s)["beats"][0]["words"], "She has no time.")          # and nothing else is touched
        self.assertEqual(checks.to_brief({**with_lines(0, said("Make it 40.", "a customer")), "intent": "request"})["beats"][0]["words"], "Make it 40.")

    def test_a_customer_may_give_an_order_and_the_narrator_may_not(self):
        self.assertFalse(any("an order" in f for f in self.faults(with_lines(0, said("Make it 40.", "a customer")))))
        self.assertTrue(any("an order" in f for f in self.faults(with_lines(0, said("Make it 40.")))))
        for ls in ((said("Buy it.", "a customer"), said("Buy Lumo.")), (said("Buy Lumo."), said("Buy it.", "a customer")), (said("Buy Lumo now.", "a customer"), said("Buy Lumo.")), (said("Buy it.", "a customer"), shown("Buy Lumo."))):
            got = [f for f in self.faults(with_lines(0, *ls)) if "an order" in f]
            self.assertEqual(len(got), 1, ls)
            self.assertIn("'Buy Lumo.'", got[0])
        self.assertFalse(any("an order" in f for f in self.faults(with_lines(0, said("Buy it.", "a customer"), shown("Buy it.")))))         # his words, written along
        self.assertFalse(any("an order" in f for f in checks.script({**with_lines(0, said("Buy Lumo.")), "intent": "request"}, SUBJECT)[0]))

    def test_taste_is_a_note_and_never_a_fault(self):
        faults, notes = checks.script(with_lines(0, said("Imagine all in one."), shown("Imagine all in one."), said("A hand slaps the table.")), SUBJECT)
        self.assertEqual(faults, [])
        for x in ("stock phrase", "only repeats the voice", "only names what the picture shows"):
            self.assertTrue(any(x in n for n in notes), x)

    def test_nothing_specific_and_nobody_says_what_it_is(self):
        s = script()
        for b, ls in zip(s["beats"], ([said("Mornings are hard.")], [said("We're building something.")], [shown("Lumo")])):
            b["lines"] = ls
        notes = " ".join(self.notes(s))
        self.assertIn("nothing specific", notes)
        self.assertIn("nobody says what it is", notes)

    def test_a_broken_answer_is_a_fault_and_no_crash(self):
        for s in ({}, [], {"beats": None}, {"beats": []}, {"beats": ["x"]}, with_lines(0, "x"), with_lines(0, {"say": 3, "by": "x"}), with_lines(0, {"show": "x", "as": "poster"})):
            self.assertTrue(self.faults(s))


TRUTHS = {"truths": [{"moment": m, "feels": "cross"} for m in (
    "At six Ada hunts for a left shoe under the sofa", "Ben burns toast while the baby pulls his tie", "On the train Cleo sleeps against a stranger's wet umbrella",
    "Dan sets four alarms and turns them all off dreaming", "Eva drinks cold coffee standing at the school gate", "Finn scrapes ice off the car with a bank card",
    "Gus lies awake at five counting what he owes", "Hal watches the sun come up and is glad for once")]}
KINDS = list(checks.KINDS)[:4]
IDEAS = [{"name": f"Idea {i}", "idea": f"Idea number {i}.", "device": d, "first_picture": p, "turn": "it turns", "product_does": "wakes her", "without_it": False}
         for i, (d, p) in enumerate(zip(("a slap", "a cat", "indoor snow", "clocks"), ("a hand slaps a table", "a cat stares into a lamp", "snow falls inside a bedroom", "forty clocks on one wall")), 1)]


class Ideas(unittest.TestCase):
    def test_an_idea_that_leans_on_another_is_sent_back(self):
        self.assertEqual(checks.idea(IDEAS[1], IDEAS[:1]), [])
        self.assertIn("same picture", " ".join(checks.idea({**IDEAS[1], "first_picture": "A hand slaps the table"}, IDEAS[:1])))
        self.assertIn("same thing", " ".join(checks.idea({**IDEAS[1], "device": "the slap"}, IDEAS[:1])))

    def test_an_idea_that_needs_no_product_is_sent_back(self):
        self.assertIn("logo", " ".join(checks.idea({**IDEAS[0], "without_it": True}, [])))

    def test_a_moment_is_not_a_topic_and_not_said_twice(self):
        self.assertEqual(checks.truths(TRUTHS), [])
        t = copy.deepcopy(TRUTHS)
        t["truths"][0]["moment"] = "Mornings are stressful"
        t["truths"][2]["moment"] = t["truths"][1]["moment"]
        self.assertEqual(len(checks.truths(t)), 2)


UNDERSTOOD = {"said_back": "Lumo makes waking up kind.", "what": "a lamp", "who": "Ada", "better": "no fight", "why_care": "every day", "feel": "relief",
              "must_get": ["It is a lamp.", "It wakes you kindly."], "not_about": ["watts"], "question": None}
CLEAR = {"about": "A lamp that wakes you kindly.", "sells": "a lamp, to tired people", "today": "nothing yet", "best": "Good morning, Ada.", "flat": [], "unclear": [], "insulting": [], "swap": [], "send": "yes"}
GOT, MISSED = {"agree": [True, True]}, {"agree": [False, True]}


def picks(*ns):
    return {"picks": [{"number": n, "why": "funny", "weak": f"weak {n}"} for n in ns]}


def answers(**over):
    a = {"1-understand": [UNDERSTOOD], "2-truths": [TRUTHS], "4-piles": [{"piles": [[1], [2], [3], [4]]}],
         "5-pick-judge": [picks(2, 1, 3)], "5-pick-shop": [picks(2, 1, 3)], "5-pick-thumb": [picks(4, 2, 1)]}
    for k, x in zip(KINDS, IDEAS):
        a["3-idea-" + room.slug(k)] = [x]
    for n in range(1, 5):
        t = f"script-idea-{n}"
        a.update({t: [script(title=f"Script {n}")], t + "-read": [CLEAR], t + "-got": [GOT], t + "-turn-ten": [{"lines": ["Lumo helps."] * 6}], t + "-last-ten": [{"lines": ["Lumo helps."] * 6}]})
    return {**a, **over}


class Room(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def room(self, a, **kw):
        self.brain, self.reader = llm.Scripted(a), llm.Scripted(a, "stranger")
        return room.Room(self.dir, "a film for my lamp", {**SUBJECT, **kw}, self.brain, self.reader, 13, kinds=KINDS)

    def titles(self, a):
        return [o["script"]["title"] for o in self.room(a).run()]

    def test_three_scripts_and_a_page_come_out(self):
        self.assertEqual(self.titles(answers()), ["Script 2", "Script 1", "Script 4"])
        with open(os.path.join(self.dir, "page.html"), encoding="utf-8") as f:
            page = f.read()
        with open(os.path.join(self.dir, "brief-1.json"), encoding="utf-8") as f:
            b = json.load(f)
        self.assertEqual(v45.validate(b), [])
        for x in (v45.code(b), "Ada has lost this fight", "Idea number 3."):
            self.assertIn(x, page)

    def test_the_page_says_who_speaks(self):
        """The same words from other mouths are another film, and the owner chooses from this page."""
        def page(*ls):
            o = {"script": with_lines(0, *ls), "idea": IDEAS[0], "read": {"missed": [], "about": "x"}}
            return room.page(UNDERSTOOD, [o], [])
        a, b = (page(said("Is it late?", x), said("It is.", y), shown("Later")) for x, y in (("Ada", "<Bo>"), ("<Bo>", "Ada")))
        self.assertNotEqual(a, b)
        self.assertLess(a.index("Ada</span>"), a.index("Is it late?"))
        self.assertLess(a.index("Is it late?"), a.index("&lt;Bo&gt;</span>"))
        self.assertEqual(a.count("narrator</span>"), 2)                 # where people speak, the narrator is named too
        self.assertNotIn("</span>", page(said("Is it late?")))          # and where nobody else does, he need not be

    def test_the_third_place_is_the_wild_card(self):
        """Every chair names 2; 3 has more votes than 1; 4 was put first by one chair and left out by two."""
        self.assertEqual(self.titles(answers(**{"5-pick-judge": [picks(2, 3, 1)], "5-pick-shop": [picks(2, 3, 1)], "5-pick-thumb": [picks(4, 2, 1)]})), ["Script 2", "Script 3", "Script 4"])
        self.assertEqual(self.brain.requests[-1].tag.split("-")[2], "4")

    def test_a_kept_answer_that_breaks_a_new_rule_is_asked_again(self):
        """The owner adds a word that means nothing to his viewers. The question is the same as before, and the kept script says the word."""
        self.room(answers()).run()
        clean = with_lines(2, said("Hello, Ada."), shown("Lumo"), shown("In the making."))
        self.assertTrue(checks.script(script(), {**SUBJECT, "avoid_words": ["morning"]})[0])
        self.assertEqual(checks.script(clean, {**SUBJECT, "avoid_words": ["morning"]})[0], [])
        new = answers(**{f"script-idea-{n}": [{**clean, "title": f"Script {n}"}] for n in range(1, 5)})
        out = self.room(new, avoid_words=["morning"]).run()
        self.assertEqual(sorted(r.tag for r in self.brain.requests if r.tag.count("-") == 2), ["script-idea-1", "script-idea-2", "script-idea-4"])       # nothing else is asked again
        for o in out:
            self.assertEqual(checks.script(o["script"], {**SUBJECT, "avoid_words": ["morning"]})[0], [])
        self.room({}, avoid_words=["morning"]).run()                         # and now the new ones are kept

    def test_an_answer_of_the_wrong_kind_is_asked_for_again(self):
        for weak in (["slow", "sad"], 5, {"a": 1}):
            p = picks(2, 1, 3)
            p["picks"][0]["weak"] = weak
            self.assertEqual(self.titles(answers(**{"5-pick-judge": [p, picks(2, 1, 3)]})), ["Script 2", "Script 1", "Script 4"])
            self.setUp()
        for x in ("watts", 5, [{"a": 1}], [None]):
            self.assertTrue(any("not_about" in e for e in checks.understood({**UNDERSTOOD, "not_about": x})), x)
        for x in ({**UNDERSTOOD, "not_about": None}, {**UNDERSTOOD, "not_about": []}, {k: v for k, v in UNDERSTOOD.items() if k != "not_about"}):
            self.assertEqual(checks.understood(x), [])

    def test_two_ideas_of_one_pile_do_not_both_win(self):
        self.assertEqual(self.titles(answers(**{"4-piles": [{"piles": [[1, 2], [3], [4]]}]})), ["Script 2", "Script 4", "Script 3"])

    def test_ideas_with_the_same_name_keep_their_own_answers(self):
        """Names that differ only in signs, or have no Latin letter, or look like another one's second draft."""
        for names in (("The call", "The Call!"), ("הבוקר", "הלילה"), ("The call", "The call 2")):
            xs = [{"name": names[0], "kind": "a"}, {"name": names[1], "kind": "b"}, {"name": "Other", "kind": "c"}]
            got = room.tags(xs)
            self.assertEqual(got, room.tags(copy.deepcopy(xs)))
            self.assertEqual(got[2], "script-other")
            for i, a in enumerate(got):
                for b in got[:i] + got[i + 1:]:
                    self.assertFalse(b == a or b.startswith(a + "-"), (names, got))
        self.assertEqual(room.tags([{"name": f"Idea {n}", "kind": "a"} for n in (2, 1, 4)]), ["script-idea-2", "script-idea-1", "script-idea-4"])

    def test_piles_of_the_wrong_shape_are_sent_back_and_not_kept(self):
        for bad in ([[1, 2, 3, 4], [], []], [[1, 2], [3, 4], []], [[1, 2, 3, "x"], [4]], [[1, 2, 3], [4, True]], [[1, 2, 3], [4], [None]], "1234", [1, 2, 3, 4]):
            with self.subTest(bad), tempfile.TemporaryDirectory() as self.dir:
                self.assertEqual(len(self.titles(answers(**{"4-piles": [{"piles": bad}, {"piles": [[1], [2], [3], [4]]}]}))), 3)

    def test_a_question_for_the_owner_is_told_apart_from_a_missing_answer(self):
        with self.assertRaises(room.Question) as e:
            self.room(answers(**{"1-understand": [{**UNDERSTOOD, "question": "Is it for shops?"}]})).run()
        self.assertEqual(e.exception.question, "Is it for shops?")
        self.assertIsInstance(e.exception, room.Waiting)

    def test_a_call_log_cut_off_in_its_last_line_does_not_stop_the_next_run(self):
        path = os.path.join(self.dir, "calls.jsonl")
        row = json.dumps({"at": "-", "tag": "a", "model": "m", "in": 5, "out": 7, "usd": 0.0, "ok": True, "note": ""}) + "\n"

        def write(text):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        write(row + '{"at": "2026')
        m = llm.Meter(path)
        self.assertEqual((m.calls, m.tokens_in), (2, 5))                    # the request it stood for was made
        model = llm.Scripted({"a": ["hello"]})
        llm.ask(model, m, llm.Request("s", [llm.user("x")], tag="a"))
        self.assertEqual(llm.Meter(path).calls, 3)                          # and the next line did not run into the torn one
        write(row + '{"at": "2026')
        with self.assertRaisesRegex(llm.OverBudget, "cost of one request is not known"):       # where money is spent, a lost price is no small thing
            llm.Meter(path, limit_usd=1.0)
        write('{"at": "2026\n' + row)
        with self.assertRaisesRegex(ValueError, "calls.jsonl, line 1"):
            llm.Meter(path)

    def test_ideas_that_are_all_one_film_stop_the_run(self):
        with self.assertRaises(ValueError):
            self.room(answers(**{"4-piles": [{"piles": [[1, 2, 3], [4]]}]})).run()

    def test_no_idea_sees_another(self):
        self.room(answers()).run()
        asked = [r.text() for r in self.brain.requests if r.tag.startswith("3-idea")]
        self.assertEqual(len(asked), 4)
        self.assertFalse([x for x in asked if "Idea number" in x])

    def test_the_stranger_sees_the_film_and_nothing_of_the_plan(self):
        self.room(answers()).run()
        reads = [r.text() for r in self.reader.requests if r.tag.endswith("-read")]
        self.assertEqual(len(reads), 3)
        for r in reads:
            for seen in ("A hand slaps a table in the dark", "Ada has lost this fight 9,000 times.", "In the making."):
                self.assertIn(seen, r)
            for secret in ("Idea number", "waking up kind", "gently", "the fight is off", "mornings can be kind"):
                self.assertNotIn(secret, r)

    def test_what_the_stranger_says_goes_back_once(self):
        a = answers()
        a.update({"script-idea-2-read": [{**CLEAR, "best": None, "swap": ["Ikea", "Philips"], "send": "no", "flat": ["Good morning, Ada."]}], "script-idea-2-got": [MISSED],
                  "script-idea-2-2": [script(title="Better")], "script-idea-2-2-read": [CLEAR], "script-idea-2-2-got": [GOT]})
        self.assertEqual(self.titles(a)[0], "Better")
        sent = [r.text() for r in self.brain.requests if r.tag == "script-idea-2-2"]
        self.assertEqual(len(sent), 1)
        for x in ("could not say: It is a lamp.", "remembers no line", "Ikea, Philips", "would not send it", "would not miss: 'Good morning, Ada.'"):
            self.assertIn(x, sent[0])

    def test_mending_that_does_not_win_or_is_less_clear_is_dropped(self):
        flat = {"script-idea-2-read": [{**CLEAR, "flat": ["Good morning, Ada."]}], "script-idea-2-2": [script(title="Duller")], "script-idea-2-2-read": [CLEAR]}
        self.assertEqual(self.titles(answers(**copy.deepcopy(flat), **{"script-idea-2-2-got": [GOT], "script-idea-2-better": [{"better": "same", "because": "-"}]}))[0], "Script 2")
        for f in os.listdir(self.dir):
            os.unlink(os.path.join(self.dir, f))
        self.assertEqual(self.titles(answers(**flat, **{"script-idea-2-2-got": [MISSED]}))[0], "Script 2")

    def test_the_last_line_is_chosen_blind_from_ten(self):
        ten = ["Morning.", "Up at 7.", "Is it day already?", "Lumo helps.", "Ada is up first.", "Look who is up."]
        a = answers(**{"script-idea-2-last-ten": [{"lines": ten}], "script-idea-2-last": [lambda r: {"best": int(r.text().split(". Up at 7.")[0].split("\n")[-1]), "any_company": []}],
                       "script-idea-2-final-read": [CLEAR], "script-idea-2-final-got": [GOT]})
        out = self.room(a).run()[0]
        self.assertIn("Up at 7.", [checks.text(x) for _, x in checks.each(out["script"])])
        asked = next(r.text() for r in self.reader.requests if r.tag == "script-idea-2-last")
        self.assertIn("[ ... ]", asked)
        self.assertIn("Good morning, Ada.", asked)                       # the first version is one of the choices
        self.assertNotIn("Lumo helps.", asked)                           # a version with a fault is not

    def test_a_line_any_company_could_say_does_not_win(self):
        a = answers(**{"script-idea-2-last-ten": [{"lines": ["Up at 7."] * 6}], "script-idea-2-last": [{"best": 1, "any_company": [1, 2]}]})
        self.assertEqual(self.room(a).run()[0]["lines"], [])

    def test_a_faulty_script_is_sent_back_with_the_exact_fault(self):
        self.assertEqual(self.titles(answers(**{"script-idea-2": [with_lines(0, said("Still small.")), script(title="Fixed")]}))[0], "Fixed")
        self.assertTrue(any("a line the owner refused" in r.text() for r in self.brain.requests))

    def test_a_stopped_run_goes_on_and_asks_nothing_twice(self):
        with self.assertRaises(KeyboardInterrupt):
            self.room(answers(**{"5-pick-shop": [KeyboardInterrupt()]})).run()
        done = {r.tag for r in self.brain.requests}
        self.assertEqual(len(self.room(answers()).run()), 3)
        self.assertFalse(done & {r.tag for r in self.brain.requests})

    def test_a_new_request_is_not_answered_with_old_work(self):
        self.room(answers()).run()
        r = self.room(answers())
        r.request = "a film for my other lamp"
        r.run()
        self.assertIn("1-understand", [q.tag for q in self.brain.requests])

    def test_the_owner_is_asked_when_the_film_would_be_wrong_without_it(self):
        a = lambda: answers(**{"1-understand": [{**UNDERSTOOD, "question": "What does it do first?"}]})
        with self.assertRaises(room.Waiting) as w:
            self.room(a()).run()
        self.assertIn("What does it do first?", str(w.exception))
        self.assertEqual(len(self.room(a(), answers=["It glows."]).run()), 3)


class Command(unittest.TestCase):
    def test_a_chat_can_be_the_brain_through_files(self):
        a = answers(**{"3-idea-" + room.slug(k): [{**IDEAS[0], "name": f"More {i}", "device": f"thing{i}", "first_picture": f"sight{i}"}] for i, k in enumerate(list(checks.KINDS)[4:])},
                    **{"4-piles": [{"piles": [[i + 1] for i in range(len(checks.KINDS))]}]})
        with tempfile.TemporaryDirectory() as d:
            s = os.path.join(d, "s.json")
            with open(s, "w", encoding="utf-8") as f:
                json.dump(SUBJECT, f)
            for _ in range(80):
                with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                    code = command.main([s, "a film for my lamp", os.path.join(d, "work"), "--seconds", "13"])
                if code != 3:
                    break
                ask = out.getvalue().split(" has a question")[0]
                with open(ask[:-3] + ".json", "w", encoding="utf-8") as f:
                    json.dump(a[os.path.basename(ask)[:-10]].pop(0), f)
            self.assertEqual((code, err.getvalue()), (0, ""))
            self.assertIn("a stranger got it", out.getvalue())

    def test_a_server_that_is_not_here_needs_a_key_and_a_price(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            command.main(["s", "r", "f", "--brain", "x@https://api.example.com/v1"])

    def test_the_owners_answer_reaches_the_writer(self):
        self.assertIn("It glows.", prompts.understand("x", {**SUBJECT, "answers": ["It glows."]}))


class Aidal(unittest.TestCase):
    """The film the owner refused and the one he found too weak, as the checks see them."""
    def of(self, name):
        with open(os.path.join(WRITER, "bench", name + ".json"), encoding="utf-8") as f:
            return checks.script(json.load(f), room.subject(os.path.join(WRITER, "subjects", "aidal.json")))

    def test_the_refused_film_is_stopped(self):
        self.assertGreaterEqual(sum("refused" in f for f in self.of("one_number")[0]), 3)

    def test_the_brief_read_back_is_stopped(self):
        faults, notes = self.of("manage")
        self.assertTrue(any("'Aidal helps you manage it all.' says Aidal does this today" in f for f in faults))
        self.assertTrue(any("own sentence" in f for f in faults))
        self.assertTrue(any("nobody says what it is" in n for n in notes))

    def test_the_bench_prints_what_a_stranger_said(self):
        keep, command.model = command.model, lambda spec, role, a, p: llm.Scripted({"one_number-read": [CLEAR], "one_number-got": [{"agree": [False, True, True]}]}, role)
        self.addCleanup(setattr, command, "model", keep)
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            bench.main([os.path.join(WRITER, "subjects", "aidal.json"), os.path.join(WRITER, "bench", "one_number.json"), "--reader", "x", "--folder", d])
        self.assertIn("a stranger could not say: It is an AI.", out.getvalue())


class Shapes(unittest.TestCase):
    """What a model sends can have any shape. A wrong one is a problem to send back to it, and never the end of the run."""

    def test_an_answer_that_is_no_object_is_asked_again(self):
        for want, bad in (("tool", [[], [{"a": 1}], "text", 5, True]), ("json", ["[]", "5"])):
            for x in bad:
                model = mock.Mock(price=(0.0, 0.0))
                model.name, sent = "m", []

                def send(req, x=x, sent=sent):
                    sent.append(req)
                    first = len(sent) == 1
                    return llm.Reply("", x if first else {"a": 1}, 1, 1) if want == "tool" else llm.Reply(x if first else '{"a": 1}', None, 1, 1)
                model.send = send
                got = llm.ask_json(model, llm.Meter(limit_usd=1.0), llm.Request("s", [llm.user("q")], want, None, 50, "t"), lambda a: [] if a.get("a") == 1 else ["a is missing"])
                self.assertEqual((got, len(sent)), ({"a": 1}, 2), (want, x))
                self.assertIn("not a JSON object", sent[1].text())

    def test_a_check_that_trips_over_an_answer_sends_it_back(self):
        model = llm.Scripted({"t": [{"length": "13"}, {"length": 13}]})
        self.assertEqual(llm.ask_json(model, llm.Meter(limit_usd=1.0), llm.Request("s", [llm.user("q")], "json", None, 50, "t"), lambda a: ["too long"] if a["length"] > 20 else []), {"length": 13})
        self.assertIn("wrong shape", model.requests[1].text())

    def test_a_length_in_quotes_is_a_fault_of_the_script(self):
        s = script()
        self.assertEqual([f for f in checks.script(s, SUBJECT)[0] if "length_s" in f], [])
        for bad in ("13", "", [13], {"s": 13}, True):
            self.assertTrue(any("length_s" in f for f in checks.script({**s, "length_s": bad}, SUBJECT)[0]), bad)


class Money(unittest.TestCase):
    def test_waiting_for_an_answer_by_hand_is_no_request(self):
        with tempfile.TemporaryDirectory() as d:
            meter = llm.Meter(limit_usd=1.0)
            for _ in range(3):
                with self.assertRaises(room.Waiting):
                    llm.ask(room.ByHand(d), meter, llm.Request("s", [llm.user("q")], "json", None, 5000, "t"))
            self.assertEqual((meter.calls, meter.tokens_in, meter.tokens_out, meter.held), (0, 0, 0, 0))

    def test_a_tool_is_a_part_of_what_is_sent(self):
        tool = {"name": "beats", "description": "d" * 3000, "schema": {"type": "object", "properties": {"x" * 60000: {"type": "string"}}}}
        req = llm.Request("s", [llm.user("q")], "tool", tool, 10, "t")
        self.assertGreater(llm.estimate(req), 63000 // llm.CHARS_PER_TOKEN)
        model = llm.Scripted({"t": [{"a": 1}]}, price=(1.0, 1.0))
        with self.assertRaises(llm.OverBudget):
            llm.ask(model, llm.Meter(limit_usd=0.001), req)
        self.assertEqual(model.requests, [])

    def test_an_answer_that_cannot_be_read_is_paid_for(self):
        """What the provider counted is charged; when it is not known how much was written, the most it can be. A refusal wrote nothing."""
        odd = {"content": [{"type": "tool_use"}]}

        def late(*a):
            raise TimeoutError("the read timed out")

        def refused(*a):
            raise llm.ModelError("HTTP 400: no")

        def cut(*a):
            raise llm.Unread("no usable answer")
        chat, messages = llm.OpenAICompatible, llm.Anthropic
        for kind, answer, tin, tout in ((messages, {**odd, "usage": {"input_tokens": 71, "output_tokens": 900}}, 71, 900),
                                        (messages, odd, None, 5000), (chat, {"usage": "none"}, None, 5000), (chat, [], None, 5000), (chat, late, None, 5000), (chat, cut, None, 5000), (chat, lambda *a: {}["x"], None, 5000), (chat, refused, None, 0)):
            model = kind("m", "https://x.y", None, price=(1.0, 10.0), transport=answer if callable(answer) else lambda *a: answer)
            meter, req = llm.Meter(limit_usd=1.0), llm.Request("s", [llm.user("q")], "json", None, 5000, "t")
            with self.subTest(answer=str(answer)[:60]), self.assertRaises((llm.ModelError, TimeoutError)):
                try:
                    llm.ask(model, meter, req)
                finally:
                    self.assertEqual((meter.tokens_in, meter.tokens_out), (tin or llm.estimate(req), tout))
                    self.assertAlmostEqual(meter.held, 0)

    def test_a_tool_answer_that_is_cut_off_is_asked_again_and_paid_for(self):
        sent = []

        def transport(url, headers, body):
            sent.append(body)
            args = '{"a": 1}' if len(sent) == 3 else '{"a": ["one", "tw'
            return {"choices": [{"message": {"tool_calls": [{"function": {"arguments": args}}]}}], "usage": {"prompt_tokens": 10, "completion_tokens": 100}}
        model = llm.OpenAICompatible("m", "https://x.y", None, price=(1.0, 10.0), transport=transport)
        meter = llm.Meter(limit_usd=1.0)
        req = llm.Request("s", [llm.user("q")], "tool", {"name": "t", "schema": {}}, 5000, "t")
        self.assertEqual(llm.ask_json(model, meter, req, lambda a: []), {"a": 1})
        self.assertEqual((len(sent), meter.tokens_out), (3, 300))
        self.assertIn('"tw', json.dumps(sent[1]["messages"], ensure_ascii=False).replace("\\", ""))      # it is shown what it sent
        with self.assertRaises(llm.GaveUp):
            llm.ask_json(llm.OpenAICompatible("m", "https://x.y", None, transport=lambda *a: sent.clear() or transport(*a)), meter, req, lambda a: [])

    def test_an_answer_that_never_came_whole_is_told_from_a_refusal(self):
        refusal = urllib.error.HTTPError("https://x.y", 429, "busy", {}, io.BytesIO(b"slow down"))
        for e, unread in ((refusal, False), (urllib.error.URLError("no route"), False), (TimeoutError("read"), True), (http.client.IncompleteRead(b"x"), True), (ConnectionResetError("gone"), True)):
            with mock.patch.object(urllib.request, "urlopen", side_effect=e), self.assertRaises(llm.ModelError) as got:
                llm.http_post("https://x.y/z", {}, {})
            self.assertEqual(isinstance(got.exception, llm.Unread), unread, e)

    def test_an_answer_given_as_an_object_costs_its_length_too(self):
        """A provider that counts nothing and answers through a tool: the text is empty, and the object is what was paid for."""
        data = {"beats": ["a word " * 1700]}
        model = mock.Mock(price=(1.0, 10.0))
        model.name = "m"
        for reply, least in ((llm.Reply("", data, None, None), 11900 // llm.CHARS_PER_TOKEN), (llm.Reply("a word " * 1700, None, None, None), 11900 // llm.CHARS_PER_TOKEN), (llm.Reply("", data, None, 7), 7)):
            meter, req = llm.Meter(limit_usd=1.0), llm.Request("s", [llm.user("q")], "json", None, 6000, "t")
            worst = meter.reserve(model, req)
            meter.settle(model, req, worst, reply, True)
            self.assertGreaterEqual(meter.tokens_out, least)
            self.assertEqual(meter.tokens_out == 7, reply.tokens_out == 7)
            self.assertGreaterEqual(meter.spent, least * 10 / 1e6)


if __name__ == "__main__":
    unittest.main()
