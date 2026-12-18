"""Captions from timed words: cue building, SRT/VTT/ASS writing, checks and script comparison.

Standard library only, so it runs without any speech engine. A speech engine (engines.py) turns
audio into timed words; this module turns timed words into captions a viewer can read.

Rules used to build cues (all can be changed through CueRules):

- At most `max_lines` lines of at most `max_chars` characters. The defaults (2 x 32) suit a
  1080x1920 vertical frame at the burn-in size in to_ass().
- A cue closes at the end of a sentence, before a pause of `max_gap` seconds or longer, or when
  the next word would not fit.
- A cue stays on screen at least `min_duration` seconds when the next cue leaves room, and
  never overlaps the next cue (a `gap` is kept between them).
- check_cues() flags reading speed above `max_cps` characters per second, cues too short or too
  long, overlaps and lines over the limit.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field, asdict

SENTENCE_END = re.compile(r"[.!?…]['\")\]]*$")
CLAUSE_END = re.compile(r"[,;:–—]['\")\]]*$")


@dataclass
class Word:
    text: str
    start: float
    end: float
    confidence: float | None = None


@dataclass
class Cue:
    start: float
    end: float
    lines: list[str]
    words: list[Word] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(self.lines)


@dataclass
class CueRules:
    max_chars: int = 32
    max_lines: int = 2
    max_gap: float = 0.6
    min_duration: float = 0.8
    max_duration: float = 6.0
    max_cps: float = 20.0
    gap: float = 0.04
    tail: float = 0.4        # how long a cue may stay after its last word ends


# ---------------------------------------------------------------- words

def normalise_words(words) -> list[Word]:
    """Sort, drop empty words, and make times non-negative and non-overlapping."""
    out: list[Word] = []
    for w in words:
        if not isinstance(w, Word):
            w = Word(**w) if isinstance(w, dict) else Word(*w)
        text = w.text.strip()
        if not text:
            continue
        start, end = max(0.0, float(w.start)), max(0.0, float(w.end))
        if end < start:
            start, end = end, start
        out.append(Word(text, start, end, w.confidence))
    out.sort(key=lambda w: (w.start, w.end))
    for a, b in zip(out, out[1:]):
        if a.end > b.start:
            a.end = max(a.start, b.start)
    return out


def words_to_json(words: list[Word]) -> str:
    return json.dumps([asdict(w) for w in words], ensure_ascii=False, indent=1)


def words_from_json(text: str) -> list[Word]:
    return normalise_words(Word(**d) for d in json.loads(text))


# ---------------------------------------------------------------- cues

def wrap(text_words: list[str], max_chars: int, max_lines: int) -> list[str] | None:
    """Split words into at most max_lines lines of at most max_chars, as evenly as possible.

    Returns None if they do not fit. A single word longer than max_chars gets a line of its own.
    """
    if not text_words:
        return []
    joined = " ".join(text_words)
    if len(joined) <= max_chars:
        return [joined]
    if max_lines < 2:
        return None
    if max_lines > 2:
        # Greedy for three or more lines.
        lines, cur = [], ""
        for w in text_words:
            cand = (cur + " " + w).strip()
            if cur and len(cand) > max_chars:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        lines.append(cur)
        return lines if len(lines) <= max_lines else None
    best = None
    for i in range(1, len(text_words)):
        a, b = " ".join(text_words[:i]), " ".join(text_words[i:])
        if len(a) > max_chars or len(b) > max_chars:
            continue
        # Prefer balanced lines, and a top line that is not longer than needed.
        score = abs(len(a) - len(b))
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1] if best else None


def build_cues(words, rules: CueRules | None = None) -> list[Cue]:
    rules = rules or CueRules()
    words = normalise_words(words)
    groups: list[list[Word]] = []
    cur: list[Word] = []
    for w in words:
        if cur:
            gap = w.start - cur[-1].end
            fits = wrap([x.text for x in cur + [w]], rules.max_chars, rules.max_lines) is not None
            too_long = w.end - cur[0].start > rules.max_duration
            if gap >= rules.max_gap or not fits or too_long:
                groups.append(cur)
                cur = []
        cur.append(w)
        if SENTENCE_END.search(w.text):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    groups = _rebalance(groups, rules)

    cues = []
    for g in groups:
        lines = wrap([x.text for x in g], rules.max_chars, rules.max_lines) or [" ".join(x.text for x in g)]
        cues.append(Cue(g[0].start, g[-1].end, lines, g))
    _settle_times(cues, rules)
    return cues


def _rebalance(groups: list[list[Word]], rules: CueRules) -> list[list[Word]]:
    """Move a dangling clause start back: if a group was cut by length (not by a sentence end or a
    pause) and the previous group ends mid-clause, prefer cutting after the last comma."""
    out: list[list[Word]] = []
    for g in groups:
        if out:
            prev = out[-1]
            ended = SENTENCE_END.search(prev[-1].text) or (g[0].start - prev[-1].end) >= rules.max_gap
            if not ended and not CLAUSE_END.search(prev[-1].text):
                cut = max((i for i, w in enumerate(prev[:-1]) if CLAUSE_END.search(w.text)), default=None)
                if cut is not None and cut >= 1:
                    moved = prev[cut + 1:]
                    merged = moved + g
                    if wrap([x.text for x in merged], rules.max_chars, rules.max_lines) is not None:
                        out[-1] = prev[:cut + 1]
                        g = merged
        out.append(g)
    return out


def _settle_times(cues: list[Cue], rules: CueRules) -> None:
    for i, c in enumerate(cues):
        nxt = cues[i + 1].start - rules.gap if i + 1 < len(cues) else None
        want = max(c.end + rules.tail, c.start + rules.min_duration)
        c.end = min(want, nxt) if nxt is not None else want
        c.end = max(c.end, c.start + 0.01)


# ---------------------------------------------------------------- script and cue sheets

def _tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.replace("’", "'")
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", text)


def cues_from_script(lines: list[dict], words, rules: CueRules | None = None) -> list[Cue]:
    """Captions that use the script's own spelling and punctuation, timed by the recognised words.

    lines: [{"start": s, "text": "..."}, ...] as in V42's cue sheet. Each script line is laid over
    the recognised words that fall in its window (from its start to the next line's start). If no
    words were recognised there, the line keeps its sheet time and gets min_duration.
    """
    rules = rules or CueRules()
    words = normalise_words(words)
    out: list[Cue] = []
    for i, ln in enumerate(lines):
        lo = float(ln["start"]) - 0.25
        hi = float(lines[i + 1]["start"]) - 0.05 if i + 1 < len(lines) else float("inf")
        inside = [w for w in words if lo <= w.start < hi]
        if inside:
            start, end = inside[0].start, inside[-1].end
        else:
            start = float(ln["start"])
            end = start + rules.min_duration
        script_words = ln["text"].split()
        # Split long script lines into several cues, sharing the time by character count.
        chunks: list[list[str]] = []
        cur: list[str] = []
        for w in script_words:
            if cur and wrap(cur + [w], rules.max_chars, rules.max_lines) is None:
                chunks.append(cur)
                cur = []
            cur.append(w)
        if cur:
            chunks.append(cur)
        total = sum(len(" ".join(c)) for c in chunks) or 1
        t = start
        for c in chunks:
            share = (end - start) * len(" ".join(c)) / total
            out.append(Cue(t, t + share, wrap(c, rules.max_chars, rules.max_lines) or [" ".join(c)], inside))
            t += share
    _settle_times(out, rules)
    return out


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def compare_script(sheet: dict, words, *, max_wer: float = 0.25, max_late: float = 0.35) -> dict:
    """Check that each cue-sheet line was spoken, and spoken near its start time.

    For each line, the recognised words between its start (less 0.25 s) and the next line's
    start are compared with the script; the run of those words that matches the script best is
    used, and any words after it are reported as `after`. wer is the word error rate (edits / script words).
    late is how long after the sheet's start the first recognised word begins. A line passes
    when wer <= max_wer and |late| <= max_late.
    """
    words = normalise_words(words)
    lines = sheet["lines"]
    dur = float(sheet.get("duration", float("inf")))
    rows = []
    for i, ln in enumerate(lines):
        s = float(ln["start"])
        hi = float(lines[i + 1]["start"]) if i + 1 < len(lines) else dur
        window = [w for w in words if s - 0.25 <= w.start < hi]
        want = _tokens(ln["text"])
        # Compare with the best-matching run of words from the start of the window, so speech that
        # follows the line (unscripted, or after the last line) does not count against it.
        best = (edit_distance(want, []), 0)
        for k in range(1, len(window) + 1):
            got = [t for w in window[:k] for t in _tokens(w.text)]
            best = min(best, (edit_distance(want, got), k))
        heard = window[:best[1]]
        wer = best[0] / max(1, len(want))
        late = (heard[0].start - s) if heard else None
        ok = bool(heard) and wer <= max_wer and abs(late) <= max_late
        rows.append({"line": i, "text": ln["text"], "heard": " ".join(w.text for w in heard),
                     "after": " ".join(w.text for w in window[best[1]:]),
                     "wer": round(wer, 3), "late": None if late is None else round(late, 3), "ok": ok})
    return {"ok": all(r["ok"] for r in rows), "lines": rows}


# ---------------------------------------------------------------- checks

def check_cues(cues: list[Cue], rules: CueRules | None = None) -> list[str]:
    rules = rules or CueRules()
    problems = []
    for i, c in enumerate(cues, 1):
        dur = c.end - c.start
        if dur <= 0:
            problems.append(f"cue {i}: ends before it starts")
            continue
        if len(c.lines) > rules.max_lines:
            problems.append(f"cue {i}: {len(c.lines)} lines, limit {rules.max_lines}")
        for ln in c.lines:
            if len(ln) > rules.max_chars:
                problems.append(f"cue {i}: line of {len(ln)} characters, limit {rules.max_chars}")
        chars = len(c.text)
        if chars / dur > rules.max_cps:
            problems.append(f"cue {i}: {chars / dur:.1f} characters a second, limit {rules.max_cps:g}")
        if dur > rules.max_duration + rules.tail:
            problems.append(f"cue {i}: on screen {dur:.2f} s, limit {rules.max_duration + rules.tail:g}")
        if i < len(cues) and c.end > cues[i].start:
            problems.append(f"cue {i}: overlaps cue {i + 1}")
    return problems


# ---------------------------------------------------------------- formats

def _ts(t: float, sep: str) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def to_srt(cues: list[Cue]) -> str:
    return "".join(f"{i}\n{_ts(c.start, ',')} --> {_ts(c.end, ',')}\n" + "\n".join(c.lines) + "\n\n"
                   for i, c in enumerate(cues, 1))


def to_vtt(cues: list[Cue]) -> str:
    return "WEBVTT\n\n" + "".join(f"{_ts(c.start, '.')} --> {_ts(c.end, '.')}\n" + "\n".join(c.lines) + "\n\n"
                                  for c in cues)


_SRT_TIME = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{3})")


def parse_srt(text: str) -> list[Cue]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip().replace("\r\n", "\n")):
        rows = block.split("\n")
        idx = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if idx is None:
            continue
        a, b = rows[idx].split("-->")
        def secs(x):
            m = _SRT_TIME.search(x)
            if not m:
                raise ValueError(f"bad time: {x!r}")
            h, mi, s, ms = map(int, m.groups())
            return h * 3600 + mi * 60 + s + ms / 1000
        cues.append(Cue(secs(a), secs(b), [r for r in rows[idx + 1:] if r.strip()]))
    return cues


def _ass_time(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _ass_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def to_ass(cues: list[Cue], *, width: int = 1080, height: int = 1920, font: str = "Space Grotesk",
           size: int = 64, margin_v: int = 300, outline: int = 5) -> str:
    """ASS for burn-in: white bold text with a black outline, centred in the lower third.

    The font is named, not embedded; burn() passes V18's fonts folder (Space Grotesk Bold, OFL)
    to libass so the look does not depend on the machine.
    """
    head = (
        "[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nScaledBorderAndShadow: yes\n"
        f"PlayResX: {width}\nPlayResY: {height}\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,"
        f"{outline},0,2,60,60,{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    body = "".join(f"Dialogue: 0,{_ass_time(c.start)},{_ass_time(c.end)},Cap,,0,0,0,,"
                   + "\\N".join(_ass_escape(x) for x in c.lines) + "\n" for c in cues)
    return head + body
