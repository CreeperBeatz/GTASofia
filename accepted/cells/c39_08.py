"""c39_08 (Geo Milev South, blk.250 + the plot south of it): the handmade details.

- the construction plot (w1496268523, the areas module leaves as bare ground) gets a temporary
  corrugated-metal fence with an open gate towards the street, a gravel floor and a soil heap;
- worn desire paths across the big empty yard between the blocks;
- a few benches and a bin along the path south of the blocks.
Everything follows the terrain; nothing stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
import ks.roads as RO

# the construction plot, clipped to this cell (the map polygon runs 10 m into the next cell)
SITE = Polygon([[6091.8, 209.9], [6086.3, 190.7], [6106.5, 187.2], [6111.4, 205.6]])
GATE = (6096.4, 189.0)          # open gate towards the street, on the south edge
GATE_W = 1.8                    # half width of the opening
FENCE_H = 2.0                   # temporary site fence
PANEL_W = 2.5                   # one corrugated sheet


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


def _site_fence(m, ring, lane, houses, r, lod):
    """Temporary corrugated-metal site fence: sheets on posts, open gate at GATE."""
    pts = _resample(list(ring) + [tuple(ring[0])], PANEL_W if lod == 0 else 8.0)
    for a, b in zip(pts[:-1], pts[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if math.dist((mx, my), GATE) < GATE_W: continue                       # the gate opening
        seg = LineString([a, b])
        if lane.intersects(seg) or houses.intersects(seg): continue           # no sheet through a lane or a house
        L = math.dist(a, b)
        if L < .3: continue
        za, zb = ground(*a), ground(*b)
        zc = (za + zb) / 2
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        tint = r.choice(("#9aa0a4", "#8d9498", "#a2a29b"))                   # dusty galvanised sheets
        m.box("metal", (mx, my, zc + FENCE_H / 2), (L, .04, FENCE_H), rot=ang, color=tint)
        if lod == 0:
            m.box("metal_dark", (mx, my, zc + FENCE_H + .02), (L, .07, .05), rot=ang, color="#5c6063")
    if lod == 0:                                                              # posts, plus two heavy gate posts
        for x, y in pts[:-1]:
            if math.dist((x, y), GATE) < GATE_W: continue
            m.box("metal_dark", (x, y, ground(x, y) + (FENCE_H + .1) / 2), (.08, .08, FENCE_H + .1), rot=0, color="#4e5255")
        ea = math.atan2(187.2 - 190.7, 6106.5 - 6086.3)                       # direction of the south edge
        for s in (-1, 1):
            gx, gy = GATE[0] + s * (GATE_W + .35) * math.cos(ea), GATE[1] + s * (GATE_W + .35) * math.sin(ea)
            m.box("metal_dark", (gx, gy, ground(gx, gy) + 1.15), (.12, .12, 2.3), rot=0, color="#43474a")


def _worn(m, cell, segs, r, lod):
    """Worn dirt paths: the lines people actually walk (crossing -> bench) plus a couple of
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


WALK = [((6055.7, 172.5), (6060.0, 112.0)),       # crossing -> bench by the trees
        ((6109.2, 184.3), (6085.0, 110.0)),       # site gate -> bench
        ((6113.1, 179.0), (6130.0, 108.0))]


def build(cell, m, lod):
    r = rng(cell, "detail")
    lane, houses = _lane_and_houses(cell)
    plot = SITE.intersection(box(*D.cells[cell]["bounds"]))
    m.drape("gravel", plot, dz=.04, step=2.0 if lod == 0 else 4.0)            # the prepared site floor
    _site_fence(m, list(plot.exterior.coords), lane, houses, r, lod)
    if lod == 0:                                                              # a soil heap inside the plot
        cx, cy = 6097.5, 194.5
        for rad, h, col in ((3.4, .45, "#6f6152"), (2.1, .9, "#7a6a52")):
            ring = [(cx + rad * math.cos(t), cy + rad * .8 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
            m.prism("soil", ring, ground(cx, cy), ground(cx, cy) + h, top=True, color=col)
    _worn(m, cell, WALK, r, lod)


def place(cell):
    g = ground
    yield "furniture/bench", 6060.0, 112.0, g(6060.0, 112.0) + .06, 90.0, 1.0
    yield "furniture/bench", 6085.0, 110.0, g(6085.0, 110.0) + .06, 265.0, 1.0
    yield "furniture/bin_steel", 6087.5, 111.0, g(6087.5, 111.0) + .06, 0.0, 1.0
    yield "furniture/bench", 6130.0, 108.0, g(6130.0, 108.0) + .06, 275.0, 1.0