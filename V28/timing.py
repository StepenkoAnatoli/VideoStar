"""The dial advances one physical index per audible click."""

CLICKS = (
    0.20,
    0.44,
    0.65,
    0.82,
    0.98,
    1.13,
    1.28,
    1.43,
    1.59,
    1.78,
    2.00,
    2.24,
    2.55,
    2.97,
)


def detent(t):
    return sum(t >= c for c in CLICKS)
