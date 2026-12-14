"""Budget ledger and checkpoints.

Every render, cache hit and check is recorded with its cost. Before a render the ledger
refuses work that would exceed the attempts allowed per shot, the render-time allowance
for the tier, or the deadline (estimated from the seconds per frame measured so far).
The file is rewritten after each record, so an interrupted run resumes from it.
"""
from __future__ import annotations
import json, os, time


class BudgetExceeded(RuntimeError):
    pass


class Ledger:
    def __init__(self, path: str, budget: dict | None = None, clock=time.time):
        self.path, self.clock = path, clock
        self.data = {"budget": budget or {}, "started": clock(), "entries": [], "checkpoints": {}}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = json.load(f)
            self.data.update({k: old[k] for k in ("started", "entries", "checkpoints") if k in old})
            if budget is not None:
                self.data["budget"] = budget
            elif "budget" in old:        # opened only to read or record: keep the stored budget
                self.data["budget"] = old["budget"]

    @property
    def budget(self) -> dict:
        return self.data["budget"]

    def renders(self, tier: str | None = None, cache: tuple[str, ...] = ("miss",)) -> list[dict]:
        return [e for e in self.data["entries"] if e.get("stage") == "render" and e.get("cache") in cache
                and (tier is None or e.get("tier") == tier)]

    def attempts(self, shot: str, tier: str) -> int:
        # each distinct finished render, plus every failed one: a scene that keeps crashing
        # uses up its attempts instead of retrying for ever
        done = {e["key"] for e in self.renders(tier) if e["shot"] == shot}
        return len(done) + sum(1 for e in self.renders(tier, ("failed",)) if e["shot"] == shot)

    def render_seconds(self, tier: str | None = None) -> float:
        # time spent, failed renders included
        return round(sum(e["seconds"] for e in self.renders(tier, ("miss", "failed"))), 3)

    def seconds_per_frame(self, tier: str) -> float | None:
        r = self.renders(tier)   # finished renders only: a failure stops part way
        frames = sum(e["frames"] for e in r)
        return sum(e["seconds"] for e in r) / frames if frames else None

    def allow(self, shot: str, tier: str, key: str, frames: int) -> None:
        b = self.budget
        # The same render again (e.g. a deleted cache file) is not a new attempt, but it
        # still takes time, so the allowance and the deadline apply to it.
        cap = b.get("max_attempts_per_shot")
        again = any(e["key"] == key for e in self.renders(tier))
        if cap is not None and not again and self.attempts(shot, tier) >= cap:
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
        if hours is not None and spf is not None:
            left = self.data["started"] + hours * 3600 - self.clock()
            need = spf * frames
            if need > left:
                raise BudgetExceeded(f"{shot}: about {need:.0f}s of {tier} rendering left but {max(0, left):.0f}s to the deadline")

    def record(self, stage: str, **fields) -> dict:
        e = {"stage": stage, "at": round(self.clock(), 3), **fields}
        self.data["entries"].append(e)
        self.save()
        return e

    def checkpoint(self, name: str, data) -> None:
        self.data["checkpoints"][name] = data
        self.save()

    def save(self) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

    def summary(self) -> dict:
        out = {"render_seconds": {}, "renders": {}, "cache_hits": {}, "failed": {}}
        names = {"miss": "renders", "hit": "cache_hits", "failed": "failed"}
        for e in self.data["entries"]:
            if e.get("stage") != "render":
                continue
            t = e["tier"]
            key = names[e["cache"]]
            out[key][t] = out[key].get(t, 0) + 1
        for t in set(out["renders"]) | set(out["failed"]):
            out["render_seconds"][t] = self.render_seconds(t)
        return out
