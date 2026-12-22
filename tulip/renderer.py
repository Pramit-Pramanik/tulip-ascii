"""Project world units onto a fixed grid of rectangular cells."""

import numpy as np

from .geometry import blossom, foliage
from .timeline import pose

RAMP = np.frombuffer(b" .:-=+*#%@", dtype=np.uint8)


class Grid:
    def __init__(self, width, height, aspect=2):
        self.width, self.height = width, height
        self.scale = min(height, width / (aspect * .61))
        self.aspect = aspect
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
        self.chars = RAMP[1 + (self.cells & 255) * 8 // 255]
        self.chars[self.depth.reshape(self.cells.shape) == 0] = 32

    def text(self):
        return "\n".join(line.tobytes().decode("ascii") for line in self.chars)

    def render(self, seconds):
        p = pose(seconds)

        def surfaces():
            if p.stem:
                yield from foliage(self.u, self.v, p.stem, p.leaves, p.sway)
            if p.bud:
                yield from blossom(self.u, self.v, p.bud, p.petals, p.sway)

        self.draw(surfaces())
        if not p.opacity:
            self.chars.fill(32)
        return self
