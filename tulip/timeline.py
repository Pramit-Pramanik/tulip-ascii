"""Cue times are seconds in the original cut. Stretch them together at playback."""

from dataclasses import dataclass
from math import radians, sin

DURATION = 25
STEM = (.45, 7)
LEAVES = ((3, 7.6), (4.1, 8.1))
BUD = (7, 10)
PETALS = ((10, 16.2), (12.2, 18.1), (10.85, 17.1), (12.75, 18.9),
          (10.4, 16.6), (11.8, 18.45))
SETTLE = (17, 19)
ORBIT = (7, 23.6)
REVEAL = (16, 23.6)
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
    breeze: float
    flutter: float
    yaw: float
    elevation: float


def pose(t):
    # The leaves lag the stem. Both settle as the flower comes to rest.
    wind = ease(t, 2, 7) * (1 - .78 * ease(t, 18, 23))
    sway = wind * (.012 * sin(t * 1.08) + .004 * sin(t * 1.76))
    breeze = wind * sin(t * 1.08 - .68)
    flutter = ease(t, 11, 16) * wind * sin(2.03 * t)
    arc = ease(t, *ORBIT)
    reveal = ease(t, *REVEAL)
    yaw = radians(-24 + 43 * arc + 25 * reveal)
    elevation = radians(8 + 12 * arc + 3 * reveal)
    return Pose(ease(t, *STEM), tuple(ease(t, *cue) for cue in LEAVES),
                ease(t, *BUD), tuple(ease(t, *cue) for cue in PETALS),
                sway, ease(t, .15, 1.5) * (1 - ease(t, *FADE)), breeze, flutter, yaw, elevation)


def frame_count(duration, fps):
    return max(1, round(fps * duration))


def frame_time(index, duration, fps):
    """Map an integer playback or export frame to the original cut."""
    return DURATION * (index / fps) / duration
