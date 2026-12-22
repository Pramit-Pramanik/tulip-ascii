"""Project world units onto a fixed grid of rectangular cells."""

import numpy as np

from .geometry import NECK, blossom, foliage, stamens
from .timeline import SETTLE, ease, pose

RAMP = np.frombuffer(b" .:;+xoOX#%@", dtype=np.uint8)


# Columns, rows and pixel cell size. Both players use the same projection.
FORMATS = {
    "film": (160, 45, (12, 24)),
    "hd": (320, 90, (6, 12)),
    "portrait": (180, 160, (6, 12)),
    "preview": (144, 45, (5, 9)),
}


BG = np.array([8, 9, 11])
GREEN = ("234936", "4E8D61", "A4D491")
THEMES = {
    "coral": (GREEN, ("77253E", "EF718F", "FFD4CF")),
    "ruby": (GREEN, ("63132B", "DF3347", "FFCC83")),
    "moonlight": (("213F46", "518880", "B3E9CD"), ("494063", "ADA1DC", "F2EDFF")),
}


def palette(theme, monochrome):
    if monochrome:
        return np.full((1024, 3), 238.)
    lut = []
    for stops in (*THEMES[theme], ("D9C6A6",) * 3, ("73332F", "CF8246", "FFE19A")):
        colors = np.array([list(bytes.fromhex(s)) for s in stops])
        lut.append(np.vstack([np.interp(np.arange(256), [0, 125, 255], channel)
                              for channel in colors.T]).T)
    return np.vstack(lut)


def camera(x, y, z, yaw, elevation):
    """Orbit the neck and use a long lens to keep the near petals in proportion."""
    c, s = float(np.cos(yaw)), float(np.sin(yaw))
    horizontal, depth = c * x + s * z, c * z - s * x
    zoom = 1 / (1 - depth / 4)
    return horizontal * zoom, NECK + (y - NECK - depth * float(np.tan(elevation))) * zoom, depth


class Grid:
    def __init__(self, width, height, aspect=2, theme="coral", monochrome=False, seed=7):
        self.width, self.height = width, height
        self.scale = min(height, width / (aspect * .61))
        self.aspect = aspect
        self.palette = palette(theme, monochrome)
        self.monochrome = monochrome
        self.specks = np.random.default_rng(seed).random((16, 3))
        self.depth = np.zeros(4 * height * width, dtype=np.int32)
        n = max(24, int(self.scale * 1.85))
        self.u = np.linspace(0, 1, n, dtype=np.float32)[:, None]
        self.v = np.linspace(-1, 1, n + 1, dtype=np.float32)

    def project(self, x, y, samples=1):
        col = np.floor(samples * (self.width / 2 + self.scale * self.aspect * x))
        row = samples * self.height - 1 - np.floor(samples * self.scale * y)
        return row.astype(int), col.astype(int)

    def draw(self, surfaces, view=None):
        self.depth.fill(0)
        for x, y, z, light, material in surfaces:
            if view:
                x, y, z = camera(x, y, z, view.yaw, view.elevation)
            row, col = self.project(x, y, 2)
            # Keep depth and its winning shade together, including ties.
            depth = ((1 + z) * 100000).astype(np.int32)
            shade = (np.clip(light, .01, 1) * 255).astype(np.int32)
            packed = (depth << 10) | (material << 8) | shade
            index, values = np.broadcast_arrays(row * (2 * self.width) + col, packed)
            # Clip the stem below ground without letting a negative row wrap.
            valid = (row >= 0) & (row < 2 * self.height) & (col >= 0) & (col < 2 * self.width)
            if not valid.all():
                index, values = index[valid], values[valid]
            np.maximum.at(self.depth, index, values)
        # Resolve four independent depth samples. Coverage dims the edge ink.
        sub = self.depth.reshape(self.height, 2, self.width, 2)
        count = np.count_nonzero(sub, axis=(1, 3))
        shade = (sub & 255).sum(axis=(1, 3)) // np.maximum(1, count)
        self.cells = (sub.max(axis=(1, 3)) & 768) | shade
        self.coverage = count * .25

    def text(self):
        return "\n".join(line.tobytes().decode("ascii") for line in self.chars)

    def render(self, seconds):
        p = pose(seconds)

        def surfaces():
            if p.stem:
                yield from foliage(self.u, self.v[::3], p)
            if p.bud:
                yield from blossom(self.u, self.v, p)
                yield from stamens(self.u, self.v[::5], p)

        self.draw(surfaces(), p)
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
        gleam = (self.cells >> 8) == 2
        fade = p.opacity * np.sqrt(self.coverage) if self.monochrome else float(p.opacity > 0)
        index = np.ceil(intensity * (fade * (len(RAMP) - 1) / 255)).astype(int)
        index[gleam] = np.ceil(intensity[gleam] * p.opacity / 65).astype(int)
        self.chars = RAMP[index]
        strength = p.opacity * np.where(gleam, intensity / 255, self.coverage)
        self.rgb = (BG + strength[..., None] * (self.palette[self.cells] - BG)).astype(np.uint8)
        self.rgb[index == 0] = BG
        return self
