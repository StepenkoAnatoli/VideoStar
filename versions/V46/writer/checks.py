"""What code can say about a script. Few faults on purpose: a fault stops a script, so it must be a real mistake
(not about the subject, unreadable, untrue, a line the owner already refused). Everything that is a matter of
taste is a note, and the writer may answer a note with "yes, on purpose". Whether a script is good is for the
reader who knows nothing, and for the owner."""
from __future__ import annotations
import re
from director import brief as v45

KINDS = {
    "contrast": "the same moment twice, before and after, or for two people",
    "made visible": "a feeling nobody can see becomes a thing in the room",
    "conversation": "the whole film is a short talk; who is talking is the surprise",
    "rehearsal": "something is tried before it is real",
    "many of one": "one person, thing or place shown many times at once",
    "one object": "follow one small thing from hand to hand",
    "one night": "a single short stretch of time, told straight",
    "wrong hero": "what looked like the point turns out to be the problem",
    "joke": "a truth made bigger until it is funny",
    "almost silent": "the pictures tell it; five words or fewer",
    "years": "one place, a long time",
}
# Notes only, never faults: a banned word comes back as its cousin. The second row is from our own refused or flat films.
STOCK = ("all in one", "all-in-one", "take control", "next level", "game changer", "game-changer", "seamless", "effortless", "streamline",
         "empower", "unlock", "supercharge", "revolution", "the future of", "simplify", "one place", "work smarter", "peace of mind", "like never before", "powered by",
         "imagine", "it all", "what matters", "make the call", "having help", "for the people who", "for the one who")
FRAMES = ("we're building", "being built", "in training", "still learning", "learning to", "in the making", "coming", "soon")
ABSOLUTE = ("it all", "everything", "always", "never", "anything")
DOES = ("helps", "manages", "answers", "runs", "keeps", "does", "handles", "knows", "remembers", "can", "gives", "makes", "takes", "saves", "plans", "tells", "lets")
SMALL = set("a an and are as at be but by can could do does for from had has have he her his how i if in into is it its me my no not of on or our out she so that the "
            "their them then there they this to up us was we what when where who will with you your yours he's it's that's you're isn't don't".split())


def tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)?", text.lower().replace("’", "'"))


def content(text: str) -> set[str]:
    """The words that carry meaning, cut to a rough stem so that "manages" meets "manage"."""
    return {re.sub(r"(ing|ed|es|s|e)$", "", w) for w in tokens(text) if w not in SMALL and len(w) > 2}


def each(script: dict) -> list[tuple[dict, dict]]:
    """Every line with its beat. A line is {"say": text, "by": who} or {"show": text, "as": title, label or in picture}."""
    return [(b, x) for b in script.get("beats") or [] for x in b.get("lines") or []]


def text(x: dict) -> str:
    return str(x.get("say") or x.get("show") or "").strip()


def to_brief(script: dict) -> dict:
    """The V45 brief of a script: the words of a beat are its lines, a line that is both said and shown counted once.
    V45 refuses orders in a film that shows a vision; a customer in the story may give one, so his is written as what he says."""
    def words(b: dict) -> str:
        ls = b.get("lines") or []
        by = {(text(x), x["by"]) for x in ls if x.get("say") and x["by"] != "narrator" and v45.orders(text(x))} if script.get("intent") not in ("request", "joke") else set()
        told = lambda t, who: f"{who} says “" + re.sub(r"[.!?…:;]*\s*\n\s*|[.!?…:;]+(?=\s)", lambda m: ", " if "\n" in m[0] else ",", t) + "”"      # one sentence, that starts with him
        aloud, seen, out = {text(x) for x in ls if x.get("say")}, set(), []
        for x in ls:
            t = text(x)
            if not t or not x.get("say") and (t in aloud or t in seen):
                continue
            seen.add(t)
            out.append(told(t, x["by"]) if x.get("say") and (t, x["by"]) in by else t)
        return "\n".join(out)
    out = {k: v for k, v in script.items() if k != "beats"}
    out["beats"] = [{**{k: v for k, v in b.items() if k != "lines"}, "words": words(b)} for b in script["beats"]]
    return out


def shape(s) -> list[str]:
    if not isinstance(s, dict) or not isinstance(s.get("beats"), list) or not s["beats"] or not all(isinstance(b, dict) for b in s["beats"]):
        return ["a script is an object with a list of beats"]
    errs = []
    for i, b in enumerate(s["beats"], 1):
        ls = b.get("lines", [])
        if not isinstance(ls, list) or not all(isinstance(x, dict) and (isinstance(x.get("say"), str) and x["say"].strip() and isinstance(x.get("by"), str)
                                                                         or isinstance(x.get("show"), str) and x["show"].strip() and x.get("as") in ("title", "label", "in picture")) for x in ls):
            errs.append(f'{b.get("id") or f"beat {i}"}: lines are {{"say", "by"}} or {{"show", "as": "title", "label" or "in picture"}}')
    return errs


def alike(a: str, b: str) -> float:
    x, y = content(a), content(b)
    return len(x & y) / min(len(x), len(y)) if x and y else 0.0


def has(text: str, phrases) -> list[str]:
    t = " " + " ".join(tokens(text)) + " "
    return [p for p in phrases if f" {' '.join(tokens(p))} " in t or (p.endswith(" ") and f" {p}" in t)]


def understood(u: dict) -> list[str]:
    errs = [f"{k} must be one plain sentence" for k in ("said_back", "what", "who", "better", "why_care") if not isinstance(u.get(k), str) or not u[k].strip()]
    if isinstance(u.get("said_back"), str) and len(tokens(u["said_back"])) > 35:
        errs.append("said_back is longer than 35 words: say it as you would to a friend")
    m = u.get("must_get")
    if not isinstance(m, list) or not 2 <= len(m) <= 4 or not all(isinstance(x, str) and x.strip() for x in m):
        errs.append("must_get is two to four plain statements a stranger must be able to make after the film")
    if u.get("not_about") is not None and (not isinstance(u["not_about"], list) or not all(isinstance(x, str) for x in u["not_about"])):
        errs.append("not_about is a list of subjects, in words")
    if u.get("question") is not None and (not isinstance(u["question"], str) or u["question"].count("?") != 1):
        errs.append("question is one question for the owner, or null")
    return errs


def truths(t: dict) -> list[str]:
    ts = t.get("truths")
    if not isinstance(ts, list) or not all(isinstance(x, dict) and isinstance(x.get("moment"), str) and isinstance(x.get("feels"), str) for x in ts):
        return ['truths must be a list of {"moment", "feels"}']
    errs = [f"only {len(ts)} moments: at least 8"] if len(ts) < 8 else []
    for i, a in enumerate(ts):
        if len(tokens(a["moment"])) < 7:
            errs.append(f"moment {i + 1} is a topic, not a moment: say when, where and with what in the hand")
        errs += [f"moments {i + 1} and {j + 1} are the same" for j in range(i + 1, len(ts)) if alike(a["moment"], ts[j]["moment"]) > 0.7]
    return errs


def idea(x: dict, others: list[dict]) -> list[str]:
    """One idea, asked for alone. others: the ideas already there."""
    errs = [f"{k} is required" for k in ("name", "idea", "device", "first_picture", "turn", "product_does") if not isinstance(x.get(k), str) or not x[k].strip()]
    if errs:
        return errs
    if x.get("without_it") is not False:
        errs.append("without_it must be false: if the story works without the product, the product is a logo stuck on the end")
    for o in others:
        if alike(x["first_picture"], o["first_picture"]) > 0.6:
            errs.append(f"it opens on nearly the same picture as {o['name']}: {o['first_picture']}")
        if alike(x["device"], o["device"]) > 0.75:
            errs.append(f"it is built on the same thing as {o['name']}: {o['device']}")
    return errs


def claims(s: dict, subject: dict) -> list[str]:
    """Sentences that say the product already does what it does not do yet. The frame has to be in the sentence itself,
    not somewhere in the film: "Imagine help. X manages it all." is still a claim."""
    if not subject.get("not_yet"):
        return []
    name, frames, errs = tokens(subject["name"]), tuple(subject.get("frames") or FRAMES), []
    for _, x in each(s):
        for part in re.split(r"(?<=[.!?])\s+|\n", text(x)):
            w = tokens(part)
            if not w or has(part, frames) or any(alike(part, t) >= 0.99 and w == tokens(t) for t in subject.get("today", [])):
                continue
            at = next((i for i in range(len(w)) if w[i:i + len(name)] == name), None)
            after = w[at + len(name):] if at is not None else w
            if after and after[0] in DOES and (at is not None or w[0] not in ("can", "does")):
                errs.append(f"{part!r} says {subject['name']} does this today; it does not ({subject['not_yet'][0]})")
            elif at is not None and has(part, ABSOLUTE):
                errs.append(f"{part!r} promises too much: {', '.join(has(part, ABSOLUTE))}")
    if not has(" / ".join(text(x) for _, x in each(s)), frames):
        errs.append(f"nothing says that {subject['name']} is still to come: use one of {', '.join(frames)}")
    return errs


N = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
PRICE = rf"[$€£](?:{N}|\.\d+)"
SCALE = r"(?:k|K|m|M|bn|B)"
CLOCK = r"\d{1,2}(?:[:.]\d\d)?(?:am|pm|AM|PM)"
MONTH = r"(?i:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|mon|tue|wed|thu|fri|sat|sun)"
# How a number may stand in a spoken line: each of these can be read in one way only. Whatever else has a digit in it is to be written in words.
CLEAR = re.compile("|".join(rf"(?:{x})" for x in (
    r"[-−]?(?:(?:\d{1,3}(?:,\d{3})+|\d{1,6})(?:\.\d+)?|\.\d+)(?:%|¢|\+|°[CF]?)?",     # 5, 1,000, .5, 20%, 2,000+
    r"\d+(?:st|nd|rd|th)", r"\d{1,2}:\d\d", CLOCK, r"\d{1,2}[:.]\d\d[ap]\.m", r"\d{1,2}[ap]\.m",
    rf"[A-Z]{{0,3}}{PRICE}{SCALE}?\+?(?:/(?:month|mo|year|yr|week|day|hour|hr|night|person|kg|lb))?",
    rf"{N}(?!(?:[sSxXkKMB]|bn)$)[A-Za-zµ]{{1,3}}", "[248]K",                              # 50ml, 5G, 100m; but 30s is years or seconds, and 5k thousands or a run
    r"1[1-9]\d0s|2000s|['’][2-9]0s", r"24/7", r"#\d+", r"(?!No\d)[A-Za-z]+-?\d+[A-Za-z]*",      # A4, F-16, BREAD15
    rf"(?:{N}|\d+(?:st|nd|rd|th)|{PRICE}{SCALE}?)(?:-(?!{MONTH}\b)[A-Za-z][a-z]*)+(?:-\d+)?")))       # 4-star, 2-for-1, $20-a-month


def phone(parts: list[str], before: str) -> bool:
    """Whether numbers with dashes between them are a telephone number for certain. before: what stands before them in the line."""
    size = [len(p) for p in parts]
    if before[-1:] in tuple("$€£") or sum(size) < 7 or len(parts) > 2 and max(size) == 4 and sorted(size)[-2] < 3:       # a price, or a day
        return False
    called = re.search(r"\b(?:call|phone|ring|text|tel|dial|whatsapp|number)\b(?:\W+(?:us|me|now|today|on|at|free|is))*\W*$|\(\d{3,4}\)\s*$|\d[-–—]\d{4,},?\s+(?:(?:or|and)\s+)?$", before, re.I)
    return len(parts) > 2 or parts[0][0] == "0" or bool(called)


# What a script counts by the hundred. A list, for any other word may go on after a telephone number: 555-1234 rings, saves, evenings.
THINGS = "|".join("""people men women children kids guests customers clients visitors users members fans students workers families followers subscribers readers viewers players runners patients
    dollars euros pounds cents pence shekels points percent km miles metres meters feet steps kg kilos grams tons tonnes litres liters calories units orders tickets seats rooms homes houses flats shops stores
    boxes bags bottles cups cans jars loaves meals plates pieces parts items products books pages copies photos pictures videos films songs words letters emails messages reviews trees plants flowers cars bikes
    parcels packages stitches seeds beads pixels stars""".split())


def _counts(parts: list[str], before: str, after: str) -> bool:
    """Whether two numbers with a dash between them are said to be so many of something: 5000-12001 people. at 555-1234 lines
    are open, and 12-2026 orders, may be something else."""
    a, b = parts[0], parts[-1]
    if len(parts) != 2 or "0" in (a[0], b[0]) or int(a) >= int(b) or int(a) < 13 and 1900 <= int(b) <= 2100:
        return False
    thing = re.match(rf" (?:{THINGS})\b", after)
    told = re.search(r"\b(?:at|on|via)\W*$", before, re.I) or re.search(r"[:?]\W*$", before) or (len(a), len(b)) == (3, 4) and not re.search(r"[A-Za-z] $", before)
    return bool(thing) and not told


def _clear(w: str, before: str, after: str) -> bool:
    if CLEAR.fullmatch(w):
        return True
    m = re.fullmatch(r"(.*?)((?:-[a-z]+)*)", w)
    parts = re.split("[-–—]", m[1])                         # a range, or 5-10-day
    if len(parts) < 2 or not all(parts):
        return False
    if all(p.isdigit() for p in parts):
        counts = not m[2] and _counts(parts, before, after)
        if phone(parts, before):
            return not m[2] and not counts                  # we call 5000-12000 people a day: the voice would say it as a telephone number
        a, b = parts[0], parts[-1]                          # 12-31 may be a day, and 555-1234 is a telephone number or none
        day = re.search(r"\b(?:ends?|until|till|by|on|since|before|after|starts?|date)\W*$", before, re.I)
        years = len(a) == len(b) == 4 and int(a) < int(b) <= 2100
        return len(parts) == 2 and not day and (max(len(a), len(b)) < 4 or years or a[-1] == b[-1] == "0" or counts)
    return len(parts) == 2 and any(re.fullmatch(p + "-" + q, "-".join(parts)) for p, q in (
        (rf"{N}%?", rf"{N}%?"), (rf"(?:\d{{1,2}}(?:[:.]\d\d)?|{CLOCK})", rf"(?:\d{{1,2}}:\d\d|{CLOCK})"), (r"\d{1,2}:\d\d", r"\d{1,2}"),
        (PRICE, rf"[$€£]?{N}"), (PRICE + SCALE, PRICE + SCALE), (r"\d+(?:st|nd|rd|th)", r"\d+(?:st|nd|rd|th)")))


NUMBERS = """(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|hundred|thousand|million|billion|half|noon|midday|midnight|%s)""" % MONTH[4:-1]


def doubtful(said: str) -> list[str]:
    """The numbers and signs in a spoken line that a voice, and code, can only guess at: 3/4 is a part, a day or a mark.
    They are to be written as they are said."""
    said = re.sub(rf"(?<!\S)([^\s—–-]*\d[^\s—–-]*)—(?!{NUMBERS}\b)(?=[^\W\d_])", r"\1 — ", said, flags=re.I)        # "until 9—nobody called", but 9—noon is a range
    said = re.sub(rf"(?<![^\s“‘\"(])(?!{NUMBERS}—)([^\W\d_]+(?:['’][^\W\d_]+)?)—(?=[$€£]?\d)", r"\1 — ", said, flags=re.I)
    out = [m[0].strip() for m in re.finditer(r"\b(?:No|Nos)\.? ?\d+|\bnos?\. ?\d+|(?<!\w)w/o?(?!\w)|[^\s\d]?[½¼¾⅓⅔]", said)]
    both = r"[ap]\.?m\.? [-–—] \d+(?:[:.]\d+)? ?[ap]\.?m\b"
    out += [m[0] for m in re.finditer(r"[^\s(]*\d[^\s]*(?: ?[ap]\.?m\.?)? [-–—] [^\s]?\d[\d.,:]*", said) if not re.search(both, said[m.start():], re.I)]       # 9 - 5, and "for $20 - 1 free drink"
    for m in re.finditer(r"\S*\d\S*", said):
        w, before = m[0], said[:m.start()]
        quoted = before.count('"') % 2 or before.count("“") > before.count("”") or w[:1] in tuple('"“')
        inner = (re.search(r"(?<!\w)‘(?!\d)(?:[^’]|’(?=\w))*$", before) or w[:1] == "‘" or w[:2] == "“‘") and not re.search(r"’(?!\w)", said[m.end():])      # an open ‘: a ’ inside a word closes nothing, and the last ’ closes it
        closed = inner and (re.search(r"[.,!?…;:]’|’[.,!?…;:]", w) or "’" in w and not said[m.end():].strip())      # else it is a 6’ ladder
        w = w.lstrip("([{\"“‘").rstrip(",;:!?)]}…*").rstrip(".").rstrip(",;:!?)]}…*")
        if quoted:
            w = w.rstrip('"”').rstrip(".,!?…")                         # else it is a 12" pizza
        if closed:
            w = w.rstrip("’").rstrip(".,!?…")
        w = re.sub(r"(?<=[1-9])(?:['’]s)$|[-–—]$", "", w)       # 2026's best, but the 80's
        years = re.fullmatch(r"[2-9]0s", w) and re.search(r"\b[Tt]he $", before) and re.match(r"[.,;!?]|$| (?:are|were|is|was|and|or|when|had|came|to)\b", said[m.start() + m[0].rfind("0s") + 2:])       # the 90s are back
        if re.match(r"[$€£].*[-–—]", w) and (big := re.match(r" (?:thousand|million|billion)\b", said[m.end():])):       # $2-$3 million
            out.append(w + big[0])
        if any(c.isdigit() for c in w) and not years and not _clear(w, before, said[m.end():] if m[0].endswith(w) else "") and not any(w in x or x in w for x in out):
            out.append(w)
    return list(dict.fromkeys(out))


def script(s: dict, subject: dict) -> tuple[list[str], list[str]]:
    """(faults, notes)."""
    faults = shape(s)
    if faults:
        return faults, []
    b, ls = to_brief(s), each(s)
    faults = v45.validate(b)
    turns = [i for i, x in enumerate(s["beats"]) if x.get("turn") is True]
    if len(turns) != 1 or turns[0] in (0, len(s["beats"]) - 1):
        faults.append('exactly one beat, not the first and not the last, must have "turn": true: the moment the film becomes something else')
    if not has(" / ".join(text(x) for _, x in ls), [subject["name"]]):
        faults.append(f"{subject['name']} is never named")
    faults += claims(s, subject)
    refused = subject.get("rejected") if isinstance(subject.get("rejected"), list) else []
    refused = [r for r in refused if isinstance(r, dict) and isinstance(r.get("line"), str)]       # what he said in other words is for the writer to read
    for _, x in ls:
        t = text(x)
        for r in refused:
            if tokens(t) == tokens(r["line"]) or (len(content(r["line"])) > 1 and alike(t, r["line"]) >= 0.99 and abs(len(tokens(t)) - len(tokens(r["line"]))) <= 2 * len(content(r["line"])) - 3):
                faults.append(f"{t!r} is a line the owner refused" + (f": {r['why']}" if r.get("why") else ""))
        for w in has(t, subject.get("avoid_words", [])):
            faults.append(f"{w!r} means nothing to {subject['for_whom']}")
        if x.get("say") and (d := doubtful(t)):
            faults.append(f"{t!r}: a voice can only guess how to read {', '.join(d)}: write it as it is said")
        if x.get("say") and len(content(t)) > 1 and any(alike(t, o["words"]) >= 0.99 for o in subject.get("owner_said", []) if len(content(o["words"])) > 1 and len(tokens(o["words"])) < 15):
            faults.append(f"{t!r} is the owner's own sentence read back to him: it may stand once under the name, never be spoken")
    notes = [f"{p!r} is a stock phrase: say a specific thing in its place" for _, x in ls for p in has(text(x), STOCK)]
    for beat in s["beats"]:
        said, shown = [text(x) for x in beat.get("lines") or [] if x.get("say")], [text(x) for x in beat.get("lines") or [] if x.get("show") and x["as"] == "title"]
        notes += [f"{beat.get('id')}: the title only repeats the voice ({t!r})" for t in shown if len(tokens(t)) > 1 and any(tokens(t) == tokens(q) for q in said)]
        notes += [f"{beat.get('id')}: {t!r} only names what the picture shows" for t in said if len(content(t)) > 1 and alike(t, str(beat.get("picture"))) > 0.75]
    kind = subject.get("kind_words", [])
    if kind and not has(" / ".join(text(x) for _, x in ls), kind):
        notes.append(f"nobody says what it is ({' or '.join(kind)})")
    spoken = " ".join(text(x) for _, x in ls)
    if not re.search(r"\d", spoken) and not [w for w in re.findall(r"(?<=[a-z,;:] )[A-Z][a-z]+", spoken) if w.lower() != subject["name"].lower()]:
        notes.append("no number, time or name in any line: nothing specific")
    n = sum(len(tokens(text(x))) for _, x in ls if x.get("say"))
    if v45.seconds(s.get("length_s")) and n > 2.0 * s["length_s"]:
        notes.append(f"{n} spoken words in {s['length_s']:g} s leaves the pictures no room")
    return faults, list(dict.fromkeys(notes))
