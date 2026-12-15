"""Budget ledger and checkpoints.

Every render, cache hit and check is recorded with its cost. Before a render the ledger
refuses it once the shot has used the attempts it is allowed, or when it would exceed the
render-time allowance for the tier, or the deadline. A deadline that has passed refuses every render; otherwise
the time a render will take is estimated from the seconds per frame measured so far, so
these limits hold for the estimate, not as a hard stop on a render already running.
The file is rewritten after each record, so an interrupted run resumes from it. Several runs
may share one work folder (two cuts, or a cut and a check): each write re-reads the file under
a lock and adds to it, and each budget check reads it first, so no run loses another's
entries or spends attempts another run has already used.
"""
from __future__ import annotations
import contextlib, json, os, sys, time

try:
    import fcntl
except ImportError:  # Windows: no lock between runs; one run per work folder
    fcntl = None


class BudgetExceeded(RuntimeError):
    pass


@contextlib.contextmanager
def locked(path: str, busy: str | None = None):
    """Hold an exclusive lock on path (a lock file) for the block, waiting for any other
    holder. busy, if given, is printed when the wait starts."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a") as lock:
        if fcntl:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if busy:
                    print(busy, file=sys.stderr, flush=True)
                fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if fcntl:
                fcntl.flock(lock, fcntl.LOCK_UN)


class Ledger:
    """A run opened with a budget holds to it; the file keeps the budget declared last, which
    a run opened without one uses. The deadline counts from the earliest time any run that
    wrote to the ledger opened it, so a run opened later cannot move it."""

    def __init__(self, path: str, budget: dict | None = None, clock=time.time):
        self.path, self.clock, self.own = path, clock, budget
        self.data = {"budget": budget or {}, "started": clock(), "entries": [], "checkpoints": {}}
        if budget is None:
            self._refresh()
            return
        with self._locked():   # declare the budget, and start the clock if this run is the first
            self._refresh()
            self.data["budget"] = budget
            self._write()

    @property
    def budget(self) -> dict:
        return self.own if self.own is not None else self.data["budget"]

    def renders(self, tier: str | None = None, cache: tuple[str, ...] = ("miss",)) -> list[dict]:
        return [e for e in self.data["entries"] if e.get("stage") == "render" and e.get("cache") in cache
                and (tier is None or e.get("tier") == tier)]

    def unpublished(self) -> set[str]:
        """Runs whose render finished (its time is recorded) but whose files could not be put
        in place: they left no cache entry, so each is a failed render, not a finished one."""
        return {e["run"] for e in self.renders(None, ("failed",)) if e.get("reason") == "not published" and e.get("run")}

    def finished(self, tier: str | None = None) -> list[dict]:
        gone = self.unpublished()
        return [e for e in self.renders(tier) if e.get("run") is None or e["run"] not in gone]

    def attempts(self, shot: str, tier: str) -> int:
        # each distinct finished render, plus every failed one: a scene that keeps crashing
        # uses up its attempts instead of retrying for ever
        done = {e["key"] for e in self.finished(tier) if e["shot"] == shot}
        return len(done) + sum(1 for e in self.renders(tier, ("failed",)) if e["shot"] == shot)

    def render_seconds(self, tier: str | None = None) -> float:
        # time spent, failed renders included
        return round(sum(e["seconds"] for e in self.renders(tier, ("miss", "failed"))), 3)

    def seconds_per_frame(self, tier: str) -> float | None:
        r = self.renders(tier)   # finished renders only: a failure stops part way
        frames = sum(e["frames"] for e in r)
        return sum(e["seconds"] for e in r) / frames if frames else None

    def allow(self, shot: str, tier: str, key: str, frames: int) -> None:
        self._refresh()
        b = self.budget
        # Any render can fail, and a failure is an attempt, so none starts once the shot has no
        # attempt left: not even the same render again (a deleted cache file), which costs no
        # attempt when it succeeds, since attempts count distinct finished renders. It still
        # takes time, so the allowance and the deadline apply to it.
        cap = b.get("max_attempts_per_shot")
        if cap is not None and self.attempts(shot, tier) >= cap:
            raise BudgetExceeded(f"{shot}: {cap} {tier} attempts already used")
        spf = self.seconds_per_frame(tier)
        limit = (b.get("max_render_seconds") or {}).get(tier)
        if limit is not None:
            spent = self.render_seconds(tier)
            need = spf * frames if spf is not None else 0.0   # no estimate before the first render
            if spent >= limit or spent + need > limit:
                raise BudgetExceeded(f"{shot}: about {need:.0f}s of {tier} rendering would pass the "
                                     f"{limit}s allowance ({spent:.0f}s spent)")
        hours = b.get("deadline_hours")
        if hours is not None:
            left = self.data["started"] + hours * 3600 - self.clock()
            if left <= 0:
                raise BudgetExceeded(f"{shot}: the {hours} h deadline has passed")
            # the time a render will take is an estimate from the renders so far, not a limit on it
            if spf is not None and spf * frames > left:
                raise BudgetExceeded(f"{shot}: about {spf * frames:.0f}s of {tier} rendering left but {left:.0f}s to the deadline")

    def turn(self):
        """Hold the ledger's render turn for the block: the caller checks for a render it can
        reuse, then calls allow(), renders and records inside. Runs sharing this ledger take
        turns, so two cannot both pass the check and then both spend the last of an allowance,
        and a run that waited sees the other's render before the budget is checked."""
        return locked(self.path + ".render.lock", f"another render is using {self.path}: waiting for it")

    @contextlib.contextmanager
    def reserve(self, shot: str, tier: str, key: str, frames: int):
        """turn() and allow() together, for a render with nothing to reuse."""
        with self.turn():
            self.allow(shot, tier, key, frames)
            yield

    def record(self, stage: str, **fields) -> dict:
        e = {"stage": stage, "at": round(self.clock(), 3), **fields}
        with self._locked():
            self._refresh()
            self.data["entries"].append(e)
            self._write()
        return e

    def checkpoint(self, name: str, data) -> None:
        with self._locked():
            self._refresh()
            self.data["checkpoints"][name] = data
            self._write()

    def _locked(self):
        return locked(self.path + ".lock")

    def _refresh(self) -> None:
        # the file holds every run's entries; it is replaced whole, so a read never sees half a write
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                old = json.load(f)
            self.data["entries"] = old.get("entries", [])
            self.data["checkpoints"] = old.get("checkpoints", {})
            self.data["budget"] = old.get("budget", {})
            self.data["started"] = min(self.data["started"], old.get("started", self.data["started"]))

    def _write(self) -> None:
        tmp = f"{self.path}.{os.getpid()}.{id(self)}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

    def summary(self) -> dict:
        out = {"render_seconds": {}, "renders": {}, "cache_hits": {}, "failed": {}}
        names = {"miss": "renders", "hit": "cache_hits", "failed": "failed"}
        gone = self.unpublished()
        for e in self.data["entries"]:
            if e.get("stage") != "render" or (e["cache"] == "miss" and e.get("run") in gone):
                continue
            t = e["tier"]
            key = names[e["cache"]]
            out[key][t] = out[key].get(t, 0) + 1
        for t in set(out["renders"]) | set(out["failed"]):
            out["render_seconds"][t] = self.render_seconds(t)
        return out
