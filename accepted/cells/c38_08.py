"""c38_08 (Geo Milev South, blk.45/46/251 + school + ДГ №183): the handmade details the shared
modules do not know about.

- the kindergarten plot (amenity=kindergarten w400890218, the areas module leaves as plain ground)
  gets its painted palissade fence with a gate towards the street, and a little playground;
- worn desire paths across the courtyards between the panel blocks (dirt, 2 cm above the yard);
- a bench and a bin by the kindergarten gate.
Everything follows the terrain; nothing stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
import ks.roads as RO

# the kindergarten plot, clipped to this cell (the map polygon runs 20 m into the next cell)
KG = Polygon([[6011.8, 71.2], [5947.9, 88.5], [5928.4, 18.2], [5989.1, 0.8], [6004.0, 22.4], [6020.0, 43.1], [6003.8, 51.1]])
GATE = (5958.0, 9.5)           # the gate towards the street, on the SW edge
GATE_W = 2.4                   # half width of the opening
PALISSADE = ("#79a988", "#6f9a80", "#84a88e", "#7aa78f")
FENCE_H = 1.8


def _resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        n = max(1, math.ceil(L / step))
        for i in range(1, n + 1):
            P.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    return P


def _lane_and_houses(cell):
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                        if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)])
    houses = unary_union([Polygon(b["ring"]).buffer(.25) for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    shapely.prepare(lane); shapely.prepare(houses)
    return lane, houses


def _palissade(m, ring, lane, houses, r, lod):
    """Painted wooden palissade along a closed ring: posts, one board run per step, a gap at the gate."""
    step = 2.5 if lod == 0 else 8.0
    pts = _resample(list(ring) + [tuple(ring[0])], step)
    for a, b in zip(pts[:-1], pts[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if math.dist((mx, my), GATE) < GATE_W: continue                       # the gate opening
        seg = LineString([a, b])
        if lane.intersects(seg) or houses.intersects(seg): continue           # no board through a lane or a house
        L = math.dist(a, b)
        if L < .3: continue
        za, zb = ground(*a), ground(*b)
        zc = (za + zb) / 2
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        col = r.choice(PALISSADE)
        m.box("wood", (mx, my, zc + FENCE_H / 2), (L, .05, FENCE_H), rot=ang, color=col)
        if lod == 0:
            m.box("wood", (mx, my, zc + .07), (L, .08, .14), rot=ang, color=r.choice(PALISSADE))
    if lod == 0:                                                              # posts on the step points
        for x, y in pts[:-1]:
            if math.dist((x, y), GATE) < GATE_W: continue
            if lane.contains(Point(x, y)) or houses.buffer(.3).contains(Point(x, y)): continue
            m.box("wood", (x, y, ground(x, y) + (FENCE_H + .18) / 2), (.1, .1, FENCE_H + .18), rot=0, color="#6b5844")


def _worn(m, cell, segs, r, lod):
    """Worn dirt paths: the lines people actually walk (crossing -> gate/bench) plus a couple of
    random chords, draped as soil over whatever ground the courtyard is made of."""
    s = surfaces(cell)
    base = s.get("yard")
    if base is None: return
    if s.get("grass") is not None and not s["grass"].is_empty: base = unary_union([base, s["grass"]])
    cut = unary_union([s[k] for k in ("building", "carriageway", "parking", "path_paved", "pavement",
                                      "tram_bed", "steps") if s.get(k) is not None and not s[k].is_empty])
    free = base.difference(cut.buffer(.3))
    strips = [st for st in (LineString([a, b]).buffer(1.0, cap_style=2).intersection(free) for a, b in segs)
              if not st.is_empty and st.area > 15]
    if lod == 0:
        parts = [g for g in (free.geoms if free.geom_type.startswith("Multi") else [free]) if g.area > 250]
        parts.sort(key=lambda g: -g.area)
        for g in parts[:4]:
            xy = np.asarray(g.exterior.coords)[:-1]
            i, j = r.randrange(len(xy)), r.randrange(len(xy))
            if i == j: continue
            st = LineString([xy[i], xy[j]]).buffer(1.1, cap_style=2).intersection(g)
            if not st.is_empty and st.area > 20: strips.append(st)
    else:
        strips = strips[:2]
    if not strips: return
    m.drape("soil", unary_union(strips), dz=.10, step=2.0 if lod == 0 else 4.0)


WALK = [((5958.0, 9.5), (5975.5, 65.7)),          # kindergarten gate -> bench in the yard
        ((5911.2, 107.6), (5945.0, 150.0)),       # crossing -> between the panel blocks
        ((5925.8, 102.8), (5960.0, 160.0))]


def build(cell, m, lod):
    r = rng(cell, "detail")
    lane, houses = _lane_and_houses(cell)
    ring = KG.intersection(box(*D.cells[cell]["bounds"])).exterior.coords
    _palissade(m, list(ring), lane, houses, r, lod)
    _worn(m, cell, WALK, r, lod)


def place(cell):
    g = ground
    yield "furniture/slide", 5968.0, 20.0, g(5968.0, 20.0), 200.0, 1.0
    yield "furniture/swing", 5977.0, 25.0, g(5977.0, 25.0), 20.0, 1.0
    yield "furniture/bench", 5975.5, 65.7, g(5975.5, 65.7), 315.0, 1.0
    yield "furniture/bench", 5952.0, 12.0, g(5952.0, 12.0), 150.0, 1.0
    yield "furniture/bin_steel", 5962.0, 10.0, g(5962.0, 10.0), 0.0, 1.0