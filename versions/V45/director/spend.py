"""The spending guard: a price first, one test, the owner's yes, then a stop before the limit.

A book is one JSON file for one production. Its life is: quote() a list of paid jobs at prices
somebody looked up; approve() a limit in the owner's words; reserve() each job before it is sent to
a provider; settle() it with what was charged, or release() it when nothing was. Money reserved
counts as spent, so jobs sent together cannot pass the limit between them. The first job is a test:
until it is settled and accepted (accept_test), no other may be reserved.

The limit is on what may be SENT, at the quoted prices. The book sends nothing and holds no key or
card, so it cannot stop a provider from charging more than it quoted, nor someone who does not ask
it first. Where the provider has a spending cap of its own, set that too: only the provider can
hold a charge down. What the book does is notice: a charge above its price, or past the limit,
stops it, and no job may be reserved until the owner has seen it and approved again.
"""
from __future__ import annotations
import contextlib, datetime, json, os
from decimal import Decimal, InvalidOperation
from . import ROOT  # noqa: F401  puts studio on the path
from studio.ledger import locked
from .files import load, publish, seconds

MAX_PRICE_AGE_DAYS = 2


class Refused(RuntimeError):
    """The guard said no. Nothing was spent by asking."""


def money(v) -> Decimal:
    """An amount, from text or a whole number. A float is refused: 0.1 is not ten cents."""
    if isinstance(v, bool) or not isinstance(v, (str, int, Decimal)):
        raise ValueError(f"{v!r}: write an amount as text, such as \"0.07\"")
    try:
        d = Decimal(v)
    except InvalidOperation:
        raise ValueError(f"{v!r} is not an amount") from None
    if not d.is_finite() or d < 0:
        raise ValueError(f"{v!r} is not an amount")
    return d


def _old(priced_on: str, today: datetime.date | None = None) -> bool:
    age = ((today or datetime.date.today()) - datetime.date.fromisoformat(priced_on)).days
    return age > MAX_PRICE_AGE_DAYS or age < -1


def price(plan: dict, today: datetime.date | None = None) -> dict:
    """What a plan costs, job by job. plan: {currency, price_source, priced_on (YYYY-MM-DD),
    jobs: [{id, what, units, unit_price, seconds (optional: a clip's ordered length)}]}."""
    for k in ("currency", "price_source", "priced_on"):
        if not isinstance(plan.get(k), str) or not plan[k].strip():
            raise ValueError(f"plan: {k} is required")
    if _old(plan["priced_on"], today):
        raise ValueError(f"the prices are from {plan['priced_on']}: look them up again")
    jobs = {}
    for j in plan.get("jobs") or []:
        if not isinstance(j.get("id"), str) or not j["id"] or j["id"] in jobs:
            raise ValueError(f"job id {j.get('id')!r} is missing or used twice")
        if "seconds" in j and not (seconds(j["seconds"]) and j["seconds"]):
            raise ValueError(f"{j['id']}: seconds must be a positive number")
        cost = money(j.get("units")) * money(j.get("unit_price"))
        jobs[j["id"]] = {"what": str(j.get("what", "")), "units": str(j["units"]), "unit_price": str(j["unit_price"]), "cost": str(cost),
                         "priced_on": plan["priced_on"], **({"seconds": j["seconds"]} if "seconds" in j else {})}
    if not jobs:
        raise ValueError("plan: no jobs")
    return {"currency": plan["currency"], "price_source": plan["price_source"], "priced_on": plan["priced_on"], "jobs": jobs,
            "total": str(sum(money(j["cost"]) for j in jobs.values()))}


class Book:
    def __init__(self, path: str, today: datetime.date | None = None):
        self.path, self.today = path, today          # today: the date to go by, for tests; else the clock's

    def read(self) -> dict:
        return load(self.path) if os.path.isfile(self.path) else {"quoted": {}, "limit": None, "jobs": {}, "log": []}

    @contextlib.contextmanager
    def _edit(self, what: str):
        """One change at a time, on what the file says now. An error inside changes nothing."""
        with locked(self.path + ".lock"):
            b = self.read()
            note: dict = {}
            yield b, note
            b["log"].append({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "did": what, **note})
            publish(self.path, json.dumps(b, indent=1, ensure_ascii=False) + "\n")

    @staticmethod
    def _used(b: dict) -> Decimal:
        return sum((money(j["charged"] if j["state"] == "settled" else j["cost"]) for j in b["jobs"].values()
                    if j["state"] != "released"), Decimal(0))

    def quote(self, plan: dict, today: datetime.date | None = None) -> dict:
        """Price a plan and add its jobs to the book. The same job may be quoted again until it is
        reserved, at a new price. Jobs of the plan that were sent already are left as they are, so a
        whole plan can be priced again half way. They are named in "sent", and released ones in
        "released"; neither is in the total. The limit is for the whole book, so "limit_needed" is
        what is used already and every job still "waiting" to be sent, from earlier quotes too."""
        q = price(plan, today or self.today)
        with self._edit("quote") as (b, note):
            if b.get("currency", q["currency"]) != q["currency"]:
                raise ValueError(f"this book is in {b['currency']}")
            known = sorted(set(q["jobs"]) & set(b["jobs"]))
            q["released"] = [j for j in known if b["jobs"][j]["state"] == "released"]
            q["sent"] = [j for j in known if j not in q["released"]]
            for j in known:
                new, old = q["jobs"].pop(j), b["jobs"][j]
                if any(new.get(k, old.get(k)) != old.get(k, new.get(k)) for k in ("what", "units", "seconds")):
                    raise ValueError(f"{j} was already sent as another order, so give a retake its own id")
            if not q["jobs"]:
                raise ValueError("nothing is left to quote: " + "; ".join([f"{j} was already sent" for j in q["sent"]] + [f"{j} was released" for j in q["released"]])
                                 + ". Give a retake its own id: a new id")
            q["total"] = str(sum((money(j["cost"]) for j in q["jobs"].values()), Decimal(0)))
            q["used"] = str(self._used(b))
            b["currency"] = q["currency"]
            b["quoted"].update(q["jobs"])
            q["waiting"] = sorted(b["quoted"])
            q["limit_needed"] = str(sum((money(j["cost"]) for j in b["quoted"].values()), money(q["used"])))
            note.update(total=q["total"], price_source=q["price_source"], priced_on=q["priced_on"])
        return q

    def approve(self, limit: str, by: str, words: str) -> None:
        """The owner's limit for the whole book, in their words. Only after they gave it. A later
        yes replaces the limit and lets a stopped book go on; what is already spent still counts."""
        lim = money(limit)
        if not by.strip() or not words.strip():
            raise ValueError("an approval needs who gave it and what they said")
        with self._edit("approve") as (b, note):
            if not b["quoted"] and not b["jobs"]:
                raise Refused("there is no quote yet: show the price before asking for a yes")
            b["limit"] = str(lim)
            b.pop("stopped", None)
            note.update(limit=str(lim), by=by.strip(), words=words.strip())

    def reserve(self, job: str) -> Decimal:
        """Take a job's price out of the limit, just before it is sent. Raises Refused, and
        reserves nothing, if the job was not quoted, or too long ago, was already sent, comes before the test is
        accepted, or would pass the limit. Returns what is left."""
        with self._edit("reserve") as (b, note):
            if b["limit"] is None:
                raise Refused("the owner has not approved a limit")
            if b.get("stopped"):
                raise Refused(b["stopped"])
            if b["jobs"].get(job, {}).get("state") == "released":
                raise Refused(f"{job} was released: quote it again under a new id")
            if job in b["jobs"]:
                raise Refused(f"{job} was already sent: collect it, or quote a retake under its own id")
            if job not in b["quoted"]:
                raise Refused(f"{job} was not quoted")
            sent = [j for j in b["jobs"].values() if j["state"] != "released"]
            if sent and not b.get("test_accepted"):
                raise Refused("one test first: settle it, look at it, then accept_test()")
            day = b["quoted"][job].get("priced_on")         # a book from before 6ef5fcb does not say
            if not day or _old(day, self.today):
                raise Refused(f"the price of {job} is from {day or 'an unknown day'}: look it up and quote it again")
            cost, left = money(b["quoted"][job]["cost"]), money(b["limit"]) - self._used(b)
            if cost > left:
                raise Refused(f"{job} costs {cost} {b['currency']}, and {left} of the {b['limit']} limit is left")
            b["jobs"][job] = {**b["quoted"].pop(job), "state": "reserved"}
            note.update(job=job, cost=str(cost))
        return left - cost

    def settle(self, job: str, charged: str) -> str | None:
        """What the provider says it charged. The money is gone, so any amount is recorded. One above
        the job's price stops the book, since the other prices may be wrong too: the reason is kept
        as "stopped" and returned. Jobs already sent can still be settled."""
        got = money(charged)
        with self._edit("settle") as (b, note):
            if b["jobs"].get(job, {}).get("state") != "reserved":
                raise ValueError(f"{job} is not waiting for a charge")
            b["jobs"][job].update(state="settled", charged=str(got))
            note.update(job=job, charged=str(got))
            cost, said = money(b["jobs"][job]["cost"]), None
            if got > cost:
                past = self._used(b) - money(b["limit"])
                said = (f"{job} was charged {got}, not {cost}" + (f": {past} past the {b['limit']} limit" if past > 0 else "")
                        + ". Send nothing more: tell the owner, and ask the owner for a new limit")
                b["jobs"][job]["over_price"] = str(got - cost)
                b["stopped"] = said
                note.update(stopped=said)
        return said

    def release(self, job: str, why: str) -> None:
        """Give a reservation back: the provider refused the job and charged nothing. When it is
        not known whether it charged, leave the job reserved."""
        if not why.strip():
            raise ValueError("say how you know nothing was charged")
        with self._edit("release") as (b, note):
            if b["jobs"].get(job, {}).get("state") != "reserved":
                raise ValueError(f"{job} is not waiting for a charge")
            b["jobs"][job]["state"] = "released"
            note.update(job=job, why=why.strip())

    def accept_test(self, why: str) -> None:
        """Somebody looked at the test and it is worth going on."""
        if not why.strip():
            raise ValueError("say what the test showed")
        with self._edit("accept_test") as (b, note):
            if not any(j["state"] == "settled" for j in b["jobs"].values()):
                raise Refused("no test has been made and settled")
            b["test_accepted"] = True
            note.update(why=why.strip())

    def summary(self) -> dict:
        b = self.read()
        used = self._used(b)
        settled = sum((money(j["charged"]) for j in b["jobs"].values() if j["state"] == "settled"), Decimal(0))
        past = Decimal(0) if b["limit"] is None else max(Decimal(0), used - money(b["limit"]))
        return {"currency": b.get("currency"), "limit": b["limit"], "over_limit": str(past), "stopped": b.get("stopped"), "charged": str(settled), "reserved": str(used - settled),
                "left": None if b["limit"] is None else str(money(b["limit"]) - used),
                "quoted_not_sent": str(sum((money(j["cost"]) for j in b["quoted"].values()), Decimal(0))),
                "jobs": {k: j["state"] for k, j in b["jobs"].items()}}
