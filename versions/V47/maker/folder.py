"""The film folder and its memory.

state.json holds, for every step, the digest of what it was made from and the hash of each file it made. A step is
done only while both still hold: a changed line, a file that was painted over or a run that died half way all make it
run again, and nothing else does. The owner's answers are in answers.json, each tied to the exact words or pictures
he saw; when those change, his yes no longer counts.
"""
from __future__ import annotations
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
from director.files import digest, load, publish

FILM = "film.mp4"
ROOM_MB = 400                                       # free space a step needs before it starts


class Stop(Exception):
    """The run ends here on purpose. The message is written for the owner."""


class Trouble(Exception):
    """Something went wrong; the message says what, in plain words, and that the earlier work is safe."""


def file_hash(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


class Folder:
    def __init__(self, path: str):
        self.path = os.path.abspath(path)
        self.state = self._load()

    def _load(self) -> dict:
        return load(self.at("state.json")) if os.path.isfile(self.at("state.json")) else {}

    def at(self, *name: str) -> str:
        return os.path.join(self.path, *name)

    def has(self, *name: str) -> bool:
        return os.path.isfile(self.at(*name))

    def read(self, *name: str) -> dict:
        return load(self.at(*name))

    def write(self, name: str, obj) -> None:
        os.makedirs(os.path.dirname(self.at(name)), exist_ok=True)
        publish(self.at(name), json.dumps(obj, ensure_ascii=False, indent=1) + "\n")

    @contextlib.contextmanager
    def alone(self):
        """Two runs on one film would write over each other."""
        os.makedirs(self.path, exist_ok=True)
        with open(self.at(".lock"), "w") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise Trouble("This film is already being made by another run.") from None
            self.state = self._load()               # another run may have worked here since this one looked
            yield

    def intact(self, step: str) -> bool:
        """The step was finished, and its files are still the ones it made."""
        s = self.state.get(step)
        return bool(s) and all(self.has(n) and file_hash(self.at(n)) == h for n, h in s["files"].items())

    def done(self, step: str, made_from) -> bool:
        return self.intact(step) and self.state[step]["made_from"] == digest(made_from)

    def do(self, step: str, made_from, files: list[str], work) -> bool:
        """Run a step unless it is done. work() writes the files; only then is the step written down as done."""
        if self.done(step, made_from):
            return False
        free = shutil.disk_usage(self.path).free / 1e6
        if free < ROOM_MB:
            raise Trouble(f"I had to stop: the machine has only {free:.0f} MB of free space left. Everything made so far is safe.")
        self.retire()                               # new work: a finished film from before is an older version now
        if self.state.pop(step, None):
            self._keep()                            # from here until the end the step is not done
        for n in files:
            os.makedirs(os.path.dirname(self.at(n)), exist_ok=True)
        start = datetime.datetime.now()
        note = work()
        for n in files:
            if not self.has(n) or not os.path.getsize(self.at(n)):
                raise Trouble(f"{n} was not written. Is the disk full? Everything made before is safe; run go again.")
        self.state[step] = {"made_from": digest(made_from), "files": {n: file_hash(self.at(n)) for n in files},
                            "took_s": round((datetime.datetime.now() - start).total_seconds(), 1), **({"note": note} if note else {})}
        self._keep()
        return True

    def retire(self) -> None:
        """The finished film no longer belongs to what is in this folder: it keeps existing, under a name that says so.
        Every older film stays, the newest with the highest number, until the owner throws it away."""
        if self.state.pop("film", None):
            self._keep()
        if not self.has(FILM):
            return
        k = max((int(m[1] or 1) for n in os.listdir(self.path) if (m := re.fullmatch(r"film \(older version(?: (\d+))?\)\.mp4", n))), default=0) + 1
        if k > 1 and os.path.lexists(before := self.at(f"film (older version{f' {k - 1}' if k > 2 else ''}).mp4")):       # not when he gave a copy such a name himself
            last = os.lstat(before)
            if stat.S_ISREG(last.st_mode) and not last.st_size:             # a name that was taken by a run that died before the film got it
                k -= 1
                return os.replace(self.at(FILM), self.at(f"film (older version{f' {k}' if k > 1 else ''}).mp4"))
        while True:
            name = self.at(f"film (older version{f' {k}' if k > 1 else ''}).mp4")
            try:
                os.close(os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY))       # take the name, only if nothing at all has it
                break
            except FileExistsError:
                k += 1
        os.replace(self.at(FILM), name)

    def _keep(self) -> None:
        publish(self.at("state.json"), json.dumps(self.state, ensure_ascii=False, indent=1) + "\n")

    def copy(self, src: str, name: str) -> None:
        """A copy that gets its name only when it is whole."""
        part = self.at(name + ".part")
        os.makedirs(os.path.dirname(part), exist_ok=True)
        try:
            shutil.copyfile(src, part)
            os.replace(part, self.at(name))
        finally:
            if os.path.exists(part):
                os.unlink(part)

    def hashes(self, step: str) -> dict:
        return self.state[step]["files"]

    # ---- what the owner said
    def answers(self) -> list[dict]:
        return self.read("answers.json") if self.has("answers.json") else []

    def answer(self, what: str, shown, words: str, **more) -> None:
        if not words.strip():
            raise ValueError("his own words are needed: a yes is never filled in for him")
        new = {"what": what, "shown": digest(shown), "words": words.strip(), **more}
        last = next((a for a in reversed(self.answers()) if a["what"] == what), {})
        if {k: v for k, v in last.items() if k != "on"} != new:         # a command given again, after a run that died, is one answer
            self.write("answers.json", self.answers() + [{**new, "on": datetime.date.today().isoformat()}])

    def yes(self, what: str, shown) -> dict | None:
        """His last yes to exactly this, or None."""
        return next((a for a in reversed(self.answers()) if a["what"] == what and a["shown"] == digest(shown)), None)
