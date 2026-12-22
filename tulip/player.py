"""Terminal transport and ANSI display. Leave the last row and column unused."""

from contextlib import contextmanager
from dataclasses import dataclass
import os
import shutil
import sys
import time

import numpy as np

from .renderer import Grid
from .timeline import DURATION, STILL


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
        elif key == " ":
            self.paused = not self.paused
        elif not self.paused:
            self.elapsed += dt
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


def display(grid, offset, mono):
    lines = []
    for y, row in enumerate(grid.chars):
        line = row.tobytes().decode("ascii")
        if not mono:
            parts = []
            previous = 0
            for x in np.flatnonzero(row != 32):
                r, g, b = grid.rgb[y, x]
                parts.append(f"{line[previous:x]}\x1b[38;2;{r};{g};{b}m{line[x]}")
                previous = x + 1
            line = "".join(parts) + line[previous:]
        lines.append(f"\x1b[{y+1};{offset+1}H{line}")
    return "".join(lines)


def play(args):
    term = os.getenv("TERM", "")
    mono = args.monochrome or "NO_COLOR" in os.environ or (
        os.name != "nt" and not os.getenv("COLORTERM") and "direct" not in term
    )
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or (term == "dumb" and os.name != "nt"):
        print(Grid(args.width or 80, 24).render(STILL).text())
        return
    clock = Transport(args.duration, args.loop)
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
                width = max(1, min(args.width or size.columns, size.columns - 1))
                grid = Grid(width, max(1, size.lines - 1), theme=args.theme, monochrome=mono)
                offset = (size.columns - width) // 2
                print(("" if mono else "\x1b[48;2;8;9;11m") + "\x1b[2J", end="")
            elif clock.paused:
                time.sleep(.025)
                continue
            grid.render(clock.elapsed / args.duration * DURATION)
            print(display(grid, offset, mono), end="", flush=True)
            time.sleep(max(0, 1 / args.fps - (time.monotonic() - now)))
