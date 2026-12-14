"""Weighted evaluation with evidence requirements, to resist score inflation."""
from __future__ import annotations
from dataclasses import dataclass, field

WEIGHTS = {
    "character_anatomy": 0.15, "animation_naturalness": 0.15, "facial_acting": 0.15,
    "visual_realism": 0.10, "physical_interaction": 0.10, "cinematography": 0.10,
    "lighting_rendering": 0.10, "emotional_impact": 0.05, "temporal_consistency": 0.05, "sound_design": 0.05,
}


@dataclass
class Defect:
    t: float
    category: str
    note: str
    severity: int = 2  # 1 minor, 2 noticeable, 3 breaks the shot


@dataclass
class Evaluation:
    take: str
    scores: dict
    defects: list[Defect] = field(default_factory=list)
    inspected_frames: int = 0

    def validate(self) -> list[str]:
        errs = []
        if set(self.scores) != set(WEIGHTS):
            errs.append(f"categories must be exactly {sorted(WEIGHTS)}")
        for k, v in self.scores.items():
            if not 0 <= v <= 10:
                errs.append(f"{k} out of range")
            cats = [d for d in self.defects if d.category == k]
            worst = max((d.severity for d in cats), default=0)
            # A noticeable defect caps the category at 8, a shot-breaking one at 6.
            cap = {0: 10, 1: 9.5, 2: 8, 3: 6}[worst]
            if v > cap:
                errs.append(f"{k}={v} exceeds cap {cap} implied by its defects")
            if v >= 9 and not cats and self.inspected_frames < 48:
                errs.append(f"{k}={v} claims near-perfection without frame-level inspection")
        if self.inspected_frames < 24:
            errs.append("fewer than 24 frames inspected; score is not evidence-based")
        return errs

    @property
    def total(self) -> float:
        return round(sum(WEIGHTS[k] * v for k, v in self.scores.items()), 2)
