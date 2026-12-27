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
        by = {text(x): x["by"] for x in ls if x.get("say") and x["by"] != "narrator" and v45.orders(text(x))} if script.get("intent") not in ("request", "joke") else {}
        told = lambda t: f"{by[t]} says “" + re.sub(r"[.!?…:;]*\s*\n\s*|[.!?…:;]+(?=\s)", lambda m: ", " if "\n" in m[0] else ",", t) + "”"      # one sentence, that starts with him
        return "\n".join(dict.fromkeys(told(t) if t in by else t for t in map(text, ls) if t))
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


DOUBTFUL = [re.compile(p, re.I) for p in (
    r"\d+(?:[.,]\d+)?(?:/\d+)+",                                        # 3/4: a part, a day, or a mark
    r"(?:\d+ ?)?[½¼¾⅓⅔]",
    r"\bno\.\s?\d+",                                                  # "No. 5 minutes later" and "the No. 5"
    r"[$€£]?\d[\d.,:]*%?(?: ?[ap]\.?m\b\.?)? [-–—] [$€£]?\d[\d.,:]*(?: ?[ap]\.?m\b)?",      # 9 - 5, and "for $20 - 1 free drink"
    r"\d{1,3}s\b",                                                     # 30s: seconds, years, or a size
    r"\d+ ?x(?: ?\d+|\b)",
    r"\bw/o?(?!\w)",
    r"[$€£]\d[\d.,]*[-–—][$€£]?\d[\d.,]*(?:(?:k|m|bn|b)\b| (?:thousand|million|billion)\b)")]         # $500-1k


def doubtful(said: str) -> list[str]:
    """The signs in a spoken line that a voice, and code, can only guess at. They are to be written as they are said."""
    out = []
    for p in DOUBTFUL:
        for m in p.finditer(said):
            before = said[:m.start()]
            if m[0] == "24/7" or before[-1:].isalnum() or before[-1:] in tuple("$€£") or re.search(r"\d[.,:]$", before):
                continue
            if re.fullmatch(r"[2-9]0s", m[0]) and re.search(r"(?:\b(?:the|early|mid|late|my|your|his|her|their|our)[ -]|['’])$", before, re.I):       # the 90s, in her 30s
                continue
            if re.fullmatch(r".*\d ?[ap]\.?m\.? [-–—] .*\d ?[ap]\.?m", m[0], re.I):       # 9am - 5pm
                continue
            out.append(m[0].strip())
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
