"""Compare what the player actually prints with the grid sent to the encoder."""

import io
import os
import re
import sys
import tempfile
import unittest
from contextlib import nullcontext, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from tulip.export import export, pixels
from tulip.player import Transport, play, viewport
from tulip.renderer import BG, FORMATS
from tulip.timeline import frame_time


def read_screen(ansi, width, height, offset):
    chars = np.full((height, width), 32, np.uint8)
    rgb = np.full((height, width, 3), BG, np.uint8)
    for row, col, data in re.findall(r"\x1b\[(\d+);(\d+)H(.*?)\x1b\[K", ansi):
        y = int(row) - 1 - offset[1]
        x = int(col) - 1 - offset[0]
        for token in re.split(r"(\x1b\[38;2;\d+;\d+;\d+m)", data):
            if token.startswith("\x1b"):
                ink = list(map(int, token[7:-1].split(";")))
            else:
                for char in token:
                    if char != " ":
                        chars[y, x], rgb[y, x] = ord(char), ink
                    x += 1
    return SimpleNamespace(chars=chars, rgb=rgb, width=width, height=height)


class Parity(unittest.TestCase):
    def test_player_ansi_matches_encoder_input(self):
        times = [0, 1, 4.5, 7.5, 10, 13, 16.5, 19, 21, 23.5, 24, 24.9, 25]
        for layout, kind, size in [
            ("film", "video", (156, 46)),
            ("hd", "video", (331, 100)),
            ("portrait", "vertical", (192, 171)),
        ]:
            w, h, cell = FORMATS[layout]
            args = SimpleNamespace(width=None, duration=25, loop=True, monochrome=False,
                                   grid=layout, theme="coral", fps=30, cell_aspect=2)
            keys = iter([""] * len(times) + ["q"])
            clock = iter([0] + [t for t in times for _ in range(2)] + [26])
            output = io.StringIO()
            output.isatty = lambda: True
            with (
                patch.dict(os.environ, TERM="xterm", COLORTERM="truecolor", NO_COLOR="1"),
                patch("tulip.player.terminal", return_value=nullcontext(keys.__next__)),
                patch("shutil.get_terminal_size", return_value=os.terminal_size(size)),
                patch("time.monotonic", side_effect=clock),
                patch("time.sleep"),
                patch.object(sys.stdin, "isatty", return_value=True),
                redirect_stdout(output),
            ):
                play(args)
            left, top = (size[0] - w) // 2, (size[1] - h) // 2
            home = f"\x1b[{top + 1};{max(0, left) + 1}H"
            frames = output.getvalue().split(home)[1:]
            self.assertEqual(len(frames), len(times))

            def check(grid, pixel_cell):
                actual = read_screen(home + frames.pop(0), w, h, (left, top))
                np.testing.assert_array_equal(actual.chars, grid.chars)
                np.testing.assert_array_equal(actual.rgb, grid.rgb)
                if len(frames) == 4:
                    np.testing.assert_array_equal(pixels(actual, cell), pixels(grid, pixel_cell))

            with (
                tempfile.TemporaryDirectory() as folder,
                patch("tulip.export.timestamps", return_value=[t % 25 for t in times]),
                patch("tulip.export.encode", side_effect=lambda path, seq, fps, size: list(seq)),
                patch("tulip.export.pixels", side_effect=check),
            ):
                export(kind, 25, 30, args.theme, False, folder, layout)
            self.assertFalse(frames)

    def test_resize_and_nonstandard_cells(self):
        args = SimpleNamespace(width=None, grid="film", cell_aspect=1.8, theme="ruby")
        for size, expected in [((156, 46), (160, 45)), ((48, 20), (47, 19)),
                               ((200, 80), (160, 45))]:
            g, offset = viewport(os.terminal_size(size), args, False)
            self.assertEqual((g.width, g.height), expected)
            self.assertEqual(g.aspect, 1.8)
            rows, cols = np.nonzero(g.render(20).chars != 32)
            self.assertGreaterEqual(min(cols) + offset[0], 0)
            self.assertLess(max(cols) + offset[0], size[0] - 1)
            self.assertLess(max(rows) + offset[1], size[1] - 1)

    def test_overrun_pause_and_replay(self):
        clock = Transport(20, True)
        for dt in [.005, .12, .08, .045]:
            clock.step(dt)
        self.assertEqual(frame_time(int(clock.elapsed * 60), 20, 60), .3125)
        clock.step(.5, " ")
        clock.step(10)
        clock.step(1, " ")
        self.assertEqual(clock.elapsed, .75)
        clock.step(19.5)
        self.assertEqual(clock.elapsed, .25)
        clock.step(.5, "r")
        self.assertEqual(clock.elapsed, 0)


    def test_short_cut_waits_for_loop_without_rendering_an_extra_frame(self):
        args = SimpleNamespace(width=None, grid="film", cell_aspect=None, duration=.2,
                               fps=6, theme="ruby", monochrome=True, loop=False)
        output = io.StringIO()
        output.isatty = lambda: True
        with (
            patch.dict(os.environ, TERM="xterm"),
            patch("tulip.player.terminal", return_value=nullcontext(lambda: "")),
            patch("shutil.get_terminal_size", return_value=os.terminal_size((156, 46))),
            patch("time.monotonic", side_effect=[0, 0, .012, .2]),
            patch("time.sleep") as wait,
            patch.object(sys.stdin, "isatty", return_value=True),
            redirect_stdout(output),
        ):
            play(args)
        wait.assert_called_once()
        self.assertAlmostEqual(wait.call_args.args[0], .188)
