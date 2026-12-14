"""Production data model. Everything a film needs is data, never engine code."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
import json

FORMATS = {
    "cinematic": {"aspect": "16:9", "width": 1920, "height": 1080},
    "short": {"aspect": "9:16", "width": 1080, "height": 1920},
    "square": {"aspect": "1:1", "width": 1080, "height": 1080},
}


@dataclass
class Character:
    name: str
    description: str
    wardrobe: str = ""


@dataclass
class Beat:
    start: float
    end: float
    action: str
    sound: list[str] = field(default_factory=list)
    emotion: str = ""

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class Shot:
    id: str
    duration: float
    beats: list[Beat]
    camera: str = ""
    lens: str = ""
    lighting: str = ""
    continuous: bool = True


@dataclass
class Production:
    title: str
    logline: str
    style: str
    format: str = "cinematic"
    fps: int = 24
    characters: list[Character] = field(default_factory=list)
    environment: str = ""
    props: list[str] = field(default_factory=list)
    shots: list[Shot] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)

    @property
    def size(self) -> tuple[int, int]:
        f = FORMATS[self.format]
        return f["width"], f["height"]

    def validate(self) -> list[str]:
        """Return a list of problems; an empty list means the plan is renderable."""
        errs = []
        if self.format not in FORMATS:
            errs.append(f"unknown format {self.format}")
        if not self.shots:
            errs.append("no shots")
        if self.fps < 24:
            errs.append("fps below 24")
        for s in self.shots:
            if not s.beats:
                errs.append(f"{s.id}: no beats")
                continue
            t = 0.0
            for b in s.beats:
                if abs(b.start - t) > 1e-6:
                    errs.append(f"{s.id}: gap or overlap at {b.start:.2f}s")
                if b.end <= b.start:
                    errs.append(f"{s.id}: empty beat at {b.start:.2f}s")
                t = b.end
            if abs(t - s.duration) > 1e-6:
                errs.append(f"{s.id}: beats end at {t:.2f}s, shot is {s.duration:.2f}s")
        return errs

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)

    @classmethod
    def from_dict(cls, d: dict) -> "Production":
        import dataclasses
        known = {f.name for f in dataclasses.fields(cls)}
        d = {k: v for k, v in d.items() if k in known}
        d["characters"] = [Character(**c) for c in d.get("characters", [])]
        d["shots"] = [Shot(**{**s, "beats": [Beat(**b) for b in s["beats"]]}) for s in d.get("shots", [])]
        return cls(**d)

    @classmethod
    def load(cls, path: str) -> "Production":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
