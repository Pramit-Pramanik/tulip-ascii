"""Rasterize just the occupied cells, with a cached mask per printable glyph."""

import subprocess
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .renderer import BG, RAMP, Grid
from .timeline import DURATION, STILL


@lru_cache(maxsize=4)
def masks(w, h):
    for name in ("consolab.ttf", "DejaVuSansMono-Bold.ttf", "consola.ttf", "Menlo.ttc"):
        try:
            font = ImageFont.truetype(name, h - 1)
            break
        except OSError:
            pass
    else:
        raise RuntimeError("Install DejaVu Sans Mono, Consolas or Menlo to export.")
    tiles = np.zeros((128, h, w, 1), dtype=np.int16)
    for code in RAMP:
        tile = Image.new("L", (w, h))
        ImageDraw.Draw(tile).text((w / 2, h / 2), chr(code), 255, font, anchor="mm")
        tiles[code, :, :, 0] = np.rint(255 * (np.asarray(tile) / 255.)**.78)
    return tiles


def pixels(grid, cell):
    w, h = cell
    out = np.empty((grid.height, h, grid.width, w, 3), np.uint8)
    for channel, value in enumerate(BG):
        out[..., channel].fill(value)
    rows, cols = np.nonzero(grid.chars != 32)
    mask = masks(w, h)[grid.chars[rows, cols]]
    ink = grid.rgb[rows, cols, None, None, :].astype(np.int32) - BG.astype(np.int32)
    out[rows, :, cols] = BG.astype(np.int32) + (ink * mask + 127) // 255
    return out.reshape(grid.height * h, grid.width * w, 3)


def raster(grid, cell=(6, 12)):
    return Image.fromarray(pixels(grid, cell))


def timestamps(duration, fps):
    for i in range(max(1, round(fps * duration))):
        yield DURATION * (i / fps) / duration


def encode(path, frames, fps, size):
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-n", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", size, "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
        "-maxrate", "5600k", "-bufsize", "6400k", "-threads", "4",
        "-movflags", "+faststart", str(path.absolute()),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        with encoder.stdin as pipe:
            for frame in frames:
                pipe.write(frame)
    if encoder.returncode:
        raise RuntimeError(f"FFmpeg exited with status {encoder.returncode}")


def export(kind, duration, fps, theme, monochrome, output_dir="out"):
    preview = kind == "gif"
    filenames = {"png": "tulip.png", "video": "tulip.mp4",
                 "vertical": "tulip-vertical.mp4", "gif": "preview.gif"}
    path = Path(output_dir) / filenames[kind]
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.exists():
        raise FileExistsError(f"Move {path} before exporting again.")
    cell = (5, 9) if preview else (6, 12)
    w, h = (144, 45) if preview else (320, 90)
    if kind == "vertical":
        w, h = 180, 160
    grid = Grid(w, h, cell[1] / cell[0], theme, monochrome)
    times = timestamps(duration, fps)
    if kind == "png":
        still = raster(grid.render(STILL), cell)
        with path.open("xb") as output:
            still.save(output, format="PNG")
    elif preview:
        # One palette prevents changing colors on otherwise stationary glyphs.
        palette = raster(grid.render(STILL), cell).quantize(128)
        frames = (raster(grid.render(t), cell) for t in times)
        indexed = (im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames)
        count = max(1, round(fps * duration))
        delays = [round(i * 100 / fps) * 10 for i in range(count + 1)]
        first = next(indexed)
        with path.open("xb") as output:
            first.save(output, format="GIF", save_all=True, append_images=indexed,
                       loop=0, duration=np.diff(delays).tolist(), optimize=True)
    else:
        frames = (pixels(grid.render(t), cell) for t in times)
        encode(path, frames, fps, f"{w * cell[0]}x{h * cell[1]}")
    return path
