"""Voices, music and the mix. The narrator and the other voices are Kokoro's, free and on this machine; the music is
V45's score; the parts are mixed by V46's comic mixer, which keeps the silence before a hit silent."""
from __future__ import annotations
import difflib
import itertools
import os
import re
from typing import Callable
import numpy as np
from comic import mixdown, soundfx
from director import sound, voice
from videostar import mix as mastering
from writer import checks

SR = sound.SR
LUFS = -14.0
LOUD = .5                                           # an effect beside a voice
TAKES = ((1.0, True), (1.0, False), (1.08, True), (.93, False), (.88, True))       # pace, and whether the full stop is spoken: without it the last word is held less
CAST = {"narrator": ({"am_michael": .5, "bm_george": .5}, .88, -1), "man": ({"am_michael": 1}, .95, 0), "older man": ({"bm_george": 1}, .86, -1.5), "young man": ({"am_puck": 1}, 1.0, 0),
        "woman": ({"af_heart": 1}, 1.0, 0), "calm woman": ({"af_heart": .6, "bf_emma": .4}, .9, 0), "young woman": ({"af_bella": 1}, 1.02, 0)}


def role(b: dict, by: str) -> str:
    return b.get("voices", {}).get(by, "narrator")


def phonemes(text: str, says: dict, to_ipa) -> str | None:
    """The line in sounds, where a name in it is said the owner's way. says: {"Aidal": "ˈeɪdˌɑːl"}. None: nothing special in it."""
    names = [n for n in says if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text, re.I)]
    if not names:
        return None
    out = []
    for part in re.split("(" + "|".join(rf"(?<!\w){re.escape(n)}(?!\w)" for n in sorted(names, key=len, reverse=True)) + ")", text, flags=re.I):
        own = next((says[n] for n in names if n.lower() == part.lower()), None)
        out.append(own if own else " ".join(to_ipa(part).split()) if part.strip(" .,!?;:") else part.strip())
    return re.sub(r"\s+([.,!?;:])", r"\1", " ".join(x for x in out if x))


NUMBER = r"[$€£]?\d+(?:[.,:]\d+)*(?:%|(?:k|m|bn|b)(?![\w&'’])| ?[ap]\.?m\b|st|nd|rd|th)?"


PHONE = r"(?<![\w.,:$€£-])\d+(?:[-–—]\d+)+(?![\w-])"        # if checks.phone says so


def _dashes(m) -> str:
    """7-9pm is "7 to 9pm"; the dashes of a telephone number are not said, nor the one of 50-50."""
    parts = re.split("[-–—]", m[0])
    if parts[0] == parts[1] or parts == ["24", "7"] or all(p.isdigit() for p in parts) and checks.phone(parts, m.string[:m.start()]):
        return " ".join(parts)
    first, last = parts[0], parts[-1]
    return " ".join(parts) if len(parts) > 2 else f"{first} to " + (first[0] if first[0] in "$€£" and last[0].isdigit() and last[-1] != "%" else "") + last


def _signs(text: str) -> str:
    """The signs that mean another number when they are lost, in words: 5-10 is "5 to 10", and .5 is 0.5. Only what can
    mean one thing: a script with 3/4 or No. 5 in a spoken line is not taken (V46's checks.doubtful)."""
    text = re.sub(r"(?<=\d)/(month|mo|year|yr|week|day|hour|hr|night|person|kg|lb)\b", lambda m: (" an " if m[1][0] == "h" else " a ") + {"mo": "month", "yr": "year", "hr": "hour"}.get(m[1], m[1]), text)
    text = re.sub(r"(?<=\d) ?¢", " cents", re.sub(r"(?<![\w.])\.(?=\d)", "0.", text))
    text = re.sub(rf"(?<![\w.,:-]){NUMBER}(?:[-–—]{NUMBER})+(?!\w|[-–—]\d)", _dashes, text, flags=re.I)
    text = re.sub(r"(?<![\w.,:-])\d+(?:[.:]\d+)? ?[ap]\.?m\.? [-–—] \d+(?:[.:]\d+)? ?[ap]\.?m\b", lambda m: re.sub(" [-–—] ", " to ", m[0]), text, flags=re.I)
    text = re.sub(r"(?<=\d)/(?=\d)", " slash ", re.sub(r"\b24/7\b", "24 7", text))
    size = {"k": "thousand", "m": "million", "b": "billion", "bn": "billion"}
    return re.sub(r"([$€£]\d[\d.,]*)(k|m|bn|b)(?![\w&'’])", lambda m: f"{m[1]} {size[m[2].lower()]}", text, flags=re.I)


def aloud(text: str) -> str:
    """The line as the voice has to be given it: it reads $5 as "dollar five", 5-10 as "five dash ten" and 7:00
    as "seven zero zero". What stands on the screen is not touched."""
    def price(m):
        one, many, small = {"$": ("dollar", "dollars", "cents"), "€": ("euro", "euros", "cents"), "£": ("pound", "pounds", "pence")}[m[2]]
        a, n, big = m[1] or "", m[3], (m[4] or "").strip().lower()          # a 5 dollar cup, but 5 dollars
        whole, _, rest = n.partition(".")
        if big or len(rest) > 2:
            return f"{a}{n} {big + ' ' if big else ''}{one if a else many}"
        rest = int(rest.ljust(2, "0") or 0)
        unit = one if a or whole == "1" else many
        if not rest:
            return f"{a}{whole} {unit}"
        cents = f"{rest} {small[:-1] if rest == 1 and small == 'cents' else small}"
        if not whole.strip("0"):
            return f"{a}{cents}"
        return f"{a}{whole} {unit} {rest}" if rest > 9 and (a or small == "pence") else f"{a}{whole} {one if whole == '1' else many} and {cents}"
    def digits(m):                                      # a telephone number is said one digit after another
        parts = re.split("[-–—]", m[0])
        return ", ".join(" ".join(p) for p in parts) if len(m[0]) > 7 and checks.phone(parts, m.string[:m.start()]) else m[0]
    text = re.sub(r"\b(\d{1,2})\.(\d\d)(?= ?[ap]\.?m\b)", r"\1:\2", re.sub(PHONE, digits, text), flags=re.I)       # 7.30pm is no 7.3
    text = _signs(re.sub(r"#\s?(?=\d)", "number ", text))
    text = re.sub(r"((?<![a-z])an? )?(?<![a-z])([$€£])(\d+(?:,\d{3})*(?:\.\d+)?)(?!\w|\.\d)( (?:thousand|million|billion)\b)?", price, text, flags=re.I)
    text = re.sub(r"\b(\d{1,2}):00(?=\s?[ap]\.?m\b)", r"\1", text, flags=re.I)
    text = re.sub(r"\b(\d{1,2}):00\b(?!:)", r"\1 o'clock", text)
    text = re.sub(r"\b(\d{1,2}):0(\d)\b(?!:)", r"\1 oh \2", text)
    said = {str(n): w for w, n in reversed(SMALL.items())}
    text = re.sub(r"\b2000s\b", "two thousands", re.sub(r"\b(1\d)(\d0)s\b", lambda m: said[m[1]] + " " + {"00": "hundreds", "10": "tens"}.get(m[2], said.get(m[2], "")[:-1] + "ies"), text))
    text = re.sub(r"(?:(?<!\w)['’]|\b(the|early|mid|late)([ -]))([2-9]0)s\b", lambda m: (m[1] + m[2] if m[1] else "") + said[m[3]][:-1] + "ies", text, flags=re.I)
    return re.sub(r"\band/or\b", "and or", text, flags=re.I)


def speak(line: dict, b: dict, says: dict, names, tools, out: str) -> str:
    """Say one line into out (a wave file). A take that a recogniser does not understand is said again another way.
    Returns a note if no take was clear."""
    blend, pace, shift = CAST[role(b, line["by"])]
    say = aloud(line["say"])
    ipa, first, heard = phonemes(say, says, tools.to_ipa), None, ""
    for speed, stop in TAKES:
        text = ipa or say
        text = text if stop else text.rstrip(". ")
        x, rate = tools.speak(text, {"blend": blend, "speed": pace * speed, **({"phonemes": True, "say": text} if ipa else {})})
        x = voice.trim(np.asarray(x, float).reshape(-1))
        if not len(x) or np.abs(x).max() < 1e-4:
            raise ValueError(f"the voice made no sound for: {line['say']!r}")
        x = sound.resample(x, rate * 2 ** (shift / 12), SR)
        x = x / np.abs(x).max() * voice.PEAK
        got = tools.hear(alone(x))
        if first is None:
            first, heard = x, got
        if not misheard(line["say"], got, names, tools.to_ipa):
            sound.write(out, x)
            return ""
    sound.write(out, first)
    return f"not clear in {len(TAKES)} takes: I hear {heard.strip()!r}"


def alone(x: np.ndarray) -> np.ndarray:
    """A line as the recogniser wants it: 16 kHz, with a little silence round it."""
    return sound.resample(np.pad(x, (SR // 4, SR // 4)), SR, 16000)


SMALL = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
SMALL |= {w: 10 * n for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
LONG = {"can't": "cannot", "won't": "will not", "shan't": "shall not", "let's": "let us", **{w + "'s": w + " is" for w in "it that this what there here he she who where how when everything nothing nobody somebody anybody everybody someone anyone everyone one".split()}}
DECADES = {w[:-1] + "ies": w for w in SMALL if w.endswith("ty")} | {"tens": "ten"}
SMALL |= {w: n for n, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split(), 1)}
SMALL |= {w + "th": SMALL[w] for w in list(SMALL) if w.endswith("teen")} | {w[:-1] + "ieth": SMALL[w] for w in list(SMALL) if w.endswith("ty")}
FRACTIONS = {2: "half", 3: "third", 4: "quarter", 5: "fifth", 8: "eighth"}
ORDINALS = {w for w in SMALL if w.endswith(("th", "first", "second", "third"))}
BIG = {"thousand": 10 ** 3, "million": 10 ** 6, "billion": 10 ** 9}
WHOLE, PART = {"dollar", "dollars", "euro", "euros", "pound", "pounds"}, {"cent", "cents", "pence"}


def _whole(w: str) -> list[str]:
    """A short form as the words it stands for: a recogniser writes either. 's is "is" only after a word that owns nothing, and 'd is left: it is "had" or "would"."""
    if w in LONG:
        return LONG[w].split()
    if w.endswith("n't") and w != "ain't":
        return [w[:-3], "not"]
    for short, long in (("'re", "are"), ("'m", "am"), ("'ll", "will"), ("'ve", "have")):
        if w.endswith(short):
            return [w[:-len(short)], long]
    return [w]


PAUSE = "ʘ"          # a letter of no word in a film: it stands where a comma, a dash or a full stop was


def _split(text: str) -> list[str]:
    """The words, with every number written in digits standing alone: 9,000 is one, 3.50 and 7:30 are two with a point between, 3rd loses its letters, and 7pm and X200 are two."""
    text = re.sub(r"\s*\bo['’]clock\b", "", re.sub(r"\b(\d{1,2}) o['’]clock\b", r"\1:00", _signs(text), flags=re.I), flags=re.I)
    text = re.sub(r"\b(?:one|an?|1)[ -](?=half\b)", "", text, flags=re.I)
    text = re.sub(r"\b(hundred|thousand)s\b", r"\1 s", text, flags=re.I)              # the two thousands are the 2000s
    text = re.sub(r"\ba (?=(?:third|quarter)\b)", "one ", text, flags=re.I)
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", re.sub(r"\bper cent\b", "percent", re.sub(r"\bcan not\b", "cannot", text, flags=re.I), flags=re.I))
    t = re.sub(r"(?<![\w.,:)])[-−–](?=[$€£]?\d)", " minus ", t)
    t = re.sub(r"([$€£])(\d+(?:\.\d+)?(?: (?:thousand|million|billion)\b)?)", lambda m: f" {PAUSE} " + m[2] + {"$": " dollars ", "€": " euros ", "£": " pounds "}[m[1]], t, flags=re.I)
    t = re.sub(r"(?<=\d)[.:](?=\d)", lambda m: {".": " point ", ":": " colon "}[m[0]], re.sub(r"\b([ap])(?:\. ?|(?<=\d [ap]) )m\b\.?", r"\1m", t, flags=re.I))
    t = re.sub(r"(?<=\d)\s?%", " percent ", t)
    t = re.sub(r"[,;:.!?–—]+(?=\s|\d)|(?<=\s)-(?=\s)", f" {PAUSE} ", t)
    ordinals = {"hundredth": "hundred", "thousandth": "thousand", "millionth": "million", "billionth": "billion"}
    return [x for w in (ordinals.get(x, x) for w in voice.words(t) for x in _whole(w)) for x in ([DECADES[w], "s"] if w in DECADES else re.findall(r"[0-9]+|[^0-9]+", re.sub(r"^([0-9]+)(st|nd|rd|th)$", r"\1", w)) if re.search("[0-9]", w) else [w])]          # the nineties are the 90s, and X200 is X and 200


def _amount(ws: list[str], i: int, big: bool = True, gaps=()) -> tuple[str, int]:
    """The one number that starts at word i, in digits, and where it ends; "" when none starts there. In
    "three fifty" that is 3. gaps: the words with a pause before them: "forty, one" is not 41, but "two thousand, five hundred" is one."""
    at = lambda k: ws[k] if k < len(ws) else ""
    digit = lambda w: w[:1] in tuple("0123456789")
    if digit(at(i)) and not (big and at(i + 1) in {"hundred", *BIG}):
        return ws[i], i + 1
    if big and at(i) == "a" and at(i + 1) in {"hundred", *BIG}:
        i += 1
    total, part, room, start = 0, 0, 1000, i           # room: a number to be added now must be smaller than this
    while True:
        w = at(i) if i == start or i not in gaps or ws[i - 1] in BIG else ""
        k = i + 1 if w == "and" and i > start and ws[i - 1] in {"hundred", *BIG} and (at(i + 1) in SMALL or digit(at(i + 1))) else i
        v = None if not w else int(at(k)) if digit(at(k)) and (i == start or ws[k - 1] in {"and", "hundred", *BIG}) else SMALL.get(at(k))       # 1 million 500 thousand
        if v is not None and (v < room or i == start) and (v or i == start):
            part, room, i = part + v, 10 if v >= 20 and not digit(at(k)) else 0, k + 1
        elif big and w == "hundred" and part < 100:
            part, room, i = (part or 1) * 100, 100, i + 1
        elif big and w in BIG and (not total or total % (BIG[w] * 1000) == 0):
            total, part, room, i = total + (part or 1) * BIG[w], 0, 1000, i + 1
        else:
            return (str(total + part) if i > start else ""), i


def _decimals(ws: list[str]) -> list[str]:
    """Halves and quarters as decimals, for a recogniser writes either: "two and half" is 2.5, and "three quarters" 0.75."""
    out, i, one, three = [], 0, ("one", "1"), ("three", "3")
    number = lambda w: w[:1] in tuple("0123456789") or w in SMALL or w == "hundred" or w in BIG
    while i < len(ws):
        rest, n = ws[i:], 0
        if rest[0] == "half":
            n, part = 1, "5"
        elif rest[0] in one and rest[1:2] == ["quarter"] or rest[0] in three and rest[1:2] == ["quarters"]:
            n, part = 2, "25" if rest[0] in one else "75"
        if not n:
            out.append(ws[i])
            i += 1
            continue
        if len(out) > 1 and out[-1] == "and" and number(out[-2]):
            out[-1:] = ["point", part]
        else:
            out += ["0", "point", part]
        i += n
        if ws[i:i + 1] == ["a"] and ws[i + 1:i + 2] and ws[i + 1] in {*BIG, *WHOLE, *PART}:       # half a million, half a cent
            i += 1
    return out


def counted(text: str) -> list:
    """The words of a line, with each number (or numbers said in one breath) as the set of ways it can be written, so that
    three fifty, $3.50 and 3:50 are the same and $3 is not. A sign or a word for money or percent beside it is not
    compared. "<3 50" is said in parts, and "~350" written in one piece: three fifty may come back as 350, and three
    hundred fifty is only 350. "|" is a pause: "room 3, 50 people" is not 350 people, nor 3.50."""
    ws, gaps, out, i = [], set(), [], 0             # gaps: the words with a pause before them
    for w in _decimals(_split(text)):
        if w == PAUSE:
            gaps.add(len(ws))
        else:
            ws.append(w)
    at = lambda k: ws[k] if k < len(ws) else ""
    while i < len(ws):
        k = i + (ws[i] in ("minus", "negative"))
        if at(k) == "point" and k + 1 not in gaps and _amount(ws, k + 1, False, gaps)[0] and (not i or ws[i - 1] not in ("this", "that", "the", "one", "a", "some", "any", "no", "which", "what")):       # point five is 0.5, and "at this point five people" is five
            ws.insert(k, "0")
            gaps = {g + (g > k) for g in gaps}
        sign = "-" if ws[i] in ("minus", "negative") and _amount(ws, i + 1, True, gaps)[0] else ""         # it stays with its number: -5 is not 5
        n, k = _amount(ws, i + bool(sign), True, gaps)
        if not n:
            part = ws[i].replace("halves", "half").rstrip("s")
            out.append(frozenset({part}) if part in FRACTIONS.values() else ws[i])           # a half is an amount too
            i += 1
            continue
        said, part, times, pieces, first = [], set(), set(), [], i + bool(sign)        # part: a fraction or cents; times: minutes
        digits, zero = at(first)[0] in "0123456789", False
        while n:
            pause = len(said) > 0 and (first in gaps or at(first) in ORDINALS)
            said.append(n)
            pieces.append("|" * pause + "~" * (at(first)[0] in "0123456789") + n)
            i, ended = k, False                     # ended: a point or a unit says where one number ends
            if (dot := at(i)) in ("point", "colon") and i + 1 not in gaps and (at(i + 1) in ("oh", "o") or _amount(ws, i + 1, False, gaps)[0]):
                after, i = "", i + 1
                while (more := ("0", i + 1) if at(i) in ("oh", "o") else _amount(ws, i, False, gaps))[0] and i not in gaps:
                    after, i = after + more[0], more[1]
                said, ended = [*said, after], True
                (part if dot == "point" else times).add(len(said) - 1)
                if at(i) in BIG and len(after) < 4:
                    said, i = [*said[:-2], str(int(said[-2] + after) * BIG[at(i)] // 10 ** len(after))], i + 1
                    part.discard(len(said))
                if dot == "point" and at(i) in PART and len(said) > 1:         # 0.5 cents are 0.005
                    said, i = [*said[:-2], str(int(said[-2]) // 100), f"{int(said[-2]) % 100:02}" + after], i + 1
                i += at(i) in WHOLE
            elif at(i) in WHOLE:
                ended, i = True, i + 1
                j = i + (at(i) == "and")
                rest, k = _amount(ws, j, False, gaps)
                if rest and j not in gaps and (at(k) in PART or len(rest) == 2 and i == j and at(k) not in WHOLE and at(k) != "percent"):       # three pounds fifty
                    more, cents = divmod(int(rest), 100)
                    said, i = [*said[:-1], str(int(said[-1]) + more) if more else said[-1], f"{cents:02}"], k + (at(k) in PART)
                    part.add(len(said) - 1)
            elif at(i) in PART:
                said, ended, i = [*said[:-1], str(int(n) // 100), f"{int(n) % 100:02}"], True, i + 1         # 150 cents are 1.50
                part.add(len(said) - 1)
            if at(i) == "percent":
                ended, i = True, i + 1
            if ended:
                break
            if zero:                                    # seven oh five
                break
            zero = at(i) in ("oh", "o") and (at(i + 1) in SMALL or at(i + 1) in tuple("123456789"))
            n, k = _amount(ws, i + zero, not zero, gaps)
            n, first = "0" + n if zero else n, i
        if len(said) > 1 and said[-1] == "00" and len(said) - 1 in part | times:       # 7:00 is seven, and $3.00 is three
            said.pop()
        short = [x.rstrip("0") if j in part else x for j, x in enumerate(said)]       # 3.50 is 3.5 too
        cut = part | times or ({len(said) - 1} if len(said) > 1 and pieces[-1][0] != "|" else set())          # three fifty may be 3.50 or 3:50 too
        ways = {"".join((("." if j in at_ else " ") if j else "") + x for j, x in enumerate(xs) if x) for xs in (said, short) for at_ in ([cut] if part or times else [cut, ()])}
        ways |= ({"~" + said[0]} if digits and len(said) == 1 else set()) | ({"<" + " ".join(pieces)} if len(pieces) > 1 and not part and not times else set())
        if times and digits and len(said) == 2 and len(said[1]) == 2 and int(said[0]) < 25 and int(said[1]) < 60:       # 7:05 is written 705 too, and 3.50 never 350
            ways.add("~" + "".join(said))
        out.append(frozenset(x + sign for x in ways))
    return out


def _grouped(parts: list[str], whole: str) -> bool:
    """Whether the same digits were only written in longer pieces: 5 20 26 is 5 2026, and 0800 123 456 is 0800 123456.
    Beside other numbers, single digits are numbers of their own: 1 2 3 is not 12 3."""
    apart, parts = [p[0] == "|" for p in parts], [p.lstrip("|~") for p in parts]
    if whole[0] == "~":
        return "".join(parts) == whole[1:] and not any(apart)
    i = 0
    for w in (w.lstrip("|") for w in whole[1:].split()):
        k = i + 1
        if w[0] == "~":
            while k < len(parts) and len("".join(parts[i:k])) < len(w) - 1:
                k += 1
        if "".join(parts[i:k]) != w.lstrip("~") or k > i + 1 and (min(map(len, parts[i:k])) < 2 or any(apart[i + 1:k])):
            return False
        i = k
    return i == len(parts)


def _same(a: frozenset, b: frozenset) -> bool:
    return any(x[0] != "<" for x in a & b) or any(x[0] == "<" and y[0] in "<~" and _grouped(x[1:].split(), y) for p, q in ((a, b), (b, a)) for x in p for y in q)


def _pairs(want: list[frozenset], got: list[frozenset], own: list[bool]) -> dict[int, int]:
    """Which number heard is which number of the line: as many as can be, one for one and in their order, and of two
    ways the one that leaves out a number of a name (own)."""
    worth = [1000 - x for x in own]
    best = [[0] * (len(got) + 1) for _ in range(len(want) + 1)]
    for i, j in itertools.product(reversed(range(len(want))), reversed(range(len(got)))):
        best[i][j] = max(best[i + 1][j], best[i][j + 1], best[i + 1][j + 1] + worth[i] if _same(want[i], got[j]) else 0)
    out, i, j = {}, 0, 0
    while i < len(want) and j < len(got):
        if _same(want[i], got[j]) and best[i][j] == best[i + 1][j + 1] + worth[i]:
            out[j], i, j = i, i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            i += 1
        else:
            j += 1
    return out


def _telephones(line: str) -> list[re.Match]:
    return [m for m in re.finditer(PHONE, line) if len(m[0]) > 7 and checks.phone(re.split("[-–—]", m[0]), line[:m.start()])]


def _whole_numbers(line: str) -> str:
    """The line with each telephone number in one piece."""
    for m in reversed(_telephones(line)):
        line = line[:m.start()] + re.sub(r"\D", "", m[0]) + line[m.end():]
    return line


def _as_said(heard: str, line: str) -> str:
    """What was heard, with the signs a recogniser chooses itself written as the line has them: "number one" may come back
    as No. 1 or #1, "one third" as 1/3, "nine out of ten" as 9/10, and "five times" as 5x."""
    has = lambda p: re.search(rf"\b(?:{p})\b", line, re.I)
    heard = re.sub(r"#\s?(?=\d)", "number ", heard)
    if has(r"number (?:\d+|" + "|".join(SMALL) + ")") or "#" in line:
        heard = re.sub(r"\bno\.\s*(?=\d)", "number ", heard, flags=re.I)
    numbers = {re.sub(r"\D", "", m[0]) for m in _telephones(line)}
    one = {w: str(n) for w, n in SMALL.items() if n < 10 and w not in ORDINALS} | {"oh": "0", "o": "0"}

    def joined(m):                                      # the line's own telephone number, said one digit after another
        text, ws = m[0], list(re.finditer(r"\w+", m[0]))
        digit = [one.get(w[0].lower(), w[0]) for w in ws]
        apart = lambda i: not 0 < i < len(ws) or "," in text[ws[i - 1].end():ws[i].start()] or len(digit[i - 1]) > 1 or len(digit[i]) > 1      # nothing more was said in the same breath
        for i, j in itertools.combinations(range(len(ws) + 1), 2):
            if "".join(digit[i:j]) in numbers and apart(i) and apart(j):
                return text[:ws[i].start()] + "".join(digit[i:j]) + re.sub(said, joined, text[ws[j - 1].end():], flags=re.I)
        return text
    if numbers:
        piece = r"(?:\d+|" + "|".join(one) + ")"
        said = rf"\b{piece}(?:[\s,.-]+{piece})+\b"
        heard = re.sub(said, joined, heard, flags=re.I)
    tens = {str(SMALL[w]): w for w in "twenty thirty forty fifty sixty seventy eighty ninety".split()}
    if has("(?:" + "|".join(tens.values()) + ")[ -]second"):             # thirty second is 30-second here, and not the 32nd
        heard = re.sub(r"\b([2-9]0)(?=[ -]second)", lambda m: tens[m[1]], heard, flags=re.I)
    if has("out of"):
        heard = re.sub(r"(\d)/(?=\d)(?<!\b24/(?=7\b))", r"\1 out of ", heard)
    if has("half|halves|(?:third|quarter|fifth|eighth)s?"):
        def part(m):
            whole, a, b = m[1], int(m[2]), int(m[3])
            if b not in FRACTIONS or not 0 < a < b:
                return m[0]
            return (f"{whole} and " if whole else "") + f"{a} {FRACTIONS[b]}" + ("" if a == 1 else "s")
        heard = re.sub(r"(?<![\w./])(?:(\d+) )?(\d+)/(\d+)(?![\w/])", part, heard)
    return re.sub(r"\b(\d+)x\b", r"\1 times", heard) if has("times") else heard


def _without(ws: list, names: list[list]) -> list:
    """The words, with every whole name in them made of words that mean nothing: the "No" of No Limits is no "not"."""
    out = list(ws)
    for n in names:
        for i in range(len(ws) - len(n) + 1) if n else ():
            if ws[i:i + len(n)] == n:
                out[i:i + len(n)] = ["~"] * len(n)
    return out


def _turned(want: list[str], got: list[str], is_not: Callable) -> bool:
    """Whether a "not" was lost, added, or said of something else: without them the lines are laid side by side, and
    each one must stand at the same place."""
    at = lambda ws: [i - k for k, i in enumerate(i for i, w in enumerate(ws) if is_not(w))]      # how many other words stand before it
    here, there = at(want), at(got)
    if len(here) != len(there):
        return True
    a_, b_ = ([w for w in ws if not is_not(w)] for ws in (want, got))
    same = difflib.SequenceMatcher(None, a_, b_, autojunk=False).get_opcodes()
    def side(tag, a, b, c, d, p, q):
        if tag == "equal":
            return p == a + q - c
        return a <= p <= b and (tag != "replace" or (p == a) == (q == c) and (p == b) == (q == d))      # on the same side of what was heard in its place
    return not all(any(c <= q <= d and side(tag, a, b, c, d, p, q) for tag, a, b, c, d in same) or not same for p, q in zip(here, there))


def heard_wrong(text: str, heard: str, names) -> bool:
    """Whether a line alone was not understood. Every number in it must have been heard, and as that number, with its am
    or pm, and no "not" may be lost, added or moved. What was heard in the place of a name does not count: a recogniser has never met it."""
    if "24/7" in text:                                  # heard as 24-7, 247 or in words: here it is a number of its own
        text, heard = (re.sub(r"\b(?:24[\s/-]*7|twenty[\s-]*four[\s-]*seven)\b", ", 2407, ", x, flags=re.I) for x in (text, heard))
    want, got = counted(_whole_numbers(re.sub(r"#\s?(?=\d)", "number ", text))), counted(_as_said(heard, text))
    names = [counted(n) for n in names]
    own = {w for n in names for w in n}
    plain = [_without(x, names) for x in (want, got)]
    if all(p == "~" for p in plain[0]):
        return not 0 < len(got) <= 3 * len(want)
    named = [p == "~" or isinstance(w, str) and w in own for w, p in zip(want, plain[0])]      # a word of a name may stand alone; a number is a part of it only in the whole name
    called = [x for w, x in zip(want, named) if isinstance(w, frozenset)]
    pair = _pairs([w for w in want if isinstance(w, frozenset)], [w for w in got if isinstance(w, frozenset)], called)
    here, there = ([ws[i + 1] if ws[i + 1:i + 2] in (["am"], ["pm"]) else "" for i, w in enumerate(ws) if isinstance(w, frozenset)] for ws in (want, got))
    for j, k in pair.items():                           # 9am is not 9pm, and the 7 of 7-9pm is no 7am
        if not called[k] and (here[k] != there[j] if here[k] else there[j] and "".join(here[k + 1:k + 2]) not in ("", there[j])):
            return True
    a_, b_ = ([w if isinstance(w, str) else next(names) for w in x] for x, names in ((want, (f"#{k}" for k in itertools.count())), (got, (f"#{pair[k]}" if k in pair else "#" for k in itertools.count()))))      # each number of the line has a name of its own, and # is any other
    is_not = lambda w: w in voice.NOT or w.endswith("n't")
    masked = [[p if p == "~" else w for w, p in zip(x, ps)] for x, ps in zip((a_, b_), plain)]
    if _turned(a_, b_, is_not) and _turned(*masked, is_not):        # a name with a "not" in it may be heard with it or without
        return True
    wrong = 0
    for tag, a, b, c, d in difflib.SequenceMatcher(None, a_, b_, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        name = sum(named[a:b])
        if any(w[0] == "#" and not named[i] for i, w in enumerate(a_[a:b], a)) or not name and any(w[0] == "#" for w in b_[c:d]):
            return True                             # a number was lost, or another one was heard
        if name:                                    # a name comes back as up to three words each of its own; the words around it count as always
            rest = b - a - name
            wrong += rest + (1 if d == c else max(0, d - c - rest - 3 * name))
        elif "".join(a_[a:b]) != "".join(b_[c:d]):       # "any time" and "anytime" sound the same
            wrong += max(b - a, d - c)
    return wrong > len(want) // voice.ONE_IN


def misheard(text: str, heard: str, names, to_ipa) -> bool:
    """heard_wrong, but a word that sounds the same was heard: "Kneel" is written down as "Neil"."""
    if not heard_wrong(text, heard, names):
        return False
    a, b = (re.sub(r"[^\w]", "", to_ipa(x)) for x in (aloud(text), heard)) if heard.strip() else ("", "")
    return not a or a != b


def effects(shots: list[dict], n: int) -> np.ndarray:
    """The sounds of the shots, each when its shot begins."""
    out = np.zeros((n, 2))
    for s in shots:
        for name in s.get("sounds") or []:
            x, i = soundfx.SOUNDS[name](), int(round(s["start"] * SR))
            x = x[:max(0, n - i)] * LOUD
            out[i:i + len(x)] += x[:, None]
    return out


def air(n: int, seed: int = 5) -> np.ndarray:
    """The sound of a quiet room, so that no silence is dead."""
    g = np.random.default_rng(seed)
    x = np.stack([sound.band(g.standard_normal(n), 120, 1400) for _ in range(2)], 1)
    return x / (np.abs(x).max() + 1e-9) * .010


def make(times: dict, cues: list[dict], voice_file, out: str, stems: str) -> dict:
    """The mix, mastered, and its parts."""
    n = int(round(times["seconds"] * SR))
    music = mixdown.compose(cues, times["seconds"])[:n]
    spoken = [(sound.read(voice_file(x["id"])), x["at"]) for x in times["spoken"]]
    hits = effects(times["shots"], n)
    parts = mixdown.mix(music * .85, spoken, air(n), hits, duck=.58)
    loudest = max(1.0, *(np.abs(x).max() for x in parts.values()))
    for name, x in parts.items():
        sound.write(os.path.join(stems, name + ".wav"), x / loudest)
    raw = out[:-4] + ".raw.wav"
    sound.write(raw, sum(parts.values()))
    got = mastering.master(raw, out, lufs=LUFS, tp=-1.5)
    os.unlink(raw)
    return got


def listen(times: dict, voice_file, master: str, hear, names, fine=(), *, to_ipa) -> list[str]:
    """Lines the mix covers: what a recogniser hears in the finished mix against what it hears in the voice alone.
    fine: the lines somebody listened to and understood."""
    mix, out = sound.read(master), []
    for x in times["spoken"]:
        if x["id"] in fine:
            continue
        dry = hear(alone(sound.read(voice_file(x["id"])).mean(1)))
        if misheard(x["text"], dry, names, to_ipa):
            out.append(f"{x['id']} {x['text']!r} is not clear: I hear {dry.strip()!r}")
            continue
        a, z = max(0.0, x["at"] - .25), x["at"] + x["seconds"] + .35
        got = hear(sound.resample(mix[int(a * SR):int(z * SR)].mean(1), SR, 16000))
        if misheard(x["text"], got, names, to_ipa):
            out.append(f"{x['id']} {x['text']!r} gets lost in the music: I hear {got.strip()!r}")
    return out
