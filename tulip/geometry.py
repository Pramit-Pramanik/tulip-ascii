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
    """Bend two whorls around a common neck. Only the distal lip rolls back."""
    for i, bend in enumerate(p.petals):
        inner = i % 2
        direction = i * np.pi / 3 - .52
        roll = bend * bend * (1 - .32 * inner)
        rim = 1 - .32 * abs(v)**2.4 + .011 * np.sin(6 * v + i)
        t = u * rim
        arc = np.sqrt(np.maximum(0, t * (1.022 + .033 * bend - t))) * 2
        radius = .008 + (.126 - .017 * inner) * arc
        radius += bend * (.055 * arc + (.094 - .03 * inner) * t**2)
        radius += (.032 * roll + .004 * p.flutter * cos(i)) * u**6
        radius *= 1 - .13 * v**2 + .023 * np.cos(v * 8 + i + t)
        angle = direction + v * (1.02 - .32 * bend * t) + .18 * t + .08 * bend * t**2
        z = radius * np.cos(angle)
        x = radius * np.sin(angle)
        lift = (.385 + .012 * sin(4.1 * i)) * t
        lift -= (.062 - .028 * inner) * bend * t**3 + .026 * roll * u**6
        lift += .004 * p.flutter * sin(i + 1) * u**4
        x = axis(1, p.sway) + p.bud * (x + (.072 * p.breeze - .025) * lift)
        y = NECK + p.bud * lift
        # Longitudinal ridges travel with the surface, including the turned lip.
        veins = .038 * np.cos(v * 16 + 2 * t + i) + .023 * np.sin(v * 35 - t)
        # A fixed upper-left key grazes the curved shoulder as it turns.
        normal = angle + p.yaw + .25 * v - .13 * np.sin(8 * v + i)
        light = .34 + .38 * t - .18 * np.sin(normal) + veins
        light += .18 * np.cos(v * 3 - .55) - .085 * inner
        light -= .12 * abs(v)**4 + .145 * (1 - np.cos(normal)) * bend
        light += .55 * u**11 + .52 * abs(v)**13 + .11 * t**5
        light *= .36 + .64 * p.bud
        yield x, y, p.bud * z, light, 1
