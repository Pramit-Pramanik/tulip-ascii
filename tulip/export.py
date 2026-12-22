"""Rasterize just the occupied cells, with a cached mask per printable glyph."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .renderer import BG, RAMP


@lru_cache(maxsize=4)
def masks(w, h):
    for name in ("DejaVuSansMono.ttf", "consola.ttf", "Menlo.ttc"):
        try:
            font = ImageFont.truetype(name, h - 1)
            break
        except OSError:
            pass
    else:
        raise RuntimeError("Install DejaVu Sans Mono, Consolas or Menlo to export.")
    tiles = np.zeros((128, h, w, 1), dtype=np.int32)
    for code in RAMP:
        tile = Image.new("L", (w, h))
        ImageDraw.Draw(tile).text((w / 2, h / 2 - 1), chr(code), 255, font, anchor="mm")
        tiles[code, :, :, 0] = np.asarray(tile)
    return tiles


def raster(grid, cell=(8, 15)):
    w, h = cell
    out = np.empty((grid.height, h, grid.width, w, 3), np.uint8)
    out[:] = BG
    rows, cols = np.nonzero(grid.chars != 32)
    mask = masks(w, h)[grid.chars[rows, cols]]
    ink = grid.rgb[rows, cols, None, None, :] - BG
    out[rows, :, cols] = BG + (ink * mask + 127) // 255
    return Image.fromarray(out.reshape(grid.height * h, grid.width * w, 3))
