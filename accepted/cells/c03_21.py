"""c03_21 - ж.к. Западен парк бл. 115 (a 4-floor 1960 block along Западна) with one
old house at the north end and the wood of the park behind; Средна алея, a gravel
walk, runs diagonally through the wood.  The generic ground lays the paths, the
wood floor and the pavements.  What this file adds:
  - place(): benches and bins along Средна алея, park lamps beside it, bins at the
    two staircase doors of бл. 115 on the pavement, an outdoor-fitness corner on
    the grass strip north of the block
  - build(): a low stone edge along the two bends of the алея where it curves
Only small things; the budgets stay far below the limits.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c03_21"

# Средна алея: the gravel walk through the wood, SW -> NE
ALEYA = [(-1190.5, 2790.5), (-1150.0, 2772.0), (-1110.0, 2753.5), (-1070.0, 2735.5), (-1038.0, 2720.0)]


def _tan(line, s):
    """Unit tangent of a LineString at arc length s."""
    a = line.interpolate(max(0.0, s - .5))
    b = line.interpolate(min(line.length, s + .5))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    path = sf.get("path_unpaved")
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(.02)
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    shapely.prepare(hs)

    # ---- low stone edge along the two bends of the walk, 6 m each side
    if path is not None:
        line = LineString(ALEYA)
        for s in (line.length * .18, line.length * .62):
            for side in (1, -1):
                pts = []
                for t in np.linspace(max(0, s - 3), min(line.length, s + 3), 7):
                    p = line.interpolate(t)
                    dx, dy = _tan(line, t)
                    pts.append((p.x - dy * side * 1.35, p.y + dx * side * 1.35))
                if len(pts) < 3:
                    continue
                m.sweep("stone", [(-.09, 0), (.09, 0), (.09, .18), (-.09, .18)],
                        [(p[0], p[1]) for p in pts], z=ground(pts[0][0], pts[0][1]) + .02, color="#a39a89")

    m.cover("c03_21")


def place(cell):
    bx = shapely.box(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    path = sf.get("path_unpaved")
    pave = sf.get("pavement")
    wood = sf.get("wood")
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()])
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for g in (path, pave, wood, lane, hs):
        if g is not None:
            shapely.prepare(g)
    r = rng("c03_21", "props")
    aleya = LineString(ALEYA)

    def ok(x, y, on=None, keepout=()):
        p = Point(x, y)
        if not bx.contains(p) or lane.contains(p) or hs.contains(p):
            return False
        if on is not None and not on.contains(p):
            return False
        if R.in_lane(x, y, .25):
            return False
        for q in keepout:
            if math.hypot(x - q[0], y - q[1]) < (q[2] if len(q) > 2 else .8):
                return False
        return True

    def z_on(x, y, surf, dz):
        return ground(x, y) + (dz if surf is None or surf.contains(Point(x, y)) else .13)

    put = []

    # ---- benches along Средна алея, facing the walk; a bin every second bench
    for i, s in enumerate(np.linspace(.1, .9, 5)):
        p = aleya.interpolate(float(s) * aleya.length)
        dx, dy = _tan(aleya, float(s) * aleya.length)
        side = 1 if i % 2 else -1
        x, y = p.x - dy * side * 1.9, p.y + dx * side * 1.9
        if not ok(x, y, keepout=put):
            continue
        ang = math.degrees(math.atan2(dy * side, -dx * side))   # face the walk
        yield "furniture/bench_iron", x, y, ground(x, y) + .02, ang + r.uniform(-8, 8), 1.0
        put.append((x, y))
        if i % 2 == 0:
            bx2, by2 = p.x + dy * side * 2.4, p.y - dx * side * 2.4
            if ok(bx2, by2, keepout=put):
                yield "furniture/bin_stone", bx2, by2, ground(bx2, by2) + .02, r.uniform(0, 360), 1.0
                put.append((bx2, by2))

    # ---- park lamps beside the walk, offset so they do not clash with benches
    for s in (.05, .3, .55, .8):
        p = aleya.interpolate(s * aleya.length)
        dx, dy = _tan(aleya, s * aleya.length)
        side = 1 if int(s * 10) % 2 else -1
        x, y = p.x - dy * side * 2.6, p.y + dx * side * 2.6
        if ok(x, y, keepout=put):
            yield "lights/lamp_park", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
            put.append((x, y))

    # ---- info board where the walk meets Западна at the SW end
    if ok(-1193.5, 2793.0, keepout=put):
        yield "furniture/info_board", -1193.5, 2793.0, ground(-1193.5, 2793.0) + .06, 115.0, 1.0
        put.append((-1193.5, 2793.0))

    # ---- бл. 115 staircase doors: a bin each on the grass strip in front
    for (x, y) in ((-1017.5, 2797.5), (-1014.0, 2773.0)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
            put.append((x, y))

    # ---- fitness corner on the grass strip north of the block (-1024..-1000 / 2678..2709)
    grass = sf.get("grass")
    if ok(-1020.0, 2695.0) and (grass is None or grass.contains(Point(-1020.0, 2695.0))):
        yield "furniture/fitness", -1020.0, 2695.0, ground(-1020.0, 2695.0) + .06, r.uniform(0, 360), 1.0
        put.append((-1020.0, 2695.0))
        if ok(-1014.0, 2691.0, keepout=put):
            yield "furniture/bench", -1014.0, 2691.0, ground(-1014.0, 2691.0) + .06, 250.0, 1.0