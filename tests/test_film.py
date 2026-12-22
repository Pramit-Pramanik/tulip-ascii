import unittest

import numpy as np

from tulip.geometry import NECK, axis, blossom, foliage, stamens
from tulip.renderer import Grid, camera
from tulip.timeline import BUD, FADE, LEAVES, PETALS, STEM, ease, pose


class Film(unittest.TestCase):
    def test_cues(self):
        self.assertEqual(pose(0).stem, 0)
        self.assertTrue(0 < pose(3).stem < 1)
        self.assertEqual(pose(3).leaves, (0, 0))
        self.assertTrue(0 < pose(5).leaves[1] < pose(5).leaves[0])
        self.assertEqual(pose(7).stem, 1)
        self.assertEqual(pose(7).bud, 0)
        self.assertTrue(0 < pose(9).bud < 1)
        self.assertEqual(pose(10).bud, 1)
        self.assertEqual(sum(pose(10).petals), 0)
        self.assertTrue(pose(11).petals[0] > pose(11).petals[1])
        self.assertTrue(all(0 < p < 1 for p in pose(15).petals))
        self.assertEqual(sum(pose(19).petals), 6)
        self.assertEqual(pose(23).opacity, 1)
        self.assertTrue(0 < pose(24).opacity < 1)
        self.assertEqual(pose(25).opacity, 0)

    def test_seek(self):
        g = Grid(80, 24)
        mid = g.render(14).text()
        for t in (0, 25):
            self.assertFalse(g.render(t).text().strip())
        self.assertEqual(g.render(14).text(), mid)
        self.assertTrue(mid.strip())

    def test_tiny(self):
        for w, h in [(1, 1), (5, 32), (40, 4), (100, 37)]:
            g = Grid(w, h)
            for t in np.arange(0, 25, .5):
                self.assertEqual(g.render(t).chars.shape, (h, w))

    def test_color_and_glyphs(self):
        for theme in ("coral", "moonlight", "ruby"):
            grid = Grid(120, 45, theme=theme)
            for t in (0, 1, 5, 10, 15, 21, 24):
                grid.render(t)
                self.assertTrue(np.all((grid.chars >= 32) & (grid.chars <= 126)))
                self.assertEqual(grid.rgb.dtype, np.uint8)
                self.assertEqual(grid.rgb.shape, (45, 120, 3))
                self.assertTrue(np.all(grid.rgb[grid.chars == 32] == [8, 9, 11]))
            still = grid.render(21).rgb.copy()
            grid.render(2)
            np.testing.assert_array_equal(still, grid.render(21).rgb)

    def test_aspect(self):
        grid = Grid(200, 50, aspect=2)
        y, x = grid.project(np.array([0, .2]), np.array([0, .2]))
        self.assertEqual(x[1] - x[0], 2 * (y[0] - y[1]))


    def test_subcell_depth_and_coverage(self):
        grid = Grid(40, 20)
        point = np.array([0.])
        rear = (point, point, point - .1, point + .25, 0)
        front = (point, point, point + .1, point + .75, 1)
        for layers in ((front, rear), (rear, front)):
            grid.draw(layers)
            self.assertEqual(grid.cells[-1, 20], 256 + 191)
            self.assertEqual(grid.coverage[-1, 20], .25)
            self.assertEqual(np.count_nonzero(grid.cells), 1)

    def test_eased_boundaries(self):
        for start, end in (STEM, *LEAVES, BUD, *PETALS, FADE):
            for t in (start, end):
                delta = ease(t + .0001, start, end) - ease(t - .0001, start, end)
                self.assertLess(abs(delta), 1e-6)
        self.assertNotEqual(pose(15).breeze, pose(16).breeze)
        self.assertLess(abs(pose(23).sway), .004)

    def test_orbit(self):
        x, y, z = camera(0., .54, .2, np.pi / 2, 0.)
        np.testing.assert_allclose((x, y, z), (.2, .54, 0.), atol=1e-6)
        angles = [pose(t).yaw for t in np.arange(0, 25, .1)]
        self.assertTrue(np.all(np.diff(angles) >= 0))
        self.assertAlmostEqual(np.degrees(angles[-1] - angles[0]), 68)
        self.assertEqual(pose(0).yaw, pose(7).yaw)
        self.assertGreater(pose(23).yaw - pose(18).yaw, .3)

    def test_framing(self):
        u = np.linspace(0, 1, 44)[:, None]
        v = np.linspace(-1, 1, 63)
        for seconds in np.arange(7, 24.6, .25):
            p = pose(seconds)
            for surface in (foliage, blossom, stamens):
                for x, y, z, _, material in surface(u, v, p):
                    x, y, _ = camera(x, y, z, p.yaw, p.elevation)
                    # The portrait cut has the tighter horizontal bounds.
                    self.assertLess(np.max(abs(x)), .305)
                    self.assertLess(np.max(y), 1)
                    if material:
                        self.assertGreater(np.min(y), .45)

    def test_petals_unfurl_past_the_shoulder(self):
        u = np.array([[0.], [.75], [1.]])
        for seconds in (10, 19, 23):
            p = pose(seconds)
            petals = list(blossom(u, np.zeros(1), p))
            self.assertEqual(len(petals), 6)
            for x, y, z, _, _ in petals:
                center = axis(1, p.sway) + (.056 * p.breeze - .02) * (y - NECK)
                base, shoulder, tip = np.hypot(x - center, z).ravel()
                self.assertLess(base, .009)
                self.assertEqual(y[0, 0], NECK)
                if seconds == 10:
                    self.assertLess(tip, shoulder / 3)
                else:
                    self.assertGreater(tip, shoulder * 1.08)

    def test_center_is_revealed_by_open_petals(self):
        for width, height in [(80, 24), (320, 90), (180, 160)]:
            grid = Grid(width, height)
            for t in (9, 10, 12, 14):
                self.assertFalse(np.any(grid.render(t).cells >= 768))
            for t in (18, 21, 23):
                self.assertTrue(np.any(grid.render(t).cells >= 768))
