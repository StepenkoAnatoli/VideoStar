"""The brief: what the film is for, and the story, before anything is drawn.

A brief names its intent (a joke, a request, a vision, an explanation or a story), who it is for,
the one feeling and the one thought the viewer should leave with, and the beats that get there.
validate() finds what made this studio's earlier films dull or wrong: no change from beat to beat,
nobody in the film, a slow first second, words that are orders in a film meant to show a vision,
and more words than can be read. It cannot tell whether the story is good. The owner can: the
storyboard page is for them, and their yes is recorded against the exact brief they saw. Any later
change to the brief needs a new yes (approved()).
"""
from __future__ import annotations
import html, json, os, re, time
from .files import digest, load, publish, seconds

INTENTS = {"joke": "It should be funny.", "request": "It asks someone to do something.",
           "vision": "It shows what could be, and orders nobody.", "explain": "It makes something clear.",
           "story": "It tells what happened to someone."}
TEXT = ("title", "audience", "feeling", "takeaway")
BEAT_TEXT = ("id", "picture", "change", "feeling")
HOOK_S = 2.0          # something must have happened by then
READ_WPS = 3.0        # words a second a viewer can read while also watching
MAX_SAME = 2          # beats in a row with one feeling
# First words that turn a line into an order. "Imagine" and "look" invite, so they are not here.
ORDERS = {"build", "buy", "click", "do", "follow", "get", "give", "have", "join", "let", "make", "put", "send", "start",
          "stop", "take", "train", "use", "vote"}


def _sentences(words: str) -> list[list[str]]:
    return [re.findall(r"[^\W_]+(?:['’][^\W_]+)?", s.lower()) for s in re.split(r"[.!?…:;\n]+", words)]


def orders(words: str) -> list[str]:
    """The sentences that give an order: they start with an order word, or do so after a name and
    a comma ("Elon, buy it")."""
    out = []
    for raw in re.split(r"(?<=[.!?…:;\n])", words):
        if raw.strip().endswith("?"):
            continue
        tail = raw.split(",", 1)[1] if re.match(r"\s*\S+(?:\s\S+)?,", raw) else ""
        for part in (raw, tail):
            w = _sentences(part)[0]
            if w and w[0] in ORDERS:
                out.append(raw.strip())
                break
    return out


def validate(brief: dict) -> list[str]:
    errs = []
    if not isinstance(brief, dict):
        return ["a brief is an object"]
    for k in TEXT:
        if not isinstance(brief.get(k), str) or not brief[k].strip():
            errs.append(f"{k} is required")
    intent = brief.get("intent")
    if intent not in INTENTS:
        errs.append(f"intent must be one of {', '.join(INTENTS)}")
    length = brief.get("length_s")
    if not seconds(length) or not length:
        errs.append("length_s must be a positive number of seconds")
        length = None
    also = brief.get("also", [])
    if not isinstance(also, list) or not all(isinstance(x, str) and x.strip() for x in also):
        errs.append("also must be a list of texts: whatever else the film shows or says, such as a name at the end")
    elif intent not in ("request", "joke"):
        errs += [f"also: {orders(x)[0]!r} is an order, but the intent is {intent}" for x in also if orders(x)]
    beats = brief.get("beats")
    if not isinstance(beats, list) or len(beats) < 3 or not all(isinstance(b, dict) for b in beats):
        return errs + ["beats must be a list of at least three: a start, a turn and an end"]
    ids, total = set(), 0.0
    for i, b in enumerate(beats, 1):
        name = b["id"] if isinstance(b.get("id"), str) and b["id"].strip() else f"beat {i}"
        for k in BEAT_TEXT:
            if not isinstance(b.get(k), str) or not b[k].strip():
                errs.append(f"{name}: {k} is required")
        if name in ids:
            errs.append(f"{name}: used twice")
        ids.add(name)
        words = b.get("words", "")
        if not isinstance(words, str):
            errs.append(f"{name}: words must be text")
            words = ""
        s = b.get("seconds")
        if not seconds(s) or not s:
            errs.append(f"{name}: seconds must be a positive number")
            continue
        total += s
        n = sum(len(x) for x in _sentences(words))
        if n > READ_WPS * s:
            errs.append(f"{name}: {n} words in {s:g} s; at most {int(READ_WPS * s)} can be read")
        if intent not in ("request", "joke") and orders(words):
            errs.append(f"{name}: {orders(words)[0]!r} is an order, but the intent is {intent}: show it instead of asking for it")
    if length and total and abs(total - length) > max(0.5, 0.05 * length):
        errs.append(f"the beats last {total:g} s; length_s is {length:g}")
    h = beats[0].get("hook_s")
    if not seconds(h) or h > HOOK_S:
        errs.append(f"{beats[0].get('id', 'beat 1')}: hook_s, when something first happens, must be {HOOK_S:g} s or less")
    if not any(isinstance(b.get("who"), str) and b["who"].strip() for b in beats) and not brief.get("no_people_because"):
        errs.append("nobody is in the film: name a person in some beat's who, or say no_people_because")
    run = 1
    for a, b in zip(beats, beats[1:]):
        same = isinstance(a.get("feeling"), str) and isinstance(b.get("feeling"), str) and \
            a["feeling"].strip().lower() == b["feeling"].strip().lower()
        run = run + 1 if same else 1
        if run == MAX_SAME + 1:
            errs.append(f"{b.get('id')}: a third beat in a row that feels {b['feeling']!r}: something has to change")
    return errs


def approval_path(path: str) -> str:
    return os.path.splitext(path)[0] + ".approval.json"


def code(brief: dict) -> str:
    """The storyboard's own code, printed on its page: it changes with the brief."""
    return digest(brief)[:12]


def approve(path: str, by: str, words: str, shown: str) -> dict:
    """Record the owner's yes, in their words, for the storyboard whose code (shown) was on the page
    they saw. If the brief has changed since, it is refused. Run this only after they gave it:
    nothing here can tell who typed the command."""
    brief = load(path)
    errs = validate(brief)
    if errs:
        raise ValueError("brief: " + "; ".join(errs))
    if not by.strip() or not words.strip():
        raise ValueError("an approval needs who gave it and what they said")
    if shown.strip() != code(brief):
        raise ValueError(f"the brief is no longer the storyboard {shown.strip()!r} they saw: show them {code(brief)}")
    rec = {"brief_sha256": digest(brief), "by": by.strip(), "words": words.strip(),
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    publish(approval_path(path), json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    return rec


def approved(path: str) -> str | None:
    """Why the brief has no valid approval, or None if it has one."""
    if not os.path.isfile(approval_path(path)):
        return "nobody has approved this storyboard"
    if load(approval_path(path)).get("brief_sha256") != digest(load(path)):
        return "the brief changed after it was approved: show the new storyboard"
    return None


def board(brief: dict) -> str:
    """The storyboard as one page that needs no network, for the owner to say yes or no to."""
    e = lambda v: html.escape(str(v), quote=True)
    lines = lambda v: "<br>".join(e(x.strip()) for x in str(v).splitlines() if x.strip())      # each may be shown or said alone
    t, cards = 0.0, []
    also = "".join(f'<p class="words">{lines(x)}</p>' for x in brief.get("also") or [])
    also = f"<h2>Also shown or said</h2>{also}" if also else ""
    for i, b in enumerate(brief["beats"], 1):
        who = f'<p class="who">{e(b["who"])}</p>' if b.get("who") else ""
        words = f'<p class="words">{lines(b["words"])}</p>' if b.get("words") else '<p class="words none">No words</p>'
        cards.append(f'<li><p class="time">{i} · {t:g}–{t + b["seconds"]:g} s · {e(b["feeling"])}</p><p class="pic">{e(b["picture"])}</p>'
                     f'{who}{words}<p class="turn">What changes: {e(b["change"])}</p></li>')
        t = round(t + b["seconds"], 3)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(brief["title"])}: storyboard</title><style>
:root{{color-scheme:light dark;--ink:#17202b;--dim:#566273;--line:#d5dbe3;--page:#f6f8fb;--hot:#b3400f}}
@media(prefers-color-scheme:dark){{:root{{--ink:#eaf0f7;--dim:#9dabbd;--line:#2d3947;--page:#10161e;--hot:#ffa36f}}}}
body{{margin:0;background:var(--page);color:var(--ink);font:17px/1.5 system-ui,sans-serif}}main{{max-width:70rem;margin:auto;padding:2rem 1rem}}
h1{{font-size:2rem;line-height:1.15;margin:0 0 .5rem}}dl{{display:grid;grid-template-columns:max-content 1fr;gap:.25rem 1rem;margin:1rem 0 2rem}}dt{{color:var(--dim)}}dd{{margin:0}}
ol{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(17rem,1fr));gap:0 2rem}}li{{border-top:3px solid var(--ink);padding:.75rem 0 1.5rem}}
p{{margin:.35rem 0}}.time,.turn,.who{{color:var(--dim);font-size:.9rem}}.words{{font-weight:700;font-size:1.2rem;color:var(--hot)}}.none{{color:var(--dim);font-weight:400}}
</style></head><body><main><h1>{e(brief["title"])}</h1><p>{e(INTENTS[brief["intent"]])}</p>
<dl><dt>For</dt><dd>{e(brief["audience"])}</dd><dt>They feel</dt><dd>{e(brief["feeling"])}</dd><dt>They leave thinking</dt><dd>{e(brief["takeaway"])}</dd><dt>Length</dt><dd>{t:g} s</dd><dt>Storyboard</dt><dd>{code(brief)}</dd></dl>
<ol>{"".join(cards)}</ol>{also}</main></body></html>
"""
