"""Plan when each clip goes out, and check it against each platform's limits. Posts nothing.

    python publish.py plan CLIPS_DIR --start 2026-12-21 [--time 18:00] [--every 1]
                           [--platform tiktok --platform shorts ...] [--tz Asia/Jerusalem]
                           [--hashtag videostar ...] [-o CLIPS_DIR/posts.json]
    python publish.py check posts.json
    python publish.py calendar posts.json [-o calendar.ics]

The idea comes from Postiz (github.com/gitroomhq/postiz-app), a self-hosted social scheduler.
Postiz is AGPL-3.0, so nothing of it is used here: this is a small calendar of our own.

`plan` reads the clips.json that `clips.py render` writes, gives each clip one slot per day
(or every --every days) at --time, once for each platform, and writes posts.json with a caption
to edit and the result of every check. Edit the captions, then run `check` again. `calendar`
writes a standard .ics file you can import into any calendar app, so the reminders to post come
from your own calendar. Uploading stays a manual step.

Limits come from platforms.json, which names its source and the date it was checked.

Standard library and ffprobe only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import uuid
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HASHTAG = re.compile(r"(?<!\w)#\w+", re.UNICODE)


def load_platforms(path: str | None = None) -> dict:
    with open(path or os.path.join(HERE, "platforms.json"), encoding="utf-8") as f:
        return json.load(f)


def media_info(path: str) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe could not read {path}: {r.stderr.strip()}")
    d = json.loads(r.stdout)
    s = d["streams"][0]
    return {"width": int(s["width"]), "height": int(s["height"]),
            "duration": float(d["format"]["duration"])}


def check_post(post: dict, spec: dict, info: dict) -> list[dict]:
    """Every check for one post. Each item: {"check", "ok", "detail"}; ok=None means a warning."""
    out = []

    def add(name, ok, detail):
        out.append({"check": name, "ok": ok, "detail": detail})

    dur = info["duration"]
    add("length", dur <= spec["max_seconds"] + 0.05,
        f"{dur:.1f} s, limit {spec['max_seconds']} s")
    if spec.get("warning_over_seconds") and dur > spec["warning_over_seconds"]:
        add("length warning", None, spec.get("warning", ""))
    w, h = info["width"], info["height"]
    a, b = (int(x) for x in spec.get("aspect", "9:16").split(":"))
    add("aspect", abs(w * b - h * a) <= max(w, h) * b * 0.01, f"{w}x{h}, wanted {a}:{b}")
    rec = spec.get("recommended_size")
    if rec:
        add("size", None if [w, h] != list(rec) else True,
            f"{w}x{h}" + ("" if [w, h] == list(rec) else f", recommended {rec[0]}x{rec[1]}"))
    caption = post.get("caption", "")
    add("caption", 0 < len(caption) <= spec["caption_chars"],
        f"{len(caption)} characters, limit {spec['caption_chars']}" + ("" if caption else ", empty"))
    if spec.get("title_chars"):
        title = post.get("title", "")
        add("title", 0 < len(title) <= spec["title_chars"],
            f"{len(title)} characters, limit {spec['title_chars']}")
    tags = HASHTAG.findall(caption)
    if spec.get("hashtags_max") is not None:
        add("hashtags", len(tags) <= spec["hashtags_max"],
            f"{len(tags)}, limit {spec['hashtags_max']}")
    return out


def local_time(day: dt.date, hh: int, mm: int, zone: ZoneInfo,
               ss: int = 0) -> tuple[dt.datetime, str | None]:
    """The posting time on `day`, and a note when the clocks change around it.

    When clocks go forward the hour in between does not exist: the post moves forward by the
    jump (02:30 becomes 03:30). When they go back the hour happens twice: the first one is used.
    """
    naive = dt.datetime(day.year, day.month, day.day, hh, mm, ss)
    first, second = naive.replace(tzinfo=zone, fold=0), naive.replace(tzinfo=zone, fold=1)
    if first.utcoffset() == second.utcoffset():
        return first, None
    back = first.astimezone(dt.timezone.utc).astimezone(zone)
    if back.replace(tzinfo=None) != naive:
        return back, (f"{hh:02d}:{mm:02d} does not exist on {day} (clocks go forward); "
                      f"moved to {back:%H:%M}")
    return first, (f"{hh:02d}:{mm:02d} happens twice on {day} (clocks go back); "
                   f"using the first, UTC{first:%z}")


def plan(clips_dir: str, start: dt.date, time: str, platforms: list[str], tz: str = "Asia/Jerusalem",
         every: int = 1, hashtags: list[str] | None = None, limits: dict | None = None) -> dict:
    limits = limits or load_platforms()
    unknown = [p for p in platforms if p not in limits["platforms"]]
    if unknown:
        raise ValueError(f"unknown platform(s) {unknown}; known: {sorted(limits['platforms'])}")
    if every < 1:
        raise ValueError("--every must be 1 or more days")
    hh, mm = (int(x) for x in time.split(":"))
    if not (0 <= hh < 24 and 0 <= mm < 60):
        raise ValueError("--time must be HH:MM")
    zone = ZoneInfo(tz)
    with open(os.path.join(clips_dir, "clips.json"), encoding="utf-8") as f:
        clips = json.load(f)["clips"]
    tags = " ".join("#" + t.lstrip("#") for t in (hashtags or []))
    posts = []
    for i, c in enumerate(clips):
        day = start + dt.timedelta(days=i * every)
        when, note = local_time(day, hh, mm, zone)
        info = media_info(os.path.join(clips_dir, c["file"]))
        title = (c.get("title") or c["id"]).strip()
        for p in platforms:
            post = {"clip": c["file"], "platform": p, "when": when.isoformat(),
                    "title": title[: limits["platforms"][p].get("title_chars") or len(title)],
                    "caption": (title + ("\n\n" + tags if tags else "")).strip()}
            if note:
                post["time_note"] = note
            post["checks"] = check_post(post, limits["platforms"][p], info)
            posts.append(post)
    return {"timezone": tz, "limits_checked": limits.get("checked"), "limits_source": limits.get("source"),
            "clips_dir": os.path.abspath(clips_dir), "posts": posts}


def recheck(data: dict, base: str, limits: dict | None = None) -> list[str]:
    limits = limits or load_platforms()
    failures = []
    # One folder for the whole plan: the one beside posts.json when it holds any of the clips (a
    # copied or moved project checks its own files), else the folder it was planned in. A clip
    # missing from that folder is a failure, never quietly checked somewhere else.
    names = {post["clip"] for post in data["posts"]}
    folder = base
    if data.get("clips_dir") and not any(os.path.exists(os.path.join(base, n)) for n in names):
        folder = data["clips_dir"]
    for post in data["posts"]:
        path = os.path.join(folder, post["clip"])
        if not os.path.exists(path):
            post["checks"] = [{"check": "file", "ok": False, "detail": f"missing from {folder}"}]
            failures.append(f"{post['clip']} on {post['platform']}: file missing from {folder}")
            continue
        info = media_info(path)
        post["checks"] = check_post(post, limits["platforms"][post["platform"]], info)
        for c in post["checks"]:
            if c["ok"] is False:
                failures.append(f"{post['clip']} on {post['platform']}: {c['check']} ({c['detail']})")
    return failures


def _ics_text(s: str) -> str:
    return (s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n"))


def _fold(line: str) -> str:
    """Fold to 75 octets per line as RFC 5545 asks."""
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > 75:
            out.append(cur.decode("utf-8"))
            cur = b" " + b
        else:
            cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n".join(out)


def _fmt_offset(o: dt.timedelta) -> str:
    m = int(o.total_seconds() // 60)
    return f"{'+' if m >= 0 else '-'}{abs(m) // 60:02d}:{abs(m) % 60:02d}"


def calendar(data: dict, limits: dict | None = None, stamp: dt.datetime | None = None) -> str:
    limits = limits or load_platforms()
    stamp_dt = stamp or dt.datetime.now(dt.timezone.utc)
    stamp = stamp_dt.strftime("%Y%m%dT%H%M%SZ")
    # Calendar apps take an event with the same UID and a higher SEQUENCE as its new version:
    # minutes since 2026 grow with every later export.
    sequence = max(0, int((stamp_dt - dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)).total_seconds() // 60))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//VideoStar//V44 publish//EN", "CALSCALE:GREGORIAN"]
    project = os.path.normcase(os.path.abspath(data.get("clips_dir") or "."))
    zone_cache: list = []

    def plan_zone():
        # Looked up only when a time needs it, so an unknown zone name doesn't stop a calendar
        # whose times all carry their own offset.
        if not zone_cache:
            name = data.get("timezone")
            try:
                zone_cache.append(ZoneInfo(name) if name else None)
            except (KeyError, ValueError) as e:  # ZoneInfoNotFoundError is a KeyError
                raise ValueError(f"posts.json timezone {name!r} is not a known time zone "
                                 "(use a name like Asia/Jerusalem)") from e
        return zone_cache[0]
    for post in data["posts"]:
        when = dt.datetime.fromisoformat(post["when"])
        where = f"{post['clip']} on {post['platform']}"
        if when.tzinfo is None:
            # A time edited by hand without an offset is the plan's local time, not this machine's.
            if plan_zone() is None:
                raise ValueError(f"{where}: time {post['when']} has no offset and posts.json "
                                 "names no timezone")
            when, _ = local_time(when.date(), when.hour, when.minute, plan_zone(), when.second)
        elif data.get("timezone") and when.utcoffset() != dt.timedelta(0):
            # A UTC time (Z or +00:00) is unambiguous and taken as written.
            # An edited time that kept an offset from another season (+02:00 in summer) would land
            # an hour off; the offset has to be the zone's own at that time.
            try:
                zone = plan_zone()
            except ValueError:  # unknown zone name: the offset alone decides
                zone = None
            if zone is not None:
                wall = when.replace(tzinfo=None)
                offsets = {wall.replace(tzinfo=zone, fold=f).utcoffset() for f in (0, 1)}
                back = wall.replace(tzinfo=zone).astimezone(dt.timezone.utc).astimezone(zone)
                if back.replace(tzinfo=None) != wall:
                    raise ValueError(f"{where}: time {post['when']} does not exist in "
                                     f"{data['timezone']} (the clocks go forward then); use "
                                     f"{back:%H:%M} instead")
                if when.utcoffset() not in offsets:
                    want = " or ".join(sorted(_fmt_offset(o) for o in offsets))
                    raise ValueError(f"{where}: time {post['when']} has offset "
                                     f"{_fmt_offset(when.utcoffset())}, but {data['timezone']} is "
                                     f"{want} then; fix the offset or remove it")
        when = when.astimezone(dt.timezone.utc)
        end = when + dt.timedelta(minutes=15)
        name = limits["platforms"][post["platform"]]["name"]
        # A post is one clip on one platform in one project (the clips folder names the
        # project). The time stays out of the UID, so moving a post and importing the calendar
        # again updates the event instead of adding a second one.
        uid = uuid.uuid5(uuid.NAMESPACE_URL, f"videostar:{project}:{post['clip']}:{post['platform']}")
        lines += ["BEGIN:VEVENT", f"UID:{uid}@videostar", f"DTSTAMP:{stamp}",
                  f"SEQUENCE:{sequence}", f"DTSTART:{when.strftime('%Y%m%dT%H%M%SZ')}", f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
                  _fold("SUMMARY:" + _ics_text(f"Post {post['clip']} to {name}")),
                  _fold("DESCRIPTION:" + _ics_text(post["caption"])),
                  "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT10M",
                  _fold("DESCRIPTION:" + _ics_text(f"Post {post['clip']} to {name}")), "END:VALARM",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("clips_dir")
    p.add_argument("--start", required=True, type=dt.date.fromisoformat)
    p.add_argument("--time", default="18:00")
    p.add_argument("--every", type=int, default=1)
    p.add_argument("--platform", action="append", default=[])
    p.add_argument("--tz", default="Asia/Jerusalem")
    p.add_argument("--hashtag", action="append", default=[])
    p.add_argument("-o", "--out")
    c = sub.add_parser("check")
    c.add_argument("posts")
    k = sub.add_parser("calendar")
    k.add_argument("posts")
    k.add_argument("-o", "--out")
    a = ap.parse_args(argv)

    if a.cmd == "plan":
        data = plan(a.clips_dir, a.start, a.time, a.platform or ["tiktok", "reels", "shorts"],
                    a.tz, a.every, a.hashtag)
        out = a.out or os.path.join(a.clips_dir, "posts.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        for note in sorted({p["time_note"] for p in data["posts"] if "time_note" in p}):
            print("note:", note)
        bad = sum(1 for p in data["posts"] for ch in p["checks"] if ch["ok"] is False)
        print(f"{len(data['posts'])} posts -> {out}; {bad} failed check(s)")
        return 0
    with open(a.posts, encoding="utf-8") as f:
        data = json.load(f)
    if a.cmd == "check":
        failures = recheck(data, os.path.dirname(os.path.abspath(a.posts)))
        with open(a.posts, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        for line in failures:
            print("fails:", line)
        print("ok" if not failures else f"{len(failures)} failed check(s)")
        return 1 if failures else 0
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.posts)), "calendar.ics")
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(calendar(data))
    print(f"{len(data['posts'])} events -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
