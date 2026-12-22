import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import imageio_ffmpeg
from PIL import Image

from tulip.export import timestamps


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


    def test_cadence(self):
        samples = list(timestamps(25, 60))
        self.assertEqual(len(set(samples)), 1500)
        for i, t in enumerate(samples):
            self.assertAlmostEqual(t, i / 60)
        self.assertEqual(len(list(timestamps(25, 30))), 750)

    def test_default_mp4(self):
        subprocess.run([sys.executable, "-m", "tulip", "--duration", ".2",
                        "--export", "video", "--output-dir=-test/v2"],
                       cwd=self.folder, env=self.env, capture_output=True, check=True)
        video = imageio_ffmpeg.read_frames(str(self.folder / "-test/v2/tulip.mp4"))
        self.assertEqual(next(video)["fps"], 60)
        self.assertEqual(sum(1 for _ in video), 12)


    def test_matched_video_defaults(self):
        subprocess.run([sys.executable, "-m", "tulip", "--duration", ".2",
                        "--export", "video", "--grid", "film"],
                       cwd=self.folder, env=self.env, capture_output=True, check=True)
        video = imageio_ffmpeg.read_frames(str(self.folder / "out/tulip.mp4"))
        info = next(video)
        self.assertEqual((info["size"], info["fps"]), ((1920, 1080), 30))
        self.assertEqual(sum(1 for _ in video), 6)
