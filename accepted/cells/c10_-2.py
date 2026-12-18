"""c10_-2 — the Водопадите estate: 17 apartment blocks of 2000-2008.

The cell adds the everyday ground the map does not carry:
- paved entrance aprons at the main edge of every block;
- worn paved desire paths from the doors to the pavement / street edge;
- a small playground in the one open green pocket between the blocks;
- benches by the two bus stops, bollards at the two parking entrances.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c10_-2"
APRON_W, APRON_D = 4.0, 2.4         # entrance apron, m
PATH_W = 1.5                        # desire path width, m
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0.0,
       "carriageway": 0.0, "bare": .06}


def _edge_mid(b, i):
    ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = dy / L, -dx / L
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (dx / L, dy / L), (nx, ny), L


def _main_edge(b, ln=None, q=None):
    """Longest edge touching no neighbour; if a road point is given, prefer an
    edge whose outward normal looks at it."""
    best, bs = None, -1e9
    for e in b["edges"]:
        party = e.get("party", 0)
        (mx, my), (tx, ty), (nx, ny), L = _edge_mid(b, e["i"])
        s = e["len"] * (0 if party > .5 else 1)
        if ln is not None and party < .5:
            vx, vy = q.x - mx, q.y - my; vl = math.hypot(vx, vy) or 1
            if (nx * vx + ny * vy) / vl > .2: s += 40 - min(vl, 40)     # faces the street
        if s > bs: best, bs = e, s
    return best or b["edges"][0]


def _apron(b, box):
    nr = None
    c = Point(sum(p[0] for p in b["ring"]) / len(b["ring"]), sum(p[1] for p in b["ring"]) / len(b["ring"]))
    bd = 1e9
    for rd in R.drivable():
        ln = R.line(rd)
        d = ln.distance(c)
        if d < bd: bd, nr = d, (ln, ln.interpolate(ln.project(c)))
    e = _main_edge(b, *nr) if nr and bd < 45 else _main_edge(b)
    (mx, my), (tx, ty), (nx, ny), L = _edge_mid(b, e["i"])
    w = min(APRON_W, L * .55)
    cx, cy = mx + nx * (APRON_D / 2 + .05), my + ny * (APRON_D / 2 + .05)
    if R.in_lane(cx, cy, .6): return None, None, None
    ring = [(cx + u * tx * w / 2 + v * nx * APRON_D / 2, cy + u * ty * w / 2 + v * ny * APRON_D / 2)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g = Polygon(ring).intersection(box)
    return (g if g.area > 2 else None), (mx, my), (nx, ny)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != CELL: return
    box = cell_box(cell)
    doors = []
    for b in D.in_cell("buildings", cell):
        res = _apron(b, box)
        if res[0] is None: continue
        g, (mx, my), (nx, ny) = res
        m.drape("paving_slab", g, .15, 2.0)
        doors.append(((mx + nx * (APRON_D + .3), my + ny * (APRON_D + .3)), b))

    # ---- desire paths door -> pavement (stop at the street edge)
    sf = surfaces(cell)
    pav = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "cycleway")
                             if sf.get(k) is not None and not sf[k].is_empty]) if sf else Polygon()
    if not pav.is_empty:
        shapely.prepare(pav)
        for (dx, dy), b in doors:
            p = Point(dx, dy)
            if pav.contains(p): continue
            q = pav.exterior.interpolate(pav.exterior.project(p)) if pav.geom_type == "Polygon" else None
            if q is None:
                # multi polygon: nearest point over all exteriors
                best = None
                for poly in getattr(pav, "geoms", [pav]):
                    d = poly.exterior.distance(p)
                    if best is None or d < best[0]:
                        best = (d, poly.exterior.interpolate(poly.exterior.project(p)))
                if best is None: continue
                q = best[1]
            ln = LineString([(dx, dy), (q.x, q.y)])
            g = ln.buffer(PATH_W / 2, cap_style=2, join_style=2)
            g = g.difference(R._lane_area(.35)).intersection(box)
            if g.is_empty or g.area < 1: continue
            m.drape("paving", g, .15, 2.0)

    if lod >= 1: return

    # ---- playground in the open green pocket between the blocks
    pg = _playground(cell, sf)
    if pg is not None:
        m.drape("gravel", pg[0], .09, 2.0, color="#d8cbb2")


def _playground(cell, sf):
    """The open green pocket big enough for a playground, as a gravel pad; None if there is none."""
    r = rng(CELL, "play")
    box = cell_box(cell)
    bpolys = shapely.union_all([Polygon(b["ring"]).buffer(8) for b in D.in_cell("buildings", cell)])
    cands = []
    x0, y0, x1, y1 = box.bounds
    for _ in range(600):
        x, y = r.uniform(x0 + 6, x1 - 6), r.uniform(y0 + 6, y1 - 6)
        p = Point(x, y)
        if bpolys.contains(p): continue
        if R.in_lane(x, y, 2.0): continue
        c = None
        for k2 in ("grass", "yard", "wood", "bare"):
            g2 = sf.get(k2)
            if g2 is not None and not g2.is_empty and g2.contains(p): c = k2; break
        if c is None: continue
        if any(math.dist((x, y), c2) < 20 for c2 in cands): continue
        cands.append((x, y))
        if len(cands) >= 4: break
    if not cands: return None
    cx, cy = min(cands, key=lambda c: (min(math.dist(c, o) for o in cands if o != c) if len(cands) > 1 else 0))
    pg = Point(cx, cy).buffer(7.5, resolution=12)
    pg = pg.difference(bpolys).difference(R._lane_area(1.0)).intersection(box)
    return (pg, (cx, cy)) if (not pg.is_empty and pg.area > 60) else None


# ---------------------------------------------------------------- place
def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    bpolys = shapely.union_all([Polygon(b["ring"]).buffer(1.0) for b in D.in_cell("buildings", cell)])
    r = rng(CELL, "place")

    # ---- playground equipment around the centre found in build()
    pg = _playground(cell, surfaces(cell))
    if pg:
        cx, cy = pg[1]
        kinds = ["swing", "slide", "climbing_frame", "spring_rider"]
        for i, k in enumerate(kinds):
            a = math.radians(90 * i + r.uniform(-20, 20)); d = r.uniform(2.5, 4.5)
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
            if bpolys.contains(Point(x, y)) or R.in_lane(x, y, .8): continue
            yield "furniture/" + k, x, y, ground(x, y) + .09, r.uniform(0, 360), r.uniform(.92, 1.05)
        for i in range(2):                                    # benches and a bin at the edge
            a = math.radians(200 + 60 * i + r.uniform(-10, 10))
            x, y = cx + math.cos(a) * 6.5, cy + math.sin(a) * 6.5
            if bpolys.contains(Point(x, y)) or R.in_lane(x, y, .8): continue
            yield "furniture/bench_iron", x, y, ground(x, y) + .09, math.degrees(a) + 180 + r.uniform(-6, 6), 1.0
        bx, by = cx + 5.5, cy - 4.5
        if not bpolys.contains(Point(bx, by)) and not R.in_lane(bx, by, .8):
            yield "furniture/bin_steel", bx, by, ground(bx, by) + .09, r.uniform(0, 360), 1.0

    # ---- benches beside the two bus stops
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != CELL: continue
        x, y = p["x"], p["y"]
        rr = rng(round(x), round(y), "busbench")
        for t in (2.5, -2.5):
            bx, by = x + t * .8, y + t * .6
            if R.in_lane(bx, by, .6) or bpolys.contains(Point(bx, by)): continue
            yield "furniture/bench_iron", bx, by, ground(bx, by) + .13, rr.uniform(0, 360), 1.0

    # ---- bollards flanking the parking entrances
    for p in D.points.get("parking_entrance", []):
        if p.get("cell") != CELL: continue
        x, y = p["x"], p["y"]
        rr = rng(round(x), round(y), "bolls")
        for s in (-1.4, 1.4):
            bx, by = x + s * .7, y + s * .7
            if R.in_lane(bx, by, .4) or bpolys.contains(Point(bx, by)): continue
            yield "furniture/bollard", bx, by, ground(bx, by) + .06, rr.uniform(0, 360), 1.0