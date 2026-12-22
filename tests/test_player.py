import io
import os
import sys
import unittest
from contextlib import nullcontext, redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tulip.player import Transport, display, play, terminal
from tulip.renderer import Grid


class Playback(unittest.TestCase):
    def test_transport(self):
        clock = Transport(25, False)
        self.assertTrue(clock.step(6))
        clock.step(0, " ")
        clock.step(4)
        self.assertEqual(clock.elapsed, 6)
        clock.step(0, " ")
        clock.step(2)
        self.assertEqual(clock.elapsed, 8)
        clock.step(0, "R")
        self.assertEqual(clock.elapsed, 0)
        self.assertFalse(clock.step(25))

    def test_loop_and_quit(self):
        clock = Transport(25, True)
        self.assertTrue(clock.step(25.25))
        self.assertEqual(clock.elapsed, .25)
        for key in ("Q", "q", "\x1b"):
            self.assertFalse(clock.step(0, key))

    def test_fixed_rows(self):
        grid = Grid(40, 12).render(15)
        text = display(grid, (0, 0), True)
        self.assertEqual(text.count("H"), 12)
        self.assertNotIn("\n", text)
        self.assertNotIn("38;2;", text)
        self.assertIn("38;2;", display(grid, (0, 0), False))

    def test_cleanup_on_interrupt(self):
        output = io.StringIO()
        output.fileno = lambda: 1
        if os.name == "nt":
            console = Mock()
            mode_patch = patch("ctypes.windll.kernel32", console)
            handle_patch = patch("msvcrt.get_osfhandle", return_value=1)
        else:
            mode_patch = patch("termios.tcgetattr", return_value=[])
            handle_patch = patch("tty.setcbreak")
        with mode_patch, handle_patch, redirect_stdout(output):
            if os.name == "nt":
                with self.assertRaises(KeyboardInterrupt), terminal():
                    raise KeyboardInterrupt
                self.assertEqual(console.SetConsoleMode.call_count, 2)
            else:
                with patch("termios.tcsetattr") as restore, patch.object(sys.stdin, "fileno", return_value=0):
                    with self.assertRaises(KeyboardInterrupt), terminal():
                        raise KeyboardInterrupt
                    restore.assert_called_once()
        self.assertTrue(output.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l"))

    def test_resize_while_paused(self):
        args = SimpleNamespace(width=None, grid=None, cell_aspect=None, duration=25, loop=False, monochrome=True,
                               theme="ruby", fps=30)
        keys = iter(["", " ", "q"])
        sizes = [os.terminal_size((45, 19)), os.terminal_size((10, 6))]
        output = io.StringIO()
        output.isatty = lambda: True
        with (
            patch.dict(os.environ, TERM="xterm"),
            patch("tulip.player.terminal", return_value=nullcontext(keys.__next__)),
            patch("shutil.get_terminal_size", side_effect=sizes),
            patch.object(sys.stdin, "isatty", return_value=True),
            redirect_stdout(output),
        ):
            play(args)
        _, first, second = output.getvalue().split("\x1b[2J")
        self.assertEqual(first.count("H"), 18)
        self.assertEqual(second.count("H"), 5)
        self.assertNotIn("\n", second)
