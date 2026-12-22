"""Botanical surfaces. Y is up and positive Z faces the viewer."""

from math import cos, sin

import numpy as np

NECK = .54


def axis(t, sway):
    return .031 * np.sin(5.85 * t) + sway * t**2


def foliage(u, v, p):
    t = u * p.stem
    radius = .014 - .005 * t
    angle = v * np.pi
    x = axis(t, p.sway) + radius * np.sin(angle)
    z = radius * np.cos(angle)
    light = .25 + .64 * np.exp(-3.1 * (np.sin(angle + p.yaw) + .36)**2)
    yield x, NECK * t, z, light, 0

    for side, joint, reach, length, size in (
        (-1, .11, .279, .445, p.leaves[0]),
        (1, .30, .224, .29, p.leaves[1]),
    ):
        if size <= 0:
            continue
        # A blade grows upright, twists, then bows outward under its own weight.
        curve = u**(1.78 - .22 * side) * (.51 + .49 * size)
        breadth = (.043 - .006 * side) * abs(np.sin(np.pi * u))**.84 * size
        twist = np.cos(3.8 * u - 1.1 + side * .16 + .09 * p.breeze)
        dx = breadth * v * (.73 + .34 * twist)
        drift = .016 * p.breeze * u**2 * size
        x = axis(joint, p.sway) + side * (size * reach * curve + dx) + drift
        y = NECK * joint + size * length * (1.35 * u - .35 * size * u**3)
        y = y - breadth * v * (.3 + .48 * u) - side * drift * .55
        z = .012 + side * .03 * u**2 * size + breadth * (.47 * abs(v) + v * twist)
        light = .43 + .20 * u + .23 * np.tanh(8 * v) * twist * side * cos(p.yaw - side * .32)
        light += .38 * np.exp(-75 * v**2) + .22 * abs(v)**9 + .035 * np.cos(24 * v)
        yield x, y, z, light, 0


def blossom(u, v, p):
    """Open six tepals from a shared neck, keeping the outer three lower."""
    lean = .056 * p.breeze - .02
    for i, bend in enumerate(p.petals):
        inner = i % 2
        direction = i * np.pi / 3 - .51
        rim = 1 - .355 * abs(v)**2.12 - .009 * (1 - np.cos(5 * v + i))
        t = u * rim

        # A closed lip points in. As it unfurls, the shoulder stays cupped
        # while the upper third straightens and rolls out past the shoulder.
        closed = (.108 - .013 * inner) * np.sqrt(4 * t * (1 - t))
        closed *= 1 - .42 * t**5
        bowl = (.154 - .02 * inner) * np.sqrt(1 - (1 - t)**5)
        lip = (.073 - .022 * inner) * t**2 + .016 * t
        radius = .006 + closed * (1 - bend) + bend * (bowl + lip)
        radius += .004 * p.flutter * cos(i) * t**4
        radius *= 1 - .12 * v**2 + .021 * np.cos(v * 8 + i + t)
        angle = direction + v * (1.12 - .49 * bend * t) + .17 * t
        z = radius * np.cos(angle)
        x = radius * np.sin(angle)

        lift = (.373 + (.003 + .008 * bend) * sin(4.1 * i)) * t
        lift -= (.108 - .05 * inner) * bend**2 * t**3
        lift += .004 * p.flutter * sin(i + 1) * t**4
        x = axis(1, p.sway) + p.bud * (x + lean * lift)
        y = NECK + p.bud * lift

        # A thin illuminated rim separates each tepal from the next.
        veins = .04 * np.cos(v * 16 + 2 * t + i) + .023 * np.sin(v * 35 - t)
        normal = angle + p.yaw + .25 * v - .13 * np.sin(8 * v + i)
        light = .34 + .36 * t - .18 * np.sin(normal) + veins
        light += .18 * np.cos(v * 3 - .55) - .085 * inner
        light -= .16 * abs(v)**4 + .13 * (1 - np.cos(normal)) * bend
        light += .59 * u**12 + .43 * abs(v)**14 + .11 * t**5
        light *= .36 + .64 * p.bud
        yield x, y, p.bud * z, light, 1


def stamens(u, v, p):
    """Six slim filaments. The surrounding tepals determine when each appears."""
    pollen = np.exp(-((u - .926) / .069)**4)
    width = .003 + .006 * pollen
    light = .22 + .68 * pollen - .14 * np.sin(v * np.pi + p.yaw)
    for i in range(6):
        a = i * np.pi / 3 + .14
        t = u * (.239 + .012 * sin(5 * i))
        r = (.026 + .024 * p.petals[i]) * u**1.6
        x = r * sin(a) + (.056 * p.breeze - .02) * t + width * np.sin(v * np.pi)
        z = r * cos(a) + width * np.cos(v * np.pi)
        yield axis(1, p.sway) + p.bud * x, NECK + p.bud * t, p.bud * z, light, 3
