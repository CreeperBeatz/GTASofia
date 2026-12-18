"""c22_29: the ТЕЦ-София industrial yard, the recreation ground and the
boulevard corner building.

What is here:
  - worn dirt paths: the crossing/pavement to the playground across the
    recreation ground, and a footpath through the wood patch (2600-2634,
    4205-4290);
  - dry-grass tufts on the bare soil of the southern yard and leaf litter in
    the wood;
  - the playground (mapped as recreation_ground, so no props module fills
    it): swing, slide, climbing frame, spring rider + two benches, placed
    below inside the mapped playground polygon;
  - a bin by the bus stop (2637.4,4356.7) and waste containers by the
    ЗАТ ЕАД works.
Heights follow ground(x, y); paths +0.08, tufts +0.075.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks.data import D, ground, rng, surfaces

TUFT_TINTS = ["#a8a06a", "#b0a878", "#9c9464", "#a49a70"]


def _tuft(m, x, y, r, tint):
    n = 7
    rad = r.uniform(.35, 1.0)
    ring = [(x + rad * r.uniform(.6, 1.15) * math.cos(2 * math.pi * i / n),
             y + rad * r.uniform(.6, 1.15) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.drape("grass_dry", Polygon(ring), 0.075, 2.0, tint)


def _scatter(m, cell, r, n, want, tint=None):
    """Dry-grass / litter tufts on one surface class."""
    g = surfaces(cell).get(want)
    if g is None or g.is_empty:
        return
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    made = tries = 0
    while made < n and tries < n * 8:
        tries += 1
        x, y = r.uniform(x0 + 2, x1 - 2), r.uniform(y0 + 2, y1 - 2)
        if not g.contains(Point(x, y)):
            continue
        made += 1
        _tuft(m, x, y, r, tint or r.choice(TUFT_TINTS))


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    # 1. worn paths
    worn = [([(2645, 4360), (2680, 4352), (2720, 4348), (2750, 4345), (2773, 4342)], 1.4),
            ([(2610, 4288), (2617, 4262), (2612, 4238), (2620, 4212)], 0.9)]
    for pts, w in worn:
        m.ribbon("soil", pts, w, lambda a, b: ground(a, b) + 0.08, color="#a2937a")
    # 2. dry grass in the yard, leaf litter in the wood
    _scatter(m, cell, r, 70, "bare")
    _scatter(m, cell, r, 26, "wood", "#8a7c52")
    # 3. a couple of stones / rubble by the warehouse wall
    for i in range(5):
        x, y = 2706 + r.uniform(-2, 4), 4352 + r.uniform(-4, 4)
        s = r.uniform(.15, .35)
        m.box("stone", (x, y, float(ground(x, y)) + s / 2), (s * 1.6, s, s), r.uniform(0, 180), "#9d968c")


def place(cell):
    """Playground set inside the mapped playground polygon
    ((2772.8,4327.5)-(2800,4370.9), verified point-in-polygon), benches on the
    grass beside it, bin by the bus stop, containers by the ЗАТ ЕАД works.
    All clear of traffic lanes (verified with roads.in_lane)."""
    zg = lambda x, y, dz=0.06: float(ground(x, y)) + dz
    yield "furniture/slide", 2795.0, 4343.0, zg(2795, 4343), 215, 1.0
    yield "furniture/swing", 2790.0, 4353.0, zg(2790, 4353), 30, 1.0
    yield "furniture/climbing_frame", 2786.5, 4347.0, zg(2786.5, 4347), 120, 1.0
    yield "furniture/spring_rider", 2793.0, 4356.0, zg(2793, 4356), 250, 1.0
    yield "furniture/bench", 2776.0, 4338.0, zg(2776, 4338), 105, 0.95
    yield "furniture/bench_iron", 2775.0, 4331.0, zg(2775, 4331), 100, 0.92
    yield "furniture/bin_steel", 2639.0, 4356.0, float(ground(2639, 4356)) + 0.13, 40, 1.0
    yield "furniture/container", 2726.0, 4296.0, float(ground(2726, 4296)), 65, 1.0
    yield "furniture/container_green", 2722.0, 4300.0, float(ground(2722, 4300)), -15, 1.0