"""Botanical surfaces. Y is up and positive Z faces the viewer."""

import numpy as np

NECK = .545


def axis(t, sway):
    return .039 * np.sin(5.8 * t - .5) + .014 + sway * t**2


def foliage(u, v, growth, leaves, sway=0):
    t = u * growth
    x = axis(t, sway) + v * (.014 - .005 * t)
    light = .26 + .54 * np.exp(-3 * (v + .32)**2)
    yield x, NECK * t, .01 * (1 - v**2), light, 0

    for side, joint, reach, length, size in (
        (-1, .11, .294, .456, leaves[0]),
        (1, .30, .245, .264, leaves[1]),
    ):
        if size <= 0:
            continue
        # A folded blade flattens and twists as the tip falls away.
        curve = u**(1.65 - .3 * side) * (1 + .12 * np.sin(4 * u))
        breadth = (.044 - .006 * side) * abs(np.sin(np.pi * u))**.85 * size
        dx = breadth * v * (.65 + .4 * np.cos(4 * u - 1))
        x = axis(joint, sway) + side * (size * reach * curve + dx)
        y = NECK * joint + size * length * (1.36 * u - .36 * u**3)
        y = y - breadth * v * (.32 + .54 * u)
        z = .021 + breadth * (.6 * abs(v) + .5 * v * np.cos(5 * u))
        light = .37 + .21 * u + .24 * np.tanh(8 * v) * np.cos(4 * u + side)
        light += .39 * np.exp(-130 * v**2) + .16 * abs(v)**9
        yield x, y, z, light, 0


def blossom(u, v, size, opening, sway=0):
    """Six cupped tepals in two alternating whorls, rooted at one neck."""
    for i, bend in enumerate(opening):
        inner = i % 2
        direction = i * np.pi / 3 - .52
        # Round the shoulders, keep a small irregular lip on each rim.
        rim = 1 - .34 * abs(v)**2.5 + .018 * np.sin(7 * v + i)
        t = u * rim
        arc = abs(np.sin(np.pi * t))**.62
        radius = .009 + (.121 - .014 * inner) * arc + .012 * t
        radius += bend * (.199 - .062 * inner) * t**2.3
        radius *= 1 - .13 * v**2 + .022 * np.cos(v * 9 + i)
        angle = direction + v * (1.04 - .36 * bend * t) + .21 * t
        z = radius * np.cos(angle)
        x = radius * np.sin(angle)
        lift = (.399 + .011 * np.sin(3.7 * i)) * t
        lift -= bend * (.093 - .046 * inner) * t**3
        x = axis(1, sway) + size * (x - .032 * lift)
        y = NECK + size * (lift - .24 * z)
        light = .26 + .46 * t - .22 * np.sin(angle) - .2 * v**2
        light += .25 * u**14 + .24 * abs(v)**14
        yield x, y, size * z, light, 1
