import unittest

import numpy as np

from tulip.renderer import Grid
from tulip.timeline import pose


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
