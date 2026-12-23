import datetime, json, multiprocessing, os, tempfile, unittest
from director import spend
from director.spend import Book, Refused

DAY = datetime.date(2026, 12, 22)


def plan(*jobs, **k):
    return {"currency": "USD", "price_source": "provider's price list", "priced_on": "2026-12-22",
            "jobs": [{"id": i, "units": u, "unit_price": p} for i, u, p in jobs], **k}


def _race(path, job, q):
    try:
        Book(path, DAY).reserve(job); q.put(1)
    except Refused:
        q.put(0)


class Spend(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.b = Book(os.path.join(d.name, "book.json"), DAY)

    def ready(self, limit="1.00", *jobs):
        self.b.quote(plan(("test", 4, "0.07"), *(jobs or [("a", 5, "0.07"), ("b", 5, "0.07")])), DAY)
        self.b.approve(limit, "Owner", "Yes go ahead")

    def test_the_whole_life(self):
        self.ready()
        self.assertEqual(str(self.b.reserve("test")), "0.72")
        self.b.settle("test", "0.278016")
        self.b.accept_test("sharp, and the lightning lands")
        self.b.reserve("a"); self.b.settle("a", "0.35")
        s = self.b.summary()
        self.assertEqual((s["charged"], s["left"], s["reserved"]), ("0.628016", "0.371984", "0.000000"))

    def test_no_yes_no_spending(self):
        self.b.quote(plan(("test", 1, "0.01")), DAY)
        with self.assertRaisesRegex(Refused, "not approved"):
            self.b.reserve("test")

    def test_no_yes_before_a_price(self):
        with self.assertRaisesRegex(Refused, "no quote"):
            self.b.approve("4", "Owner", "Yes")

    def test_one_test_first(self):
        self.ready()
        self.b.reserve("test")
        for step in (lambda: None, lambda: self.b.settle("test", "0.28")):
            step()
            with self.assertRaisesRegex(Refused, "one test first"):
                self.b.reserve("a")
        self.b.accept_test("good")
        self.b.reserve("a")

    def test_the_test_cannot_be_accepted_before_it_is_made(self):
        self.ready()
        self.b.reserve("test")
        with self.assertRaises(Refused):
            self.b.accept_test("good")

    def test_the_limit_holds_and_a_refusal_changes_nothing(self):
        self.ready("0.63", ("a", 5, "0.07"), ("b", 1, "0.01"))
        self.b.reserve("test"); self.b.settle("test", "0.28"); self.b.accept_test("good")
        self.b.reserve("a")                                    # exactly the limit
        before = self.b.read()
        with self.assertRaisesRegex(Refused, "0.00 of the 0.63 limit is left"):
            self.b.reserve("b")
        self.assertEqual(self.b.read(), before)

    def test_a_charge_above_the_price_counts(self):
        self.ready("0.70")
        self.b.reserve("test"); self.b.settle("test", "0.50"); self.b.accept_test("good")
        with self.assertRaises(Refused):
            self.b.reserve("a")

    def test_a_charge_past_the_limit_is_a_breach_and_stops_the_book(self):
        self.ready("1.00", ("a", 1, "0.01"))                   # review of #38: the guard only recorded it
        self.b.reserve("test")
        said = self.b.settle("test", "1.50")
        self.assertIn("0.50 past the 1.00 limit", said)
        s = self.b.summary()
        self.assertEqual((s["charged"], s["left"], s["over_limit"], s["stopped"]), ("1.50", "-0.50", "0.50", said))
        self.b.accept_test("good")
        with self.assertRaisesRegex(Refused, "test was charged 1.50, not 0.28"):
            self.b.reserve("a")

    def test_a_charge_above_its_price_stops_the_book_even_inside_the_limit(self):
        self.ready("5.00")                                     # the price was wrong, so the next one is too
        self.b.reserve("test"); self.assertTrue(self.b.settle("test", "0.29")); self.b.accept_test("good")
        with self.assertRaisesRegex(Refused, "ask the owner"):
            self.b.reserve("a")
        self.b.approve("5.00", "Owner", "Yes, go on at that price")
        self.assertIsNone(self.b.summary()["stopped"])
        self.b.reserve("a")
        self.assertIsNone(self.b.settle("a", "0.35"))
        self.assertEqual(self.b.read()["jobs"]["test"]["over_price"], "0.01")      # still on record

    def test_a_job_already_sent_can_be_settled_after_a_breach(self):
        self.ready("1.00")
        self.b.reserve("test"); self.b.settle("test", "0.28"); self.b.accept_test("good")
        self.b.reserve("a"); self.b.reserve("b")
        self.b.settle("a", "0.90"); self.b.settle("b", "0.35")
        s = self.b.summary()
        self.assertEqual((s["charged"], s["over_limit"]), ("1.53", "0.53"))

    def test_a_job_is_sent_once(self):
        self.ready()
        self.b.reserve("test")
        with self.assertRaisesRegex(Refused, "already sent"):
            self.b.reserve("test")
        with self.assertRaisesRegex(ValueError, "its own id"):
            self.b.quote(plan(("test", 4, "0.07")), DAY)

    def test_release_gives_it_back_and_allows_a_new_test(self):
        self.ready()
        self.b.reserve("test"); self.b.release("test", "the provider refused the prompt and charged 0")
        self.assertEqual(self.b.summary()["left"], "1.00")
        self.b.reserve("a")

    def test_amounts_are_exact(self):
        for bad in (0.07, "-1", "NaN", "Infinity", "x", None, True):
            with self.assertRaises(ValueError):
                spend.money(bad)
        self.ready("0.3", ("a", 1, "0.1"))
        self.b.quote(plan(("x", 3, "0.1")), DAY)
        self.assertEqual(self.b.read()["quoted"]["x"]["cost"], "0.3")

    def test_old_prices_are_refused(self):
        with self.assertRaisesRegex(ValueError, "look them up again"):
            self.b.quote(plan(("a", 1, "1")), DAY + datetime.timedelta(days=3))

    def test_an_old_quote_cannot_be_reserved(self):
        self.ready()
        with self.assertRaisesRegex(Refused, "quote it again"):
            Book(self.b.path, DAY + datetime.timedelta(days=3)).reserve("test")
        self.b.reserve("test")

    def test_a_quote_from_before_prices_had_dates(self):
        # review of 6ef5fcb: a book made by an earlier version ended in a KeyError
        self.ready()
        b = self.b.read()
        for undated in ({}, {"priced_on": None}, {"priced_on": ""}):
            for j in b["quoted"].values():
                j.pop("priced_on", None)
                j.update(undated)
            with open(self.b.path, "w") as f:
                json.dump(b, f)
            with self.assertRaisesRegex(Refused, "quote it again"):
                self.b.reserve("test")
        self.b.quote(plan(("test", 4, "0.07")), DAY)
        self.b.reserve("test")

    def test_the_length_in_a_plan_is_a_number(self):
        for bad in ("4", 0, -1, True, None, float("inf"), 1e300):
            p = plan(("a", 1, "1")); p["jobs"][0]["seconds"] = bad
            with self.assertRaisesRegex(ValueError, "seconds"):
                self.b.quote(p, DAY)

    def test_the_whole_plan_can_be_priced_again_after_some_of_it_was_sent(self):
        # break test of c1d9323: prices ran out after the test shot, and the plan's next quote was refused
        self.ready("5.00")
        self.b.reserve("test"); self.b.settle("test", "0.28"); self.b.accept_test("good")
        later = DAY + datetime.timedelta(days=4)
        b, new = Book(self.b.path, later), plan(("test", 4, "0.08"), ("a", 5, "0.08"), ("b", 5, "0.08"), priced_on=str(later))
        with self.assertRaisesRegex(Refused, "quote it again"):
            b.reserve("a")
        self.assertEqual(b.quote(new)["total"], "0.80")                # what is still to be sent
        b.reserve("a")
        self.assertEqual((b.read()["jobs"]["test"]["charged"], b.read()["jobs"]["a"]["cost"]), ("0.28", "0.40"))
        with self.assertRaisesRegex(Refused, "already sent"):
            b.reserve("test")
        with self.assertRaisesRegex(ValueError, "its own id"):         # a different order under a sent job's name
            b.quote(plan(("test", 9, "0.08"), priced_on=str(later)))
        b.reserve("b")
        with self.assertRaisesRegex(ValueError, "nothing is left"):
            b.quote(new)

    def test_a_new_quote_names_what_it_leaves_out_and_what_is_used(self):
        # second look at the break test's fixes: a released job was called sent, and the total was not a limit to approve
        self.ready("5.00")
        self.b.reserve("test"); self.b.settle("test", "0.28"); self.b.accept_test("good")
        self.b.reserve("a"); self.b.release("a", "refused, charged 0")
        q = self.b.quote(plan(("test", 4, "0.07"), ("a", 5, "0.07"), ("b", 5, "0.07")), DAY)
        self.assertEqual((q["sent"], q["released"], q["total"], q["used"], q["limit_needed"]), (["test"], ["a"], "0.35", "0.28", "0.63"))
        with self.assertRaisesRegex(Refused, "was released"):
            self.b.reserve("a")
        self.b.reserve("b")
        with self.assertRaisesRegex(ValueError, "a was released.*new id"):
            self.b.quote(plan(("test", 4, "0.07"), ("a", 5, "0.07"), ("b", 5, "0.07")), DAY)

    def test_the_limit_needed_covers_every_job_still_to_be_sent(self):
        # review of b889311: a second quote gave a limit for itself alone
        self.b.quote(plan(("a", 1, "1"), ("b", 1, "1")), DAY)
        q = self.b.quote(plan(("c", 1, "1")), DAY)
        self.assertEqual((q["total"], q["waiting"], q["limit_needed"]), ("1", ["a", "b", "c"], "3"))
        self.b.approve(q["limit_needed"], "O", "yes")
        self.b.reserve("a"); self.b.settle("a", "1"); self.b.accept_test("good"); self.b.reserve("b"); self.b.reserve("c")

    def test_an_unquoted_job(self):
        self.ready()
        with self.assertRaisesRegex(Refused, "not quoted"):
            self.b.reserve("surprise")

    def test_jobs_sent_together_cannot_pass_the_limit(self):
        self.ready("1.00", *[(f"j{i}", 1, "0.10") for i in range(12)])
        self.b.reserve("test"); self.b.settle("test", "0.28"); self.b.accept_test("good")
        q = multiprocessing.Queue()
        ps = [multiprocessing.Process(target=_race, args=(self.b.path, f"j{i}", q)) for i in range(12)]
        [p.start() for p in ps]; got = sum(q.get(timeout=30) for _ in ps); [p.join() for p in ps]
        self.assertEqual(got, 7)
        self.assertEqual(self.b.summary()["left"], "0.02")
