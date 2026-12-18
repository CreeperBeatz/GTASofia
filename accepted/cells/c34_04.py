"""c34_04 - streets and courtyards, north end (Интерпред, metro Изгрев/Изток,
пл. Борис Немцов, Латинка).

The busiest of the three cells, so the most hand-made detail:

  * two flowerbeds on пл. Борис Немцов, placed only where no mapped tree, bench,
    lamp or building already stands (the square is mapped as paving and four
    benches, everything else is empty tarmac),
  * up to two more benches on the square where nothing mapped stands,
  * nothing in the traffic lanes, nothing inside a building.

(The blue roofs on бул. Драган Цанков are the metro cut covers in the median,
not bus shelters - nothing waits under them.)

Lod 1 keeps the flowerbed soil and kerb and the instanced props; the flower
clumps are lod 0 only.
"""
import math

import numpy as np
from shapely.geometry import Point, Polygon

from ks import D, cell_box, ground, rng
from ks import roads as R

PAVE_DZ = .13          # square paving / median top above the terrain
SOIL_DZ = .15          # flowerbed soil sits on the paving
KERB_H = .20           # low kerb around a flowerbed
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
LEAF = ["#5a7a4a", "#4f6f45", "#66855a", "#587a52"]   # the shrub mass under the flowers


def _circle(cx, cy, r, n=22):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color, rot=0.):
    """Two crossed double-sided quads: a coloured flower clump."""
    for a in (rot, rot + math.pi / 2):
        ca, sa = math.cos(a), math.sin(a); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _clipped(m, cell, g, mat, dz, tint=None, step=4.):
    g = g.intersection(cell_box(cell))
    if g.is_empty or g.area < 3: return
    m.drape(mat, g, dz, step, tint)


def _sq(cell):
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "place=square": return Polygon(a["ring"])
    return None


def _sq_free(cell, sq, pad_sq, pad_b, pad_a, lane, sep, want):
    """Deterministic scan of the square for open spots: a spot is free when it
    keeps `pad_sq` from the square edge, `pad_b` from every building, `pad_a`
    from every mapped tree/bench/lamp/bin/bike and is out of the traffic lanes
    (the square is a diagonal strip - most of its bounding box is road)."""
    avoid = []
    for kind in ("tree", "bench", "light_pole", "waste_basket", "bicycle_parking",
                 "vending_machine", "recycling", "board", "atm"):
        for p in D.points.get(kind, []):
            if p.get("cell") == cell: avoid.append(Point(p["x"], p["y"]))
    buildings = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    x0, y0, x1, y1 = sq.bounds
    free = []
    for x in np.arange(math.ceil(x0), x1, 1.5):
        for y in np.arange(math.ceil(y0), y1, 1.5):
            P = Point(x, y)
            if not sq.buffer(-pad_sq).contains(P): continue
            if R.in_lane(x, y, lane): continue
            if any(P.distance(b) < pad_b for b in buildings): continue
            if any(P.distance(a) < pad_a for a in avoid): continue
            free.append((x, y))
    out = []
    for p in free:
        if all(math.dist(p, q) > sep for q in out): out.append(p)
        if len(out) >= want: break
    return out


def _bed_spots(cell):
    sq = _sq(cell)
    if sq is None: return []
    out = []
    for cx, cy in _sq_free(cell, sq, 4.2, 5.6, 6.6, 1.0, 14., 2):
        out.append((cx, cy, 2.6))
    return out


def _bed(m, cell, cx, cy, rad, r, lod):
    g = Polygon(_circle(cx, cy, rad, 24))
    _clipped(m, cell, g, "soil", SOIL_DZ, step=3.)
    ring = _circle(cx, cy, rad, 24)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + PAVE_DZ, caps=False)
    if lod: return
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    # a mass of small crossed quads: leafy shrubs first, flowers on top of them
    for k in range(max(20, min(90, int(g.area / 2.2)))):
        for _ in range(6):
            px, py = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(px, py)): break
        else: continue
        _clump(m, px, py, ground(px, py) + SOIL_DZ, r.uniform(.45, .85), r.uniform(.14, .26),
               r.choice(LEAF), r.uniform(0, math.pi))
    for k in range(max(10, min(50, int(g.area / 4.)))):
        for _ in range(6):
            px, py = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(px, py)): break
        else: continue
        _clump(m, px, py, ground(px, py) + SOIL_DZ + r.uniform(.10, .24),
               r.uniform(.20, .38), r.uniform(.12, .22), r.choice(FLOWERS), r.uniform(0, math.pi))


def _bench_spots(cell):
    """Up to two spots on пл. Борис Немцов for an extra bench: on the paving,
    far enough from every mapped bench/tree/lamp and from the flowerbeds."""
    sq = _sq(cell)
    if sq is None: return []
    out = []
    for cx, cy in _sq_free(cell, sq, 2.2, 2.0, 5.0, .5, 10., 2):
        for bx, by, rad in _bed_spots(cell):
            if math.dist((cx, cy), (bx, by)) < rad + 2.5: break
        else:
            out.append((cx, cy))
    return out


def build(cell, m, lod):
    r = rng(cell, "beds")
    for cx, cy, rad in _bed_spots(cell):
        _bed(m, cell, cx, cy, rad, r, lod)


def place(cell):
    # up to two extra benches on пл. Борис Немцов, only where nothing mapped
    # (building, lane, tree, existing bench) already stands; they lie along
    # the long axis of the strip (SW -> NE, -44 degrees)
    for cx, cy in _bench_spots(cell):
        yield "furniture/bench", cx, cy, ground(cx, cy) + PAVE_DZ, -44., 1.0