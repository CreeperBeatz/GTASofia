"""Hand-made details of cell c21_06 (Lozenets Centre, north half).

What lives here:
  - clotheslines with hanging laundry in the two big courtyards,
  - worn dirt paths across the courtyards (the yards are a paving/grass/soil
    mottle; these connect the doors to the gates),
  - pavement cafe (tables, parasols, chairs) by the "Lozenets waffle company"
    corner at Вежен / Николай Лилиев,
  - low garden fences along the road edges of the small houses on Николай
    Лилиев, with hedge rows and a gate gap,
  - a few cars parked in the garages' court (via place()).

Everything is guarded: nothing is built inside a building outline or in a
traffic lane, and the geometry stays inside the cell box.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import D, ground, rng
from ks import roads as R

CELL = "c21_06"

POST = "#6b6e70"          # galvanised fence / line posts
WIRE = "#5c5f62"
RAIL = "#74777a"
CLOTH = ["#98a2a8", "#a89a86", "#8a949c", "#a89878", "#93a08c"]   # muted laundry
PARASOL = "#8a4438"       # dusty terracotta, like the real cafe on Вейжен
TABLE = "#d8d3c8"
CHAIR = "#8f9a94"


# ---- small self-contained helpers (cells stand alone) ----------------------
def _clear(polys, x, y, r=.35):
    """True when (x, y) is at least r metres away from every building outline."""
    p = Point(x, y)
    return all(poly.distance(p) >= r for poly in polys)


def _on_lane(x, y):
    return R.in_lane(x, y)


def _tube(m, pts, r, color, sides=5, caps=True):
    m.tube("metal", pts, r, sides=sides, color=color, caps=caps)


def _cone(m, mat, x, y, z0, z1, r, color, sides=10):
    ring = [(x + r * math.cos(t), y + r * math.sin(t), z0)
            for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    for k in range(sides):
        m.tri(mat, [ring[k], ring[(k + 1) % sides], (x, y, z1)], color=color)


def _fence(m, p, q, h=.9, post_every=2.0, gate=1.6, posts=True):
    """Open two-rail fence from p to q (2D), following the terrain. Gate gap in the middle."""
    L = math.dist(p, q)
    if L < 1.2:
        return
    z0, z1 = ground(*p), ground(*q)
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    segs = [(0.0, 1.0)]
    if gate and L > 4:
        g = min(gate / L, .4)
        segs = [(0.0, .5 - g / 2), (.5 + g / 2, 1.0)]
    for u0, u1 in segs:
        n = max(1, round((u1 - u0) * L / post_every))
        us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
        if posts:
            for u in us:
                x, y = p[0] + d[0] * u * L, p[1] + d[1] * u * L
                z = z0 + (z1 - z0) * u
                _tube(m, [(x, y, z), (x, y, z + h)], .035, POST)
        for hz in (.38, h - .12):
            pts = []
            for u in us:
                x, y = p[0] + d[0] * u * L, p[1] + d[1] * u * L
                pts.append((x, y, z0 + (z1 - z0) * u + hz))
            _tube(m, pts, .014, RAIL, sides=4, caps=False)


def _clothesline(m, p, q, r, cloth=2):
    """Two posts, three sagging wires and a few sheets of laundry between them."""
    L = math.dist(p, q)
    if L < 2.5:
        return
    z0, z1 = ground(*p), ground(*q)
    for pt, z in ((p, z0), (q, z1)):
        _tube(m, [(pt[0], pt[1], z), (pt[0], pt[1], z + 1.9)], .035, POST)
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    for h in (1.8, 1.5, 1.2):
        pts = []
        for t in np.linspace(0, 1, 9):
            x, y = p[0] + d[0] * t * L, p[1] + d[1] * t * L
            pts.append((x, y, z0 + (z1 - z0) * t + h - .09 * math.sin(math.pi * t)))
        _tube(m, pts, .006, WIRE, sides=3, caps=False)
    # laundry hanging from the middle wire
    n = min(cloth, max(1, int(L / 1.4)))
    for i in range(n):
        t = (i + .5) / n + r.uniform(-.06, .06)
        t = min(.92, max(.08, t))
        x, y = p[0] + d[0] * t * L, p[1] + d[1] * t * L
        zt = z0 + (z1 - z0) * t + 1.5 - .09 * math.sin(math.pi * t)
        w, hgt = r.uniform(.55, .85), r.uniform(.7, 1.0)
        col = r.choice(CLOTH)
        a = (x - d[1] * w / 2, y + d[0] * w / 2)
        b = (x + d[1] * w / 2, y - d[0] * w / 2)
        nrm = (d[1], -d[0])                     # normal of the sheet plane
        # double-sided sheet: two planes 6 mm apart, each facing outwards
        for s, flip in ((.003, True), (-.003, False)):
            a2 = (a[0] + nrm[0] * s, a[1] + nrm[1] * s)
            b2 = (b[0] + nrm[0] * s, b[1] + nrm[1] * s)
            if flip:
                m.quad("fabric", (b2[0], b2[1], zt), (a2[0], a2[1], zt),
                       (a2[0], a2[1], zt - hgt), (b2[0], b2[1], zt - hgt), color=col)
            else:
                m.quad("fabric", (a2[0], a2[1], zt), (b2[0], b2[1], zt),
                       (b2[0], b2[1], zt - hgt), (a2[0], a2[1], zt - hgt), color=col)


def _worn_path(m, pts, w=.75, color="#bfb4a0"):
    """Worn dirt footpath: a soft buffer of the line laid just above the yard."""
    g = LineString(pts).buffer(w, cap_style=1, join_style=1)
    m.drape("gravel", g, dz=.08, color=color)


def _cafe_table(m, x, y, rot, r, parasol=True):
    z = ground(x, y)
    _tube(m, [(x, y, z), (x, y, z + .72)], .045, "#6f7274")           # leg
    m.tube("metal", [(x, y, z + .70), (x, y, z + .74)], .38, sides=10, color=TABLE)
    if parasol:
        _tube(m, [(x + .1, y, z), (x + .1, y, z + 2.25)], .03, "#6f7274")
        _cone(m, "fabric", x + .1, y, z + 1.95, z + 2.30, 1.15, PARASOL, sides=10)
    for k in range(2):
        a = math.radians(rot + 90 + 180 * k)
        cx, cy = x + .8 * math.cos(a), y + .8 * math.sin(a)
        m.box("plastic", (cx, cy, z + .21), (.4, .42, .06), rot=math.degrees(a), color=CHAIR)
        m.box("plastic", (cx, cy, z + .42), (.4, .42, .40), rot=math.degrees(a), color=CHAIR)


# ---- the cell ---------------------------------------------------------------
def build(cell, m, lod):
    if lod:
        return                                        # nothing extra at lod1
    r = rng(cell)
    polys = [b.poly() for b in D.buildings if b.cell == cell]

    # -- clotheslines in the courtyards --------------------------------------
    lines = [((2540, -334), (2547, -332)),           # court behind Бунтовник 6-7
             ((2543, -337), (2546, -339))]           # ... a second one south of it
    for p, q in lines:
        if all(_clear(polys, *pt, .4) for pt in (p, q)) and not any(_on_lane(*pt) for pt in (p, q)):
            _clothesline(m, p, q, r, cloth=3)

    # -- worn paths through the courts ---------------------------------------
    for pts in ([(2538, -332), (2541, -333), (2545, -335)],
                [(2525, -287), (2529, -290), (2532, -292)],
                [(2425, -278), (2425, -275), (2425.5, -273)]):
        pts = [p for p in pts if _clear(polys, *p, .2) and not _on_lane(*p)]
        if len(pts) >= 2:
            _worn_path(m, pts)

    # -- pavement cafe by the waffle place (Вейжен corner) -------------------
    for (x, y, rot) in ((2425.3, -274.2, 35), (2426.6, -275.6, 60)):
        if _clear(polys, x, y, .5) and not _on_lane(x, y):
            _cafe_table(m, x, y, rot, r, parasol=True)

    # -- low garden fences on the road edges of the small houses -------------
    for bid in ("w302055903", "w302055896", "w302055910"):
        b = D.by_id.get(bid)
        if b is None or b.cell != cell:
            continue
        road_edges = [e for e in b.edges if e.get("road") and e.get("road_dist", 99) < 13
                      and e.get("party", 0) < .5 and e["len"] > 6]
        if not road_edges:
            continue
        e = min(road_edges, key=lambda e: e["road_dist"])
        i = e["i"]
        p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        n = np.array(e["normal"], float)
        off = 1.15                                   # fence stands 1.15 m out from the wall
        p2, q2 = p + n * off, q + n * off
        if not (_clear(polys, *p2, .25) and _clear(polys, *q2, .25)):
            continue
        _fence(m, tuple(p2), tuple(q2), h=.85, gate=1.7)
        # hedge row just inside the fence, split by the gate
        L = float(np.hypot(*(q2 - p2)))
        d = (q2 - p2) / L
        for u0, u1 in ((0.06, .44), (.56, .94)):
            a, bb = p2 + d * u0 * L, p2 + d * u1 * L
            ln = math.dist(a, bb)
            if ln < 1.0 or not _clear(polys, *(a + (bb - a) / 2), .25):
                continue
            z = ground(*a)
            m.box("hedge", ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2, z + .28),
                  (ln, .3, .56), rot=math.degrees(math.atan2(d[1], d[0])), color="#5a7a48")


def place(cell):
    """A few cars in the garage court by Николай Лилиев (not duplicated by the
    vehicle module: the service lane is too narrow for its kerbside logic)."""
    r = rng(cell, "cars")
    out = []
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    spots = [(2516.5, -279.5, 61), (2518, -287, 240), (2520.5, -286, 240), (2515.5, -276.5, 61)]
    for x, y, rot in spots:
        if not _clear(polys, x, y, .8):
            continue
        if _on_lane(x, y):
            q = R.push_out(x, y, .35)
            if q is None:
                continue
            x, y = q
            if not _clear(polys, x, y, .8):
                continue
        name = r.choice(["hatch", "logan", "compact", "saloon"])
        out.append(("vehicles/" + name, x, y, ground(x, y), rot + r.uniform(-6, 6), 1.0))
    return out