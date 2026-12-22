"""Project world units onto a fixed grid of rectangular cells."""

import numpy as np

RAMP = np.frombuffer(b" .:-=+*#%@", dtype=np.uint8)


class Grid:
    def __init__(self, width, height, aspect=2):
        self.width, self.height = width, height
        self.scale = min(height, width / (aspect * .61))
        self.aspect = aspect
        self.cells = np.zeros((height, width), dtype=np.uint8)

    def project(self, x, y):
        col = np.floor(self.width / 2 + self.scale * self.aspect * x)
        row = self.height - 1 - np.floor(self.scale * y)
        return row.astype(int), col.astype(int)

    def text(self):
        return "\n".join(line.tobytes().decode("ascii") for line in RAMP[self.cells])
