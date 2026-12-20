"""Blind review: judges compare anonymous versions and explain their preferences.

pack() turns candidate videos into contact sheets named by random tokens, gives each
judge its own letter order (so position does not favour one version), and seals the pack:
pack.json publishes the question, each judge's letters, each sheet's SHA-256 and a SHA-256
commitment over all of that and key.json, whose random salt keeps the names hidden. Its
first 12 characters are the pack id, which every ballot names. A judge sees letters and
frames, never file names or which version is new. tally() checks the key, the letters and
the sheets against the commitment, checks each judge was shown every sheet once and each
ballot names this pack, maps the ballots back to the candidates and aggregates them.

The commitment only proves the folder agrees with itself: whoever can rewrite the folder can
seal a new key. Record the commitment (or the pack id) somewhere else when the pack is made,
and give it to tally(), which then refuses a pack sealed with anything else. tally() refuses a
version 2 pack without it unless told to check the pack against itself only (unanchored).

A pack made before version 2 sealed only the key and its ballots name no pack. tally()
checks it that way, letters included, only when asked to (legacy=True): a version 2 pack
rewritten as version 1 would otherwise lose its sheet and ballot checks unnoticed.
"""
from __future__ import annotations
import hashlib, json, math, os, secrets, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import ROOT

FONT = os.path.join(os.path.dirname(ROOT), "V18", "fonts", "SpaceGrotesk_700Bold.ttf")
LETTERS = "ABCDEFGH"


def _rate(v) -> float | None:
    """A frame rate ffprobe writes as "num/den", or None where it is no positive rate: FFmpeg
    gives 0/0 for a stream whose rate it cannot tell, and qc.probe divided by its zero."""
    num, _, den = str(v).partition("/")
    try:
        f = float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        return None
    return f if math.isfinite(f) and f > 0 else None


def _video(video: str) -> dict:
    """The first video stream's width, height and frame rate (its r_frame_rate, else its
    avg_frame_rate; None where neither is a rate). Unlike qc.probe, it needs no container
    duration: an elementary H.264 stream gives none, so its contact sheet stopped with
    KeyError 'duration' before reading a frame (GPT's review R19-F3)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate,avg_frame_rate", "-of", "json", video],
                         capture_output=True, text=True, check=True).stdout
    streams = json.loads(out).get("streams") or []
    if not streams:
        raise ValueError(f"{video} has no video stream")
    v = streams[0]
    return {"width": int(v["width"]), "height": int(v["height"]),
            "fps": _rate(v.get("r_frame_rate")) or _rate(v.get("avg_frame_rate"))}


def _seconds_or_none(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):     # N/A, or not given
        return None
    return f if math.isfinite(f) else None


def _probe_frames(video: str) -> tuple[list[float | None], list[float | None]]:
    """Each decoded frame's own time and duration in seconds (None where the stream gives none),
    in the order the decoder gives them, as the select filter counts them."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "frame=best_effort_timestamp_time,duration_time", "-of", "json", video],
                         capture_output=True, text=True, check=True).stdout
    frames = json.loads(out).get("frames") or []
    if not frames:
        raise ValueError(f"{video} has no video frames")
    return ([_seconds_or_none(f.get("best_effort_timestamp_time")) for f in frames],
            [_seconds_or_none(f.get("duration_time")) for f in frames])


def _fill_times(own: list[float | None], dur: list[float | None], fps: float | None) -> list[float | None]:
    """Each frame's time, with the missing ones found from their neighbours (GPT's reviews R19-F3
    and R20-F3). A step from one frame to the next is the first frame's duration, else 1 / fps.
    Before the first frame that has a time, each is the frame after it less its step; after the
    last, the frame before it plus its step; where no frame has a time, the first is 0. Between
    two that have one, the steps from the earlier, where every step is known and they end before
    the later; else the gap spread evenly between the two, so the times never go back. A frame
    whose step is not known, with no time to spread from, stays None. Times that go back are refused."""
    n = len(own)
    # a stream whose own times go back, as segments that each start at 0 give when joined, has no
    # one timeline: its sheet read 0 to 0.5 s twice, and a gap between 5 and 4 s was filled
    # backwards (GPT's review R21-F3). Such a sheet is refused, not labelled with times that lie.
    given = [(k, v) for k, v in enumerate(own) if v is not None]
    for (j, a), (k, b) in zip(given, given[1:]):
        if b < a:
            raise ValueError(f"frame {k}'s time, {b:g} s, comes before frame {j}'s, {a:g} s: the stream's times go back "
                             "(joined segments that each start again?), so its frames have no one timeline")
    t = list(own)
    step = [d if d is not None and d > 0 else (1 / fps if fps else None) for d in dur]
    known = [k for k in range(n) if t[k] is not None]
    if not known:
        t[0] = 0.0
        known = [0]
    for k in range(known[0] - 1, -1, -1):           # before the first time, back from it
        if t[k + 1] is None or step[k] is None:
            break
        t[k] = t[k + 1] - step[k]
    for k in range(known[-1] + 1, n):               # after the last, on from it
        if t[k - 1] is None or step[k - 1] is None:
            break
        t[k] = t[k - 1] + step[k - 1]
    for a, b in zip(known, known[1:]):              # the gaps between
        if b - a < 2:
            continue
        fill, at = [], t[a]
        for k in range(a, b - 1):
            if step[k] is None:
                fill = None
                break
            at += step[k]
            fill.append(at)
        if fill is None or fill[-1] >= t[b]:
            fill = [t[a] + (t[b] - t[a]) * (j + 1) / (b - a) for j in range(b - a - 1)]
        t[a + 1:b] = fill
    return t


def _frame_times(video: str, fps: float | None = None) -> list[float | None]:
    """Each decoded frame's time in seconds, its own or found from its neighbours (_fill_times)."""
    own, dur = _probe_frames(video)
    return _fill_times(own, dur, fps)


def contact_sheet(video: str, out: str, n: int = 6, cols: int = 3, width: int = 360) -> list[float]:
    """n frames spread evenly through the video, each picked by its index, not by a time: a
    time sought past the last frame gave no picture, so a valid six-frame video with n = 6 stopped
    with "not enough image data" (GPT's review R17-F6). Returns each tile's time, as printed on
    it: the frame's own time from the first frame's. A video whose frames come at uneven times
    showed frame / fps, so of frames at 0, 0.1 and 2 s the last read 0.2 s (GPT's review R18-F4).
    A frame the stream gives no time is found from its neighbours' times and the durations or
    the frame rate (_fill_times): found from the frame before alone, a gap's frame came out before
    it, and a first frame without a time made the second the start (GPT's review R20-F3). A frame
    whose time cannot be found, with no duration and no frame rate, refuses the sheet."""
    info = _video(video)
    stamps = _frame_times(video, info["fps"])
    count = len(stamps)
    picks = [min(count - 1, int((i + 0.5) * count / n)) for i in range(n)]
    times = []
    for k in picks:
        if stamps[0] is None or stamps[k] is None:
            raise ValueError(f"{video}: frame {0 if stamps[0] is None else k} has no time, and the stream gives "
                             "it no duration and no frame rate")
        times.append(round(stamps[k] - stamps[0], 3))
    h = int(round(info["height"] * width / info["width"]))
    wanted = sorted(set(picks))
    pick = "+".join(f"eq(n\\,{k})" for k in wanted)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-map", "0:v:0", "-vf", f"select={pick},scale={width}:{h}",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    size = width * h * 3
    if len(raw) != size * len(wanted):
        raise ValueError(f"{video}: decoded {len(raw) // size} of the {len(wanted)} frames picked for its contact sheet")
    got = {k: Image.frombytes("RGB", (width, h), raw[j * size:(j + 1) * size]) for j, k in enumerate(wanted)}
    tiles = [got[k] for k in picks]
    rows = (n + cols - 1) // cols
    pad = 8
    sheet = Image.new("RGB", (cols * (width + pad) + pad, rows * (h + pad + 28) + pad), (16, 16, 18))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 18) if os.path.exists(FONT) else ImageFont.load_default()
    for i, (tile, t) in enumerate(zip(tiles, times)):
        x, y = pad + (i % cols) * (width + pad), pad + (i // cols) * (h + pad + 28)
        sheet.paste(tile, (x, y + 28))
        d.text((x, y + 4), f"{t:.2f} s", fill=(230, 230, 230), font=font)
    sheet.save(out)
    return times


def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def seal(key: dict, public: dict) -> str:
    """The commitment of a pack: the key and everything public except the commitment and id."""
    if public.get("version", 1) < 2:
        return _digest(key)
    return _digest({"key": key, "pack": {k: v for k, v in public.items() if k not in ("commitment", "pack")}})


def pack(candidates: dict[str, str], out_dir: str, judges: int = 3, question: str = "", frames: int = 6,
         rng: np.random.Generator | None = None) -> dict:
    if len(candidates) > len(LETTERS):
        raise ValueError("too many candidates")
    # A new pack gives the judges new letter orders. Ballots already in the folder were
    # cast under the old orders, and tally() would map them through the new ones.
    if os.path.isdir(out_dir):
        old = sorted(n for n in os.listdir(out_dir) if n in ("pack.json", "key.json", "tally.json")
                     or (n.startswith("ballot-") and n.endswith(".json")))
        if old:
            raise FileExistsError(f"{out_dir} already holds {', '.join(old)}: pack into an empty folder")
    os.makedirs(out_dir, exist_ok=True)
    rng = rng or np.random.default_rng(secrets.randbits(64))
    salt = secrets.token_hex(16)
    tokens = {c: hashlib.sha256(f"{salt}:{c}".encode()).hexdigest()[:10] for c in candidates}
    for c, video in candidates.items():
        contact_sheet(video, os.path.join(out_dir, f"sheet-{tokens[c]}.png"), n=frames)
    orders = {f"j{i + 1}": [tokens[c] for c in rng.permutation(sorted(candidates))] for i in range(judges)}
    key = {"salt": salt, "tokens": {t: c for c, t in tokens.items()}}
    with open(os.path.join(out_dir, "key.json"), "w", encoding="utf-8") as f:
        json.dump(key, f, indent=1, sort_keys=True)
    public = {"version": 2, "question": question,
              "sheets": {f"sheet-{t}.png": _sha(os.path.join(out_dir, f"sheet-{t}.png")) for t in tokens.values()},
              "judges": {j: {LETTERS[i]: f"sheet-{t}.png" for i, t in enumerate(order)} for j, order in orders.items()}}
    public["commitment"] = seal(key, public)
    public["pack"] = public["commitment"][:12]
    with open(os.path.join(out_dir, "pack.json"), "w", encoding="utf-8") as f:
        json.dump(public, f, indent=1)
    return public


def tally(out_dir: str, commitment: str | None = None, legacy: bool = False, unanchored: bool = False) -> dict:
    """commitment: the pack's commitment, or at least its first 12 characters (the pack id), as
    recorded outside the folder when the pack was made; a version 2 pack needs it unless
    unanchored is set. legacy: tally a pack made before version 2 by its own, weaker rules."""
    with open(os.path.join(out_dir, "pack.json"), encoding="utf-8") as f:
        public = json.load(f)
    with open(os.path.join(out_dir, "key.json"), encoding="utf-8") as f:
        key = json.load(f)
    if commitment is not None:
        if len(commitment) < 12:
            raise ValueError("give the recorded commitment: at least 12 characters, the pack id")
        if not public["commitment"].startswith(commitment):
            raise ValueError(f"pack.json's commitment {public['commitment'][:12]} is not the commitment recorded, {commitment[:12]}")
    if seal(key, public) != public["commitment"]:
        raise ValueError("pack.json and key.json do not match the sealed commitment")
    v2 = public.get("version", 1) >= 2
    if v2 and commitment is None and not unanchored:
        raise ValueError("give the recorded commitment (--commitment, at least the 12-character pack id): checked "
                         "only against itself, a pack rewritten and resealed passes. --unanchored tallies it anyway")
    if not v2 and not legacy:
        raise ValueError("pack.json is a version 1 pack: it seals only the key and its ballots name no pack. "
                         "Tally it with legacy=True (--legacy) only if it is known to predate version 2")
    if v2 and public.get("pack") != public["commitment"][:12]:
        raise ValueError("pack.json's pack id is not its commitment's")
    cands = sorted(set(key["tokens"].values()))
    n = len(cands)
    sheets = sorted(f"sheet-{t}.png" for t in key["tokens"])
    for j, letters in public["judges"].items():
        if sorted(letters) != list(LETTERS[:n]) or sorted(letters.values()) != sheets:
            raise ValueError(f"{j} was not shown each sheet exactly once: {letters}")
    if v2:
        if sorted(public["sheets"]) != sheets:
            raise ValueError("pack.json's sheets are not the key's")
        for name, digest in public["sheets"].items():
            path = os.path.join(out_dir, name)
            if os.path.exists(path) and _sha(path) != digest:   # sheets stay outside Git, so may be absent
                raise ValueError(f"{name} changed after the pack was sealed")
    borda = {c: 0 for c in cands}
    firsts = {c: 0 for c in cands}
    ranks = {c: [] for c in cands}
    ballots = []
    for j, letters in public["judges"].items():
        path = os.path.join(out_dir, f"ballot-{j}.json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            b = json.load(f)
        if v2 and b.get("pack") != public["pack"]:
            raise ValueError(f"{j}: the ballot names pack {b.get('pack')!r}, not this pack {public['pack']!r}")
        order = b["ranking"]
        if sorted(order) != sorted(letters):
            raise ValueError(f"{j}: ranking {order} must list each of {sorted(letters)} once")
        for field in ("reasons", "looks"):
            extra = set(b.get(field, {})) - set(letters)
            if extra:
                raise ValueError(f"{j}: {field} names letters {sorted(extra)} that this judge was not shown")
        named = [key["tokens"][letters[L][len('sheet-'):-len('.png')]] for L in order]
        for pos, c in enumerate(named):
            borda[c] += n - 1 - pos
            ranks[c].append(pos + 1)
        firsts[named[0]] += 1
        ballots.append({"judge": j, "ranking": named,
                        "reasons": {key["tokens"][letters[L][6:-4]]: r for L, r in b.get("reasons", {}).items()},
                        "looks": {key["tokens"][letters[L][6:-4]]: r for L, r in b.get("looks", {}).items()}})
    m = len(ballots)
    W = None
    if m >= 2 and n >= 2:
        R = np.array([sum(ranks[c]) for c in cands], dtype=float)
        S = float(((R - R.mean()) ** 2).sum())
        W = round(12 * S / (m * m * (n ** 3 - n)), 3)  # Kendall's coefficient of concordance
    # The winner has the most Borda points, then the most first places; a tie on both is
    # reported as a tie (winner None), never settled by name order.
    best = max(((borda[c], firsts[c]) for c in cands), default=None) if m else None
    tied = sorted(c for c in cands if m and (borda[c], firsts[c]) == best)
    winner = tied[0] if len(tied) == 1 else None
    result = {"judges": m, "borda": borda, "first_places": firsts, "tied": tied if len(tied) > 1 else [],
              "mean_rank": {c: round(float(np.mean(r)), 2) if r else None for c, r in ranks.items()},
              "kendall_w": W, "winner": winner, "ballots": ballots}
    with open(os.path.join(out_dir, "tally.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    return result
