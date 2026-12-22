"""Project world units onto a fixed grid of rectangular cells."""

import numpy as np

from .geometry import blossom, foliage
from .timeline import SETTLE, ease, pose

RAMP = np.frombuffer(b" .:;+x*oO#%@", dtype=np.uint8)


BG = np.array([8, 9, 11])
GREEN = ("234936", "4E8D61", "A4D491")
THEMES = {
    "coral": (GREEN, ("77253E", "EF718F", "FFD4CF")),
    "ruby": (GREEN, ("63132B", "DF3347", "FFCC83")),
    "moonlight": (("213F46", "518880", "B3E9CD"), ("494063", "ADA1DC", "F2EDFF")),
}


def palette(theme, monochrome):
    if monochrome:
        return np.full((768, 3), 238.)
    lut = []
    for stops in (*THEMES[theme], ("D9C6A6",) * 3):
        colors = np.array([list(bytes.fromhex(s)) for s in stops])
        lut.append(np.vstack([np.interp(np.arange(256), [0, 125, 255], channel)
                              for channel in colors.T]).T)
    return np.vstack(lut)


class Grid:
    def __init__(self, width, height, aspect=2, theme="coral", monochrome=False, seed=7):
        self.width, self.height = width, height
        self.scale = min(height, width / (aspect * .61))
        self.aspect = aspect
        self.palette = palette(theme, monochrome)
        self.specks = np.random.default_rng(seed).random((23, 3))
        self.depth = np.zeros(height * width, dtype=np.int64)
        n = max(24, int(self.scale * 2))
        self.u = np.linspace(0, 1, n, dtype=np.float32)[:, None]
        self.v = np.linspace(-1, 1, n + 1, dtype=np.float32)

    def project(self, x, y):
        col = np.floor(self.width / 2 + self.scale * self.aspect * x)
        row = self.height - 1 - np.floor(self.scale * y)
        return row.astype(int), col.astype(int)

    def draw(self, surfaces):
        self.depth.fill(0)
        for x, y, z, light, material in surfaces:
            row, col = self.project(x, y)
            # Keep depth and its winning shade together, including ties.
            depth = ((1 + z) * 100000).astype(np.int64)
            shade = (np.clip(light, .01, 1) * 255).astype(np.int64)
            packed = (depth << 10) | (material << 8) | shade
            index, values = np.broadcast_arrays(row * self.width + col, packed)
            np.maximum.at(self.depth, index, values)
        self.cells = (self.depth & 1023).reshape(self.height, self.width)

    def text(self):
        return "\n".join(line.tobytes().decode("ascii") for line in self.chars)

    def render(self, seconds):
        p = pose(seconds)

        def surfaces():
            if p.stem:
                yield from foliage(self.u, self.v, p.stem, p.leaves, p.sway)
            if p.bud:
                yield from blossom(self.u, self.v, p.bud, p.petals, p.sway, .14 * np.sin(seconds * .79))

        self.draw(surfaces())
        for i, (a, b, phase) in enumerate(self.specks):
            if i < 7:
                x, y = .15 * (a - .5), .065 * b
                power = (1 - ease(seconds, 1.6, 3.2)) * .38
            else:
                x, y = .84 * (a - .5), .15 + .76 * b
                power = ease(seconds, *SETTLE) * .48
            row, col = self.project(x, y)
            if 0 <= col < self.width and self.cells[row, col] == 0:
                strength = power * (.7 + .3 * np.sin(phase * 6 + seconds * 1.3))
                self.cells[row, col] = 512 + int(strength * 255)
        intensity = self.cells & 255
        gleam = self.cells >= 512
        index = np.ceil(intensity * (p.opacity * (len(RAMP) - 1) / 255)).astype(int)
        index[gleam] = np.minimum(index[gleam], 2)
        self.chars = RAMP[index]
        strength = p.opacity * np.where(gleam, intensity / 255, 1)
        self.rgb = (BG + strength[..., None] * (self.palette[self.cells] - BG)).astype(np.uint8)
        self.rgb[index == 0] = BG
        return self
