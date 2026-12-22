import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import imageio_ffmpeg
from PIL import Image


class Output(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.folder = Path(workspace.name)
        self.env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))

    def run_cli(self, fmt):
        subprocess.run([sys.executable, "-m", "tulip", "--duration", "1", "--fps", "6",
                        "--export", fmt], cwd=self.folder, env=self.env,
                       capture_output=True, check=True)

    def test_video(self):
        for kind, name, size in [
            ("video", "tulip.mp4", (1920, 1080)),
            ("vertical", "tulip-vertical.mp4", (1080, 1920)),
        ]:
            self.run_cli(kind)
            video = imageio_ffmpeg.read_frames(str(self.folder / "out" / name))
            info = next(video)
            self.assertEqual(info["size"], size)
            self.assertEqual(info["fps"], 6)
            self.assertEqual(sum(1 for frame in video if len(frame) == 1920 * 1080 * 3), 6)

    def test_preview_and_still(self):
        self.run_cli("gif")
        self.run_cli("png")
        with Image.open(self.folder / "out/preview.gif") as gif:
            self.assertEqual(gif.size, (720, 405))
            self.assertEqual(gif.info["loop"], 0)
            self.assertGreater(gif.n_frames, 1)
            gif.seek(gif.n_frames - 1)
            gif.load()
        with Image.open(self.folder / "out/tulip.png") as png:
            self.assertEqual(png.size, (1920, 1080))
            png.verify()

    def test_existing_output_is_safe(self):
        target = self.folder / "out/tulip.png"
        target.parent.mkdir()
        target.write_bytes(b"existing")
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_cli("png")
        self.assertEqual(target.read_bytes(), b"existing")
