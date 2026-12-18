"""c59_-17 Gorublyane centre, villa quarter between Tsvetna gradina, Mintzukhar, Iskar
and the Osvobozhdenie diagonal: 1-3 floor houses of the 1950s-90s with 4-12 m gardens,
garage rows behind the houses, sheds, a small hotel-restaurant on Tsvetna gradina and a
2-floor polyclinic on Iskar. The shared modules leave the gardens as bare grass, so this
file lays what a person walking the street sees: worn paving slabs from gate to front
door, low fences and hedges of the plot edge (metal tube, plastered brick, or open with
a flower bed), concrete/driveway pads to the garages, clothes lines in the side yards,
flower beds at the gates, and the hotel's cafe tables on the pavement.

Sizes in metres, heights from ground(x, y); dz keeps every new surface >= 2 cm apart.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c59_-17"
BOX = sbox(10000, -5000, 10200, -4800)

PATH_DZ, GRAVEL_DZ, SOIL_DZ, BED_DZ = .09, .08, .10, .12   # grass is .06, pavement .13
FENCE_H, POST_STEP = 1.05, 2.4                             # metal tube fence
WALL_H = .55                                               # low plastered plot wall
HEDGE_H = 1.15
METAL, METAL_DARK = "#8d9294", "#6e7375"
WALL_COL = ["#cfc6b4", "#c9c2b2", "#d6cdbc"]               # sun-faded plaster of plot walls
PATH_COL = "#b9b4a6"                                       # worn square slabs
GARAGE_ROADS = ("garage", "garages")
HOUSE_KINDS = ("house", "apartments", "yes", None)


def _house(b):
    return b.kind in HOUSE_KINDS and (b.levels or 1) >= 1


def _edge(b):
    """(p, q, outward normal, length, angle deg) of the edge that faces the street."""
    e = b.main_edge()
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    n = e["normal"]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    return (p[0], p[1]), (q[0], q[1]), (n[0], n[1]), L, ang


def _plot_offset(mid, n, surf, kinds=("pavement",), far=14.0):
    """Distance from the wall along n to the plot line: the first sample that lands on one
    of `kinds` (pavement, yard ...). None when the carriageway comes first or nothing is
    found within `far` (no garden edge on this side)."""
    road = surf.get("carriageway")
    if road is not None:
        shapely.prepare(road)
    polys = []
    for k in kinds:
        g = surf.get(k)
        if g is not None:
            shapely.prepare(g)
            polys.append(g)
    if not polys:
        return None
    s = .4
    while s < far:
        pt = Point(mid[0] + n[0] * s, mid[1] + n[1] * s)
        if road is not None and road.contains(pt):
            return None                      # the road comes before any garden edge
        for g in polys:
            if g.contains(pt):
                return max(.4, s - .1)
        s += .25
    return None


def _box(m, mat, x, y, z, sx, sy, sz, rot, color=None):
    m.box(mat, (x, y, z), (sx, sy, sz), rot, color)


_UNION = None


def _build_union():
    """All footprints of the cell as one polygon: new paving must not run through walls."""
    global _UNION
    if _UNION is None:
        ps = [Polygon(b.ring) for b in D.buildings if b.cell == CELL]
        _UNION = shapely.union_all(ps).intersection(BOX) if ps else sbox(0, 0, 0, 0)
    return _UNION


def _clear(g):
    u = _build_union()
    return g.difference(u) if not u.is_empty else g


def _fence(m, surf, b, r, p, q, n, L, ang):
    """Low fence along the plot line: metal tube, plastered wall or open with flower beds."""
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    s = _plot_offset(mid, n, surf)
    if s is None:
        return
    off = s + .1
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    kind = r.choice(["metal", "metal", "wall", "open", "hedge"])
    gate = 1.6
    runs = [(0.0, L / 2 - gate / 2), (L / 2 + gate / 2, L)] if L > gate + 3 else [(0.0, L)]
    if kind == "open":
        _beds(m, mid, n, (ux, uy), off, L, r)
        return
    for a0, a1 in runs:
        ln = a1 - a0
        if ln < .8:
            continue
        cx, cy = p[0] + n[0] * off + ux * (a0 + a1) / 2, p[1] + n[1] * off + uy * (a0 + a1) / 2
        if not BOX.buffer(-.4).contains(Point(cx, cy)):
            continue
        zg = ground(cx, cy)
        if kind == "wall":
            _box(m, "plaster", cx, cy, zg + WALL_H / 2, ln, .24, WALL_H, ang, r.choice(WALL_COL))
        elif kind == "hedge":
            _box(m, "hedge", cx, cy, zg + HEDGE_H / 2, ln, .5, HEDGE_H, ang, "#6b7a60")
        else:
            npos = max(2, int(ln / POST_STEP) + 1)
            for k in range(npos):
                t = a0 + ln * (k + .5) / npos
                x, y = p[0] + n[0] * off + ux * t, p[1] + n[1] * off + uy * t
                if BOX.buffer(-.3).contains(Point(x, y)):
                    _box(m, "metal", x, y, ground(x, y) + FENCE_H / 2, .06, .06, FENCE_H, ang, METAL)
            for v in (.55, .95):
                _box(m, "metal_dark", cx, cy, ground(cx, cy) + v, ln, .045, .045, ang, METAL_DARK)
    _beds(m, mid, n, (ux, uy), off, L, r)


def _beds(m, mid, n, u, off, L, r):
    """Flower bed either side of the gate: soil with a gravel rim."""
    if r.random() < .45:
        return
    for side in (-1, 1):
        cx = mid[0] + n[0] * (off - .8) + u[0] * side * 1.5
        cy = mid[1] + n[1] * (off - .8) + u[1] * side * 1.5
        g = _clear(sbox(cx - .9, cy - .55, cx + .9, cy + .55).intersection(BOX))
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("gravel", g.buffer(.22, join_style=2).difference(g), GRAVEL_DZ - .01, 1.0)
        m.drape("soil", g, SOIL_DZ, 1.0)


def _path(m, b, mid, n, s):
    """Worn slab path from the front door to the gate and a step onto the pavement."""
    ln = s + .6
    a = (mid[0] + n[0] * .05, mid[1] + n[1] * .05)
    bpt = (mid[0] + n[0] * ln, mid[1] + n[1] * ln)
    g = _clear(LineString([a, bpt]).buffer(.55, cap_style=2).intersection(BOX))
    if g.is_empty:
        return
    m.drape("paving_slab", g, PATH_DZ, 1.0, PATH_COL)


def _drive(m, mid, n, s, r, ang):
    """Concrete or gravel pad from the road to a garage door."""
    ln = max(2.0, s - .2)
    w = 2.8
    g = _clear(LineString([(mid[0] + n[0] * .2, mid[1] + n[1] * .2),
                           (mid[0] + n[0] * ln, mid[1] + n[1] * ln)]).buffer(w / 2, cap_style=2, join_style=2).intersection(BOX))
    if g.is_empty:
        return
    m.drape("gravel" if r.random() < .4 else "concrete", g, GRAVEL_DZ, 2.0)


def _clothes_line(m, mid, n, u, L, surf, r):
    """Two poles and a wire in the side yard, clamped to the plot and kept off the lanes."""
    side = r.choice((-1, 1))
    spread = min(5.2, max(2.0, L - 2.0))
    tc = side * max(0.0, L / 2 - spread / 2 - .8)
    pav = surf.get("pavement")
    pts = []
    for t in (tc - spread / 2, tc + spread / 2):
        x, y = mid[0] + n[0] * 1.2 + u[0] * t, mid[1] + n[1] * 1.2 + u[1] * t
        if not BOX.buffer(-1).contains(Point(x, y)) or R.in_lane(x, y):
            return
        if pav is not None and pav.contains(Point(x, y)):
            return
        if any(Polygon(b.ring).buffer(.3).contains(Point(x, y)) for b in D.buildings if b.cell == CELL):
            return
        pts.append((x, y))
    for x, y in pts:
        _box(m, "metal", x, y, ground(x, y) + 1.1, .06, .06, 2.2, 0, METAL_DARK)
    cx, cy = (pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2
    _box(m, "rail", cx, cy, max(ground(*pts[0]), ground(*pts[1])) + 2.05, spread, .02, .02,
         math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])), METAL_DARK)


def _table(m, x, y):
    zg = ground(x, y) + .13
    _box(m, "wood", x, y, zg + .72, .72, .72, .05, 0, "#8a6a48")
    _box(m, "metal", x, y, zg + .36, .07, .07, .72, 0, METAL_DARK)


def build(cell, m, lod):
    if cell != CELL or lod != 0:
        return
    surf = surfaces(cell)
    for b in D.buildings:
        if b.cell != CELL:
            continue
        r = rng(b.id, "garden")
        p, q, n, L, ang = _edge(b)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if not BOX.buffer(-.5).contains(Point(mid[0] + n[0] * 2, mid[1] + n[1] * 2)):
            continue
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        if b.kind in GARAGE_ROADS:
            s = _plot_offset(mid, n, surf, ("pavement", "yard"))
            if s:
                _drive(m, mid, n, s, r, ang)
            continue
        s = _plot_offset(mid, n, surf)
        if b.kind == "restaurant":
            if s:
                for k, t in enumerate((-6.0, -2.5, 2.5, 6.0)):
                    x, y = mid[0] + n[0] * (s + .6) + u[0] * t, mid[1] + n[1] * (s + .6) + u[1] * t
                    if not R.in_lane(x, y) and BOX.contains(Point(x, y)):
                        _table(m, x, y)
            continue
        if not _house(b):
            if b.kind == "hospital" and s:
                _path(m, b, mid, n, s)
            continue
        if s and s < 13 and L > 4:
            _path(m, b, mid, n, s)
            _fence(m, surf, b, r, p, q, n, L, ang)
            if r.random() < .4:
                _clothes_line(m, mid, n, u, L, surf, r)
        elif r.random() < .5:
            _clothes_line(m, mid, n, u, L, surf, r)


# cars and bins stand where the shared vehicles module leaves nothing: in the garage
# yards and at the garage rows, checked against the lanes and the pavements
def place(cell):
    if cell != CELL:
        return
    surf = surfaces(cell)
    pav = surf.get("pavement")
    if pav is not None:
        shapely.prepare(pav)
    cars = ["punto", "hatch", "logan", "saloon", "wagon", "hatch5", "compact", "suzuki", "merc", "q7"]
    ci = 0
    for b in D.buildings:
        if b.cell != CELL or b.kind not in GARAGE_ROADS + ("house", "yes"):
            continue
        r = rng(b.id, "yard")
        if b.kind not in GARAGE_ROADS and r.random() > .22:
            continue
        p, q, n, L, ang = _edge(b)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        garage = b.kind in GARAGE_ROADS
        s = _plot_offset(mid, n, surf, ("pavement", "yard") if garage else ("pavement",))
        if not s:
            continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        for t in ((-3.6, 3.6) if garage else (2.6,)):
            d = max(2.7, s - .8) if garage else max(1.6, s - 1.2)
            x, y = mid[0] + n[0] * d + ux * t, mid[1] + n[1] * d + uy * t
            if R.in_lane(x, y) or (pav and pav.contains(Point(x, y))):
                continue
            if any(Polygon(bb.ring).buffer(.4).contains(Point(x, y)) for bb in D.buildings if bb.cell == CELL):
                continue
            if not BOX.buffer(-1).contains(Point(x, y)):
                continue
            push = R.push_out(x, y, .8)
            if push:
                x, y = push
            rot = ang + (90 if r.random() < .5 else -90) if garage else ang
            yield "vehicles/" + cars[ci % len(cars)], x, y, ground(x, y), rot, 1.0
            ci += 1
    for bid, name in (("w175971257", "furniture/container_green"), ("w417725726", "furniture/container"), ("w417726670", "furniture/container_green"),
                      ("w175966909", "furniture/container")):
        b = D.by_id[bid]
        p, q, n, L, ang = _edge(b)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        x, y = mid[0] + n[0] * 2.0 + (q[0] - p[0]) / L * (L / 2 - 1.2), mid[1] + n[1] * 2.0 + (q[1] - p[1]) / L * (L / 2 - 1.2)
        if not R.in_lane(x, y) and not (pav and pav.contains(Point(x, y))) and BOX.buffer(-1).contains(Point(x, y)):
            yield name, x, y, ground(x, y), ang, 1.0
    spots = [(10070.5, -4921.5, 15)]
    for bid, t in (("w341963271", 2.0), ("w1056599522", 4.0)):
        b = D.by_id[bid]
        p, q, n, L, ang = _edge(b)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        s = _plot_offset(mid, n, surf)
        if not s:
            continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        spots.append((mid[0] + n[0] * (s + .9) + ux * t, mid[1] + n[1] * (s + .9) + uy * t, ang + 90))
    for x, y, rot in spots:
        if R.in_lane(x, y) or any(Polygon(bb.ring).buffer(.3).contains(Point(x, y)) for bb in D.buildings if bb.cell == CELL):
            continue
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0