"""Offline concept, calibration and release experiments. Never publishes or renders."""
import math
import random
import statistics

FORMATS = ("consequence", "decision", "reversal")


def showings(problem, action, evidence, seed):
    if not all(x.strip() for x in (problem,action,evidence)):
        raise ValueError("All three verified beats required")
    shots = [
        [("macro",problem),("tracking",action),("locked proof",evidence)],
        [("overhead choice",action),("close detail",problem),("split comparison",evidence)],
        [("result first",evidence),("rewind",problem),("single take",action)]]
    order = list(range(3))
    random.Random(seed).shuffle(order)
    public, key = {}, {}
    for letter,i in zip("ABC",order):
        public[letter] = [dict(start_s=t, camera=c, fact=f)
                          for t,(c,f) in zip((0,3,10),shots[i])]
        key[letter] = FORMATS[i]
    return public,key


def rank(ballots):
    if len(ballots)<3 or any(sorted(b)!=list("ABC") for b in ballots):
        raise ValueError("Need at least three complete rankings")
    points={k:sum(2-b.index(k) for b in ballots) for k in "ABC"}
    best=[k for k,v in points.items() if v==max(points.values())]
    return dict(points=points, winner=best[0] if len(best)==1 else None)


def calibrate(score, seed=42, rounds=4):
    """Bounded black-box search over four continuous renderer multipliers."""
    rng=random.Random(seed)
    keys=("key_light","camera_speed","contrast","roughness")
    best=dict.fromkeys(keys,1.)
    def evaluate(p):
        value=score(p.copy())
        if not math.isfinite(value):
            raise ValueError("Nonfinite score")
        return value
    value=evaluate(best)
    history=[(value,best)]
    for r in range(rounds):
        center=best
        for _ in range(6):
            p={k:max(.75,min(1.25,rng.gauss(center[k],.12/(r+1)))) for k in keys}
            quality=evaluate(p)
            history.append((quality,p))
            if quality>value:
                best,value=p,quality
    return best,history


def learn(rows):
    """Same audience, distribution window and hold time. Treat leads as primary."""
    seen=set()
    groups={}
    for row in rows:
        if row["id"] in seen or row["format"] not in FORMATS:
            raise ValueError("Repeated release or unknown format")
        seen.add(row["id"])
        views,held,follows,leads=(row[k] for k in ("views","held","follows","qualified"))
        if any(type(x) is not int or x<0 for x in (views,held,follows,leads)) or held>views or not views:
            raise ValueError("Invalid release counts")
        groups.setdefault(row["format"],[]).append((1000*leads/views,held/views,1000*follows/views))
    report=[]
    for k,values in groups.items():
        if len(values)>=2:
            report.append((tuple(map(statistics.median,zip(*values))),k))
    return sorted(report,reverse=True)
