"""c02_14: the neglected wood behind the utility hall.

The mapped wood is 1.9 ha but only 23 trees were surveyed at its edges: the
middle is bare dirt. This fills it with a self-sown grove (oaks, limes, maples,
birches, a few spruces), worn truck tracks where deliveries turned around, and
a few abandoned vehicles parked by the sheds.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO
from props.trees import NOMINAL

MIX = [("oak", 6.5, .16), ("lime_b", 6, .15), ("maple", 5.5, .14), ("ash", 6, .1), ("ash_b", 5, .09),
       ("birch", 5.5, .1), ("lime", 6, .07), ("chestnut", 6, .06), ("spruce_b", 4.5, .08), ("spruce", 5.5, .06),
       ("poplar_b", 5, .04), ("fruit", 3.5, .05)]
CARS = ["punto", "hatch", "wagon", "logan", "saloon", "vaz", "ducato", "tucson", "compact", "merc", "minivan"]


def _forbid(cell, margin=.3):
    bx = D.cells[cell]["bounds"]; near = SBox(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane.buffer(margin), hs.buffer(margin)


def _tracks(m, pts, w, lane, hs, step):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(SBox(*D.cells["c02_14"]["bounds"]))
    if g.is_empty: return
    for f in (lane, hs):
        if shapely.intersects(f, g): g = g.difference(f)
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 2: m.drape("soil", q, .09, step)


def build(cell, m, lod):
    lane, hs = _forbid(cell)
    step = 4 if lod == 0 else 8
    # truck tracks: from the service road west, around the hall, to the sheds
    _tracks(m, [(-1252, 1262), (-1290, 1272), (-1330, 1268), (-1368, 1252)], 3.2, lane, hs, step)
    _tracks(m, [(-1330, 1268), (-1352, 1300), (-1360, 1340), (-1348, 1378)], 2.6, lane, hs, step)
    _tracks(m, [(-1290, 1272), (-1300, 1310), (-1292, 1352), (-1270, 1385)], 2.4, lane, hs, step)
    if lod == 0:
        # puddles and bare scars where the ground never recovers
        r = rng(cell, "scars")
        for (x, y, rr) in [(-1318, 1286, 2.6), (-1356, 1316, 2.0), (-1284, 1330, 1.7), (-1372, 1268, 1.9)]:
            q = SBox(x - rr, y - rr * .7, x + rr, y + rr * .7)
            for f in (lane, hs):
                if shapely.intersects(f, q): q = q.difference(f)
            if not q.is_empty and q.area > 1:
                m.drape("gravel", q, .10, step)


def place(cell):
    lane, hs = _forbid(cell, .8)
    sf = surfaces(cell)
    w = sf.get("wood")
    if w is None or w.is_empty: return
    inner = w.buffer(-4)
    r = rng(cell, "grove")
    x0, y0, x1, y1 = w.bounds
    tot = sum(q for _, _, q in MIX); names = [n for n, _, _ in MIX]; ws = [q / tot for _, _, q in MIX]
    taken = []
    step = 10.5
    for gx in np.arange(math.floor(x0 / step) * step, x1, step):
        for gy in np.arange(math.floor(y0 / step) * step, y1, step):
            if len(taken) >= 130: break
            x = gx + r.uniform(-4.2, 4.2); y = gy + r.uniform(-4.2, 4.2)
            p = Point(x, y)
            if not inner.contains(p): continue
            if lane.contains(p) or hs.contains(p): continue
            if any((x - a) ** 2 + (y - b) ** 2 < 42 for a, b in taken): continue
            n = r.choices(names, ws)[0]
            h = NOMINAL[n][0] * (r.uniform(.75, 1.15) if n not in ("fruit",) else r.uniform(.8, 1.2))
            taken.append((x, y))
            yield "trees/" + n, x, y, ground(x, y), r.uniform(0, 360), h / NOMINAL[n][0]
    # shrubs along the tracks and the wood edge
    for _ in range(16):
        x = r.uniform(x0 + 6, x1 - 6); y = r.uniform(y0 + 6, y1 - 6)
        p = Point(x, y)
        if not w.buffer(-6).contains(p) or lane.contains(p) or hs.contains(p): continue
        n = "shrub" if r.random() < .6 else "shrub_b"
        yield "trees/" + n, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.25)
    # forgotten cars near the sheds
    yard = shapely.union_all([sf[k] for k in ("industrial", "yard") if sf.get(k) is not None and not sf[k].is_empty])
    cars = 0
    for _ in range(40):
        if cars >= 6: break
        x = r.uniform(x0 + 10, x1 - 10); y = r.uniform(y0 + 10, y1 - 10)
        p = Point(x, y)
        if not yard.contains(p) or lane.contains(p) or hs.contains(p): continue
        yield "vehicles/" + CARS[cars % len(CARS)], x, y, ground(x, y), r.uniform(0, 360), 1.0
        cars += 1