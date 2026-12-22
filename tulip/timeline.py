"""Cue times are seconds in the original cut. Stretch them together at playback."""

from dataclasses import dataclass
from math import sin

DURATION = 25
STEM = (.45, 7)
LEAVES = ((3, 7.6), (4.1, 8.1))
BUD = (7, 10)
PETALS = ((10, 17.4), (11.5, 18.2), (10.6, 18), (12, 19),
          (10.3, 17), (11.8, 18.7))
SETTLE = (17, 19)
FADE = (23.3, 24.8)
STILL = 21


def ease(t, start, end):
    a = min(1., max(0., (t - start) / (end - start)))
    return a * a * (3 - 2 * a)


@dataclass(frozen=True)
class Pose:
    stem: float
    leaves: tuple
    bud: float
    petals: tuple
    sway: float
    opacity: float


def pose(t):
    sway = .004 * ease(t, *SETTLE) * sin((t - 19) * 1.25)
    return Pose(ease(t, *STEM), tuple(ease(t, *cue) for cue in LEAVES),
                ease(t, *BUD), tuple(ease(t, *cue) for cue in PETALS),
                sway, ease(t, .15, 1.5) * (1 - ease(t, *FADE)))
