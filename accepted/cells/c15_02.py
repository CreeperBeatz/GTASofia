"""c15_02 - the park's middle stretch between bul. Petko Yu. Todorov and the pond:
community garden plots (leisure=garden) east of the boulevard, the two-storey park cafe
(m2127718906) with its terrace, playgrounds and sheds.

What this file adds:
  * the two mapped garden plots fenced with low wooden posts + two rails, with raised
    soil beds and a few stakes inside (allotment look, photo 109 kind of thing);
  * a small paved terrace with tables and a parasol south of the park cafe;
  * nothing else - benches, bins, lamps, trees, playgrounds come from data + shared modules.
"""
import math
from shapely.geometry import Polygon, Point
from ks import D, ground, rng

POST = "#7d6244"          # weathered chestnut posts
RAIL = "#8a6a42"
SOIL = "#6b5238"
BED = "#8a6a42"
DECK = "#b6b0a1"
WOOD = "#8a6a42"
SEAT = "#9a8a72"
STEEL = "#6a6f72"
PARASOL = "#5c6a48"


def _areas(cell, kind):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == kind:
            out.append(Polygon(a["ring"], a.get("holes") or []))
    return out


def _garden(m, g, r):
    """low fence round a plot + raised beds inside"""
    ring = list(g.exterior.coords)[:-1]
    z0 = float(ground(ring[0][0], ring[0][1]))
    # posts every ~2.5 m, two rails
    acc = 0.0
    nxt = 0.0
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 1e-6:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        s = nxt
        while s <= L:
            x, y = p[0] + d[0] * s, p[1] + d[1] * s
            zg = float(ground(x, y))
            m.box("wood", (x, y, zg + 0.45), (0.09, 0.09, 0.90), 0, POST)
            s += 2.5
        nxt = s - L
        for h in (0.45, 0.80):
            m.sweep("wood", [(-0.02, h - 0.04), (0.02, h - 0.04), (0.02, h + 0.04), (-0.02, h + 0.04)], [p, q],
                    closed=True, z=lambda xs, ys: ground(xs, ys) + 0.02, color=RAIL)
    # raised beds: 3 rows along the long axis
    x0, y0, x1, y1 = g.bounds
    along_x = (x1 - x0) >= (y1 - y0)
    rows = 3 if along_x else 3
    for k in range(rows):
        t = (k + 0.5) / rows
        if along_x:
            c = (x0 + 1.5 + (x1 - x0 - 3.0) * 0.5, y0 + 1.2 + (y1 - y0 - 2.4) * t)
            sx, sy = (x1 - x0) - 3.0, 1.1
        else:
            c = (x0 + 1.2 + (x1 - x0 - 2.4) * t, y0 + 1.5 + (y1 - y0 - 3.0) * 0.5)
            sx, sy = 1.1, (y1 - y0) - 3.0
        if sx < 1 or sy < 0.8:
            continue
        zg = float(ground(*c))
        m.box("wood", (c[0], c[1], zg + 0.16), (sx, sy, 0.32), 0, BED)
        m.box("soil", (c[0], c[1], zg + 0.30), (sx - 0.12, sy - 0.12, 0.06), 0, SOIL)
        # rows of low plants so the beds are not bare wood
        np_ = max(2, int(sx // 1.6)) if along_x else max(2, int(sy // 1.6))
        for k2 in range(np_):
            if along_x:
                px, py = c[0] - sx / 2 + (k2 + 0.5) * sx / np_, c[1] + r.uniform(-0.2, 0.2)
            else:
                px, py = c[0] + r.uniform(-0.2, 0.2), c[1] - sy / 2 + (k2 + 0.5) * sy / np_
            zg2 = float(ground(px, py))
            m.box("leaf", (px, py, zg2 + 0.44), (r.uniform(0.4, 0.6), r.uniform(0.4, 0.6),
                                                 r.uniform(0.2, 0.34)), 0,
                  r.choice(["#5d7340", "#6d8248", "#55693a"]))
    # a couple of stakes / a trellis at the shed corner
    for k in range(3):
        x, y = x0 + 1.0 + k * 1.6, y1 - 1.0
        zg = float(ground(x, y))
        m.box("wood", (x, y, zg + 0.7), (0.05, 0.05, 1.4), 0, POST)


def _table(m, x, y, z, rot, r):
    m.box("metal", (x, y, z + 0.02), (0.46, 0.46, 0.04), rot, STEEL)
    m.box("metal", (x, y, z + 0.38), (0.07, 0.07, 0.72), rot, STEEL)
    ring = [(x + 0.40 * math.cos(a), y + 0.40 * math.sin(a))
            for a in [i / 9 * 2 * math.pi for i in range(9)]]
    m.prism("wood", ring, z + 0.74, z + 0.775, color=SEAT)
    for k in range(3):
        a = rot + k * 2 * math.pi / 3 + r.uniform(-0.2, 0.2)
        cx, cy = x + 0.78 * math.cos(a), y + 0.78 * math.sin(a)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.box("metal", (cx, cy, z + 0.22), (0.32, 0.32, 0.03), 0, STEEL)
        m.box("metal", (cx, cy, z + 0.45), (0.06, 0.06, 0.44), 0, STEEL)
        m.box("wood", (cx, cy, z + 0.68), (0.40, 0.38, 0.035), a, SEAT)
        m.box("wood", (cx - 0.18 * c, cy - 0.18 * s, z + 0.86), (0.035, 0.38, 0.34), a, SEAT)


def build(cell, m, lod):
    r = rng(cell, "garden")
    for g in _areas(cell, "leisure=garden"):
        if lod > 0:
            continue
        _garden(m, g, r)
    # park cafe terrace: paved patch + tables south of m2127718906
    cafe = next((b for b in D.in_cell("buildings", cell) if b["id"] == "m2127718906"), None)
    if cafe is None or lod > 0:
        return
    cx, cy = cafe["centre"]
    bx0, by0, bx1, by1 = Polygon(cafe["ring"]).bounds
    # terrace on the side facing the playground / path (south-west of the building)
    tx, ty = (bx0 + bx1) / 2 - 1.0, by0 - 4.0
    terr = Polygon([(tx - 4.0, ty - 2.5), (tx + 4.0, ty - 2.5), (tx + 4.0, ty + 2.5), (tx - 4.0, ty + 2.5)])
    m.polygon("paving", terr.exterior.coords, z=lambda xs, ys: ground(xs, ys) + 0.10, color=DECK)
    for i, off in enumerate((-2.4, 0.0, 2.4)):
        x, y = tx + off, ty
        if Polygon(cafe["ring"]).buffer(1.0).covers(Point(x, y)):
            continue
        _table(m, x, y, float(ground(x, y)) + 0.10, r.uniform(0, 360), r)
    m.box("metal", (tx, ty + 1.6, float(ground(tx, ty)) + 1.25), (0.05, 0.05, 2.5), 0, STEEL)
    m.revolve("fabric", [(0.0, 2.55), (0.5, 2.44), (1.25, 2.16), (1.36, 2.10)],
              (tx, ty + 1.6, float(ground(tx, ty))), 10, color=PARASOL, smooth=False)