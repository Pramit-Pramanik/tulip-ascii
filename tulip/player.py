"""Terminal transport and ANSI display. Leave the last row and column unused."""

from contextlib import contextmanager
from dataclasses import dataclass
import os
import shutil
import sys
import time

import numpy as np

from .renderer import FORMATS, Grid
from .timeline import STILL, frame_count, frame_time


@dataclass
class Transport:
    duration: float
    loop: bool
    elapsed: float = 0
    paused: bool = False

    def step(self, dt, key=""):
        if key in ("q", "Q", "\x1b"):
            return False
        if key in ("r", "R"):
            self.elapsed, self.paused = 0, False
        else:
            if not self.paused:
                self.elapsed += dt
            if key == " ":
                self.paused = not self.paused
        if self.loop:
            self.elapsed %= self.duration
        return self.elapsed < self.duration


@contextmanager
def terminal():
    if os.name == "nt":
        import ctypes
        import msvcrt
        api = ctypes.windll.kernel32
        handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdout.fileno()))
        mode = ctypes.c_uint()
        if not api.GetConsoleMode(handle, ctypes.byref(mode)):
            raise RuntimeError("Use a terminal with ANSI support.")
        if not api.SetConsoleMode(handle, mode.value | 4):
            raise RuntimeError("Try Windows Terminal for ANSI output.")

        def read():
            if not msvcrt.kbhit():
                return ""
            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                msvcrt.getwch()
                return ""
            return key

        def restore():
            api.SetConsoleMode(handle, mode.value)
    else:
        import select
        import termios
        import tty
        fd = sys.stdin.fileno()
        original = termios.tcgetattr(fd)
        tty.setcbreak(fd)

        def read():
            if select.select([fd], [], [], 0)[0]:
                return os.read(fd, 1).decode("ascii", "ignore")
            return ""

        def restore():
            termios.tcsetattr(fd, termios.TCSADRAIN, original)

    try:
        print("\x1b[?1049h\x1b[?25l\x1b[2J", end="", flush=True)
        yield read
    finally:
        try:
            print("\x1b[0m\x1b[?25h\x1b[?1049l", end="", flush=True)
        finally:
            restore()


def viewport(size, args, mono):
    width = max(1, min(args.width or size.columns, size.columns - 1))
    height = max(1, size.lines - 1)
    aspect = args.cell_aspect or 2
    if args.grid:
        w, h, (cw, ch) = FORMATS[args.grid]
        # Only trim empty margins. All specks and surfaces are within ±.42.
        if height >= h and width >= min(w, int(.84 * h * aspect) + 2):
            width, height = w, h
            if args.cell_aspect is None:
                aspect = ch / cw
    grid = Grid(width, height, aspect, args.theme, mono)
    return grid, ((size.columns - width) // 2, (size.lines - height) // 2)


def display(grid, offset, mono):
    left, top = offset
    lines = []
    crop = max(0, -left)
    for y, row in enumerate(grid.chars[:, crop:]):
        # Erase the previous tail without printing past the terminal margin.
        line = row.tobytes().rstrip().decode("ascii")
        if line and not mono:
            parts = []
            previous = 0
            for x in np.flatnonzero(row != 32):
                r, g, b = grid.rgb[y, x + crop]
                parts.append(f"{line[previous:x]}\x1b[38;2;{r};{g};{b}m{line[x]}")
                previous = x + 1
            line = "".join(parts)
        lines.append(f"\x1b[{y+1+top};{max(0, left)+1}H{line}\x1b[K")
    return "".join(lines)


def play(args):
    term = os.getenv("TERM", "")
    rgb = os.name == "nt" or os.getenv("COLORTERM") or "direct" in term
    mono = args.monochrome or not rgb or (not args.grid and "NO_COLOR" in os.environ)
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or (term == "dumb" and os.name != "nt"):
        print(Grid(args.width or 80, 24, theme=args.theme, monochrome=mono).render(STILL).text())
        return
    clock = Transport(args.duration, args.loop)
    count = frame_count(args.duration, args.fps)
    size = None
    with terminal() as read:
        last = time.monotonic()
        while True:
            now = time.monotonic()
            key = read()
            if not clock.step(now - last, key):
                break
            last = now
            current = shutil.get_terminal_size()
            if current != size:
                size = current
                grid, offset = viewport(size, args, mono)
                print(("" if mono else "\x1b[1;48;2;8;9;11m") + "\x1b[2J", end="")
            elif clock.paused and key != " ":
                time.sleep(.025)
                continue
            index = min(int(clock.elapsed * args.fps), count - 1)
            grid.render(frame_time(index, args.duration, args.fps))
            print(display(grid, offset, mono), end="", flush=True)
            # Sleep to the next timeline boundary. A slow frame never shifts the cut.
            boundary = (index + 1) / args.fps if index + 1 < count else args.duration
            time.sleep(max(0, now + boundary - clock.elapsed - time.monotonic()))
