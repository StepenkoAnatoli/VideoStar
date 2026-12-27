"""The writers' room: the steps in order, each kept in a file, so that a stopped run goes on where it stopped.

    understand → true moments → one idea of each kind, asked for alone → a stranger piles the same ones → three chairs pick
    → write → check → a stranger meets the film → mend once → ten versions of the two lines that matter → the owner's page

The brain is any model of llm.py. ByHand is the free one: it writes each question to a file and waits for the answer
in another, so any chat can be the brain. The reader should be a different model, or at least a new chat: whoever
wrote the words, or saw the plan, can no longer tell whether they are clear."""
from __future__ import annotations
import html
import json
import os
import re
from director import brief as v45
from director.files import digest, publish
from . import checks, llm, prompts

FIELDS = ("name", "one_line", "for_whom")


def tags(ideas: list[dict]) -> list[str]:
    """The name each idea's files begin with. Two names may differ only in signs, or hold no Latin letter: such an
    idea gets the digest of its name and kind too, so that no idea writes over another one's answers."""
    plain = ["script-" + (slug(x["name"]) or "idea") for x in ideas]
    return [t if not any(j != i and (o + "-").startswith(t + "-") or j != i and (t + "-").startswith(o + "-") for j, o in enumerate(plain)) else f"{t}-{digest([x['name'], x.get('kind')])[:6]}"
            for i, (t, x) in enumerate(zip(plain, ideas))]


class Waiting(Exception):
    """An answer is missing; the message says which file to write."""
    sent = False                            # nobody was asked yet: it is no request, and costs nothing


class Question(Waiting):
    """The brain needs to know something only the owner can say."""
    def __init__(self, question: str):
        super().__init__(f"ask the owner first: {question} Put the answer in the subject file as \"answers\", and run again")
        self.question = question


class ByHand:
    """Questions as files. FOLDER/01-ideas-1a2b3c.md is answered in FOLDER/01-ideas-1a2b3c.json (or .txt)."""
    price = (0.0, 0.0)

    def __init__(self, folder: str, name: str = "by hand"):
        self.folder, self.name = folder, name

    def send(self, req: llm.Request) -> llm.Reply:
        os.makedirs(self.folder, exist_ok=True)
        base = os.path.join(self.folder, f"{re.sub(r'[^a-z0-9]+', '-', req.tag.lower()).strip('-')}-{digest([req.system, req.turns])[:6]}")
        for end in (".json", ".txt"):
            if os.path.isfile(base + end):
                with open(base + end, encoding="utf-8") as f:
                    return llm.Reply(f.read(), None, 0, 0)
        publish(base + ".md", req.system + "\n\n" + "\n\n".join(("Your answer was:\n" if t["role"] == "assistant" else "") + "\n".join(p["text"] for p in t["parts"]) for t in req.turns) + "\n")
        raise Waiting(f"{base}.md has a question; put the answer in {base}.json")


def subject(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    missing = [k for k in FIELDS if not s.get(k)]
    if missing:
        raise ValueError(f"{path}: {', '.join(missing)} missing")
    return s


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class Room:
    def __init__(self, folder: str, request: str, subject: dict, brain, reader, length: float = 20, look: str = "", meter: llm.Meter | None = None, kinds=None):
        if not request.strip():
            raise ValueError("what should the film be about?")
        self.folder, self.request, self.s, self.brain, self.reader, self.length, self.look = folder, request, subject, brain, reader, length, look
        self.kinds = list(kinds or checks.KINDS)
        self.meter = meter or llm.Meter(os.path.join(folder, "calls.jsonl"))

    def _ask(self, who, tag: str, words: str, check=lambda a: []) -> dict:
        """One question. The answer is kept with the digest of the question: a changed question is asked again,
        and so is one whose kept answer breaks a rule that is new."""
        path, key = os.path.join(self.folder, tag + ".json"), digest([words, who.name])
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                old = json.load(f)
            if old.get("asked") == key and not llm.faults(old["answer"], check):
                return old["answer"]
        a = llm.ask_json(who, self.meter, llm.Request(prompts.VOICE if who is self.brain else prompts.READER, [llm.user(words)], "json", None, 4000 if who is self.brain else 900, tag), check)
        publish(path, json.dumps({"asked": key, "answer": a}, ensure_ascii=False, indent=1) + "\n")
        return a

    def understand(self) -> dict:
        u = self._ask(self.brain, "1-understand", prompts.understand(self.request, self.s), checks.understood)
        if u.get("question") and not self.s.get("answers"):
            raise Question(str(u["question"]))
        return u

    def ideas(self, u: dict) -> list[dict]:
        """One request for each kind, so that no idea leans on another; then a stranger says which are the same film."""
        t = self._ask(self.brain, "2-truths", prompts.truths(u, self.s), checks.truths)["truths"]
        out: list[dict] = []
        for i, kind in enumerate(self.kinds):
            some = [t[(i * 3 + j) % len(t)] for j in range(3)]
            x = self._ask(self.brain, "3-idea-" + slug(kind), prompts.idea(kind, u, some, self.s), lambda a: checks.idea(a, out))
            out.append({**x, "kind": kind})
        n = len(out)
        p = self._ask(self.reader, "4-piles", prompts.piles(out), lambda a: [] if isinstance(a.get("piles"), list) and all(isinstance(x, list) and x and all(type(k) is int for k in x) for x in a["piles"]) and
                      sorted(k for x in a["piles"] for k in x) == list(range(1, n + 1)) else [f"every number from 1 to {n} exactly once, and no empty pile"])["piles"]
        for k, pile in enumerate(p):
            for i in pile:
                out[i - 1]["pile"] = k
        if len(p) < 3:
            raise ValueError(f"a stranger sees only {len(p)} different films in {n} ideas: delete the 3-idea files that are the same and run again")
        return out

    def three(self, u: dict, xs: list[dict]) -> list[dict]:
        """Two places by votes, the third for the wild card: put first by one chair and left out by another. Agreement finds the pleasant idea."""
        n, votes, first, seen = len(xs), {}, [], {}

        def ok(a):
            p = a.get("picks")
            good = isinstance(p, list) and len(p) == 3 and all(isinstance(x, dict) and isinstance(x.get("number"), int) and 1 <= x["number"] <= n and all(isinstance(x.get(k), str) and x[k].strip() for k in ("why", "weak")) for x in p)
            return [] if good and len({x["number"] for x in p}) == 3 else [f'picks must be three different {{"number" from 1 to {n}, "why" and "weak" in words}}']
        for chair in prompts.CHAIRS:
            p = self._ask(self.reader, f"5-pick-{chair}", prompts.pick(chair, u, xs), ok)["picks"]
            first.append(p[0]["number"])
            for points, x in zip((3, 2, 1), p):
                votes[x["number"]] = votes.get(x["number"], 0) + points
                seen.setdefault(x["number"], []).append(x)
        order, got = sorted(votes, key=lambda k: (-votes[k], k)), []

        def take(ks, up_to):
            for k in ks:
                if len(got) < up_to and k not in got and xs[k - 1]["pile"] not in [xs[g - 1]["pile"] for g in got]:
                    got.append(k)
        take(order, 2)
        take([k for k in dict.fromkeys(first) if len(seen[k]) < len(first)], 3)
        take(order + [k for k in range(1, n + 1)], 3)
        return [{**xs[k - 1], "why": [x["why"] for x in seen.get(k, [])], "weak": [x["weak"] for x in seen.get(k, [])]} for k in got]

    def read(self, tag: str, script: dict, u: dict) -> dict:
        """A stranger meets the film once; a second question, without the film, asks whether what he said is what the owner wants said."""
        need = lambda a: [f"{k} is missing" for k in ("about", "sells", "today", "best", "flat", "unclear", "insulting", "swap", "send") if k not in a] or \
            [f"{k} must be a list" for k in ("flat", "unclear", "insulting", "swap") if not isinstance(a[k], list)]
        r = self._ask(self.reader, f"{tag}-read", prompts.read(script), need)
        n = len(u["must_get"])
        g = self._ask(self.reader, f"{tag}-got", prompts.got(u["must_get"], r), lambda a: [] if isinstance(a.get("agree"), list) and len(a["agree"]) == n and all(isinstance(x, bool) for x in a["agree"]) else [f"agree must be {n} times true or false"])
        return {**r, "missed": [m for m, ok in zip(u["must_get"], g["agree"]) if not ok]}

    def problems(self, script: dict, r: dict) -> list[str]:
        words, name = [checks.text(x) for _, x in checks.each(script)], checks.tokens(self.s["name"])
        out = checks.script(script, self.s)[1] + [f"after the film a stranger could not say: {m} He said: {r['about']}" for m in r["missed"]]
        out += [f"a stranger did not get: {x}" for x in r["unclear"]] + [f"a stranger would not miss: {x!r}" for x in r["flat"] if checks.tokens(str(x)) != name]
        out += [f"a stranger found it belittling: {x!r}" for x in r["insulting"]]
        if not r["best"]:
            out.append("a stranger remembers no line and no moment")
        if len(r["swap"]) > 1:
            out.append(f"other companies could use it as it is: {', '.join(str(x) for x in r['swap'][:4])}. Put in what only this one has")
        if str(r["send"]).lower().startswith("no"):
            out.append("a stranger would not send it to a friend")
        return out if words else out + ["there are no words"]

    def lines(self, tag: str, script: dict) -> tuple[dict, list[str]]:
        """Ten versions of the turn's spoken line and of the last spoken line; a stranger chooses blind, with the first version among them."""
        s, swaps = json.loads(json.dumps(script)), []
        said = [(b, x) for b, x in checks.each(s) if x.get("say") and checks.tokens(x["say"]) != checks.tokens(self.s["name"])]
        for what, found in (("the moment it turns", next((x for b, x in said if b.get("turn")), None)), ("the last thing that is said", said[-1][1] if said else None)):
            if not found or any(found is x for _, x in swaps):
                continue
            old, key = found["say"], tag + ("-turn" if "turns" in what else "-last")
            ten = self._ask(self.brain, key + "-ten", prompts.ten(s, old, what, self.s), lambda a: [] if isinstance(a.get("lines"), list) and len(a["lines"]) >= 6 and all(isinstance(x, str) and x.strip() for x in a["lines"]) else ["lines must be ten texts"])["lines"]

            def fits(x):
                found["say"] = x
                bad = checks.script(s, self.s)[0]
                found["say"] = old
                return not bad
            options = sorted({old, *(x.strip() for x in ten if fits(x.strip()))}, key=lambda x: digest([key, x]))
            if len(options) > 1:
                a = self._ask(self.reader, key, prompts.choose(s, found, options), lambda a: [] if isinstance(a.get("best"), int) and 1 <= a["best"] <= len(options) and isinstance(a.get("any_company"), list) else [f"best must be a number from 1 to {len(options)}, any_company a list"])
                if a["best"] not in a["any_company"]:
                    found["say"] = options[a["best"] - 1]
            swaps.append((old, found))
        return s, [f"{old!r} became {x['say']!r}" for old, x in swaps if x["say"] != old]

    def one(self, u: dict, x: dict, tag: str) -> dict:
        faults = lambda a: checks.script(a, self.s)[0]
        s = self._ask(self.brain, tag, prompts.write(u, x, self.s, self.length, self.look), faults)
        r = first = self.read(tag, s, u)
        bad, mended = self.problems(s, r), False
        if bad:
            s2 = self._ask(self.brain, tag + "-2", prompts.mend(s, bad), faults)
            r2 = self.read(tag + "-2", s2, u)
            if len(r2["missed"]) < len(r["missed"]) or len(r2["missed"]) == len(r["missed"]) and \
                    self._ask(self.reader, tag + "-better", prompts.better(s2, s), lambda a: [] if a.get("better") in ("ONE", "TWO", "same") else ["better must be ONE, TWO or same"])["better"] == "ONE":
                s, r, mended = s2, r2, True                                 # a tie keeps the first: rewriting tends to flatten
        s, swaps = self.lines(tag, s)
        if swaps:
            r = self.read(tag + "-final", s, u)
        return {"idea": x, "script": s, "read": r, "first_read": first, "notes": self.problems(s, r), "mended": mended, "lines": swaps}

    def run(self) -> list[dict]:
        u = self.understand()
        xs = self.ideas(u)
        best = self.three(u, xs)
        out = [self.one(u, x, t) for x, t in zip(best, tags(best))]
        for i, o in enumerate(out, 1):
            publish(os.path.join(self.folder, f"script-{i}.json"), json.dumps(o["script"], ensure_ascii=False, indent=1) + "\n")
            publish(os.path.join(self.folder, f"brief-{i}.json"), json.dumps(checks.to_brief(o["script"]), ensure_ascii=False, indent=1) + "\n")
        publish(os.path.join(self.folder, "page.html"), page(u, out, [x for x in xs if x["name"] not in [o["idea"]["name"] for o in out]]))
        return out


def page(u: dict, scripts: list[dict], rest: list[dict]) -> str:
    """The three scripts on one phone page: words large, pictures small, what the stranger said, and the other ideas in a sentence each."""
    e = lambda v: html.escape(str(v), quote=True)
    cards = []
    for i, o in enumerate(scripts, 1):
        s, beats = o["script"], []
        many = {x["by"] for _, x in checks.each(s) if x.get("say")} - {"narrator"}
        who = lambda x: f'<span class="b">{e(x["by"])}</span> ' if many and x.get("say") else ""
        for b in s["beats"]:
            words = "".join(f'<p class="{"w" if x.get("say") else "t"}">{who(x)}{e(checks.text(x))}</p>' for x in b.get("lines") or [])
            beats.append(f'<li{" class=turn" if b.get("turn") else ""}><p class="p">{e(b["picture"])}</p>{words}</li>')
        missed = "".join(f'<p class="r">Not clear to the stranger: {e(m)}</p>' for m in o["read"]["missed"])
        cards.append(f'<section><h2>{i}. {e(s["title"])}</h2><p class="idea">{e(o["idea"]["idea"])}</p><ol>{"".join(beats)}</ol>'
                     f'<p class="r">A stranger said it is about: “{e(o["read"]["about"])}”</p>{missed}<p class="r">{s["length_s"]:g} seconds · code {v45.code(checks.to_brief(s))}</p></section>')
    others = "".join(f"<li>{e(x['idea'])}</li>" for x in rest)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Three scripts</title><style>
:root{{color-scheme:light dark;--i:#1b1d20;--d:#62676f;--p:#faf8f4;--l:#ddd6ca;--h:#a8480f}}@media(prefers-color-scheme:dark){{:root{{--i:#f1ede6;--d:#a49d92;--p:#16140f;--l:#39342a;--h:#ffb070}}}}
body{{margin:0;background:var(--p);color:var(--i);font:17px/1.45 system-ui,sans-serif}}main{{max-width:40rem;margin:auto;padding:1.25rem}}h1{{font-size:1.35rem}}h2{{font-size:1.5rem;margin:0}}
section{{border-top:3px solid var(--i);padding:1rem 0 2rem}}ol{{list-style:none;margin:1rem 0;padding:0}}ol li{{padding:.6rem 0 .6rem .9rem;border-left:2px solid var(--l)}}ol li.turn{{border-color:var(--h)}}
p{{margin:.2rem 0}}.w{{font-size:1.25rem;font-weight:650}}.t{{font-weight:650;color:var(--h)}}.p,.r,.idea,ul{{color:var(--d)}}.r{{font-size:.92rem}}.b{{font-size:.92rem;font-weight:400;color:var(--d)}}</style></head><body><main>
<h1>{e(u["said_back"])}</h1><p class="r">Dark: spoken. Coloured: written on the screen. Say a number, or what is wrong.</p>{"".join(cards)}
<h2>Other ideas</h2><p class="r">Not written yet. Name one and it will be.</p><ul>{others}</ul></main></body></html>
"""
