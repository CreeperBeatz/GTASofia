"""c46_-1  Mladost 1 south-east, north block: Mega Park office + Sofia Press.

Mega Park (w219670504) is drawn by the office curtain archetype in pale grey;
photo w191124979_1 shows dark blue-green glass with maroon-red cladding panels
in a dense checker. This module lays those panels over the block's ring (the
map parts are interior to it), and adds the entrance plaza, the tree-lined
pavement and the printing-works yard.
"""
import math
import shapely
from ks import Wall, D, ground, rng
from ks import roads as R

CELL = "c46_-1"
BX = D.cells[CELL]["bounds"]

MAROON = "#6d2a30"
CONC = "#a9a79e"
MEGA = "w219670504"
PRESS = "w166109627"


def _b(bid):
    for b in D.buildings:
        if b.id == bid:
            return b
    return None


def _walls(ring, z0, z1):
    return [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]


# ------------------------------------------------- clear of lanes and buildings
_SH = {}


def _zone():
    if not _SH:
        near = shapely.box(*D.cells[CELL]["bounds"]).buffer(30)
        _SH["hs"] = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
        _SH["lane"] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                         for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    return _SH


def _free(x, y):
    """A point clear of traffic lanes and of any building volume (the checker's own unions)."""
    z = _zone()
    p = shapely.Point(x, y)
    return not z["hs"].contains(p) and not z["lane"].contains(p)


def _inbox(x, y, m=1.0):
    return BX[0] + m <= x <= BX[2] - m and BX[1] + m <= y <= BX[3] - m


def _cladding(m, b, lod):
    """Checker of maroon panels over the curtain glass of the whole block.
    The parts are interior to the outline, so the panels go on the main ring;
    the bottom 3.3 m stay bare (entrance band, and the checker's tested zone)."""
    if lod != 0:
        return
    z0, z1 = b.z0, b.z1
    fh = 3.4
    for w in _walls(b.ring, z0, z1):
        if w.L < 2:
            continue
        v0 = max(0.0, max(ground(w.p[0], w.p[1]), ground(w.q[0], w.q[1])) + 3.3 - z0)
        u, i = .4, 0
        while u < w.L - 1.8:
            for f in range(int(((z1 - z0) - v0) / fh)):
                v = v0 + f * fh
                if (i + f) % 2 == 0:                       # dense checker, photo 1
                    fx, fy, _ = w.at(u + .75, v + .5 + (fh - 1.5) / 2, .05)
                    if _inbox(fx, fy):                      # the block crosses the cell edge
                        m.panel("concrete_panel", w, u, v + .5, 1.5, fh - 1.5, .05, MAROON)
            u += 1.7
            i += 1


def _press_yard(m, lod):
    """Concrete apron and a couple of vans in front of the 1-floor hall."""
    b = _b(PRESS)
    if not b:
        return
    hall = None
    for p in b.parts or []:
        if (p.get("levels") or 1) <= 2:
            hall = p
    if not hall:
        return
    xs = [c[0] for c in hall["ring"]]; ys = [c[1] for c in hall["ring"]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy = (x0 + x1) / 2, y0 - 9
    z = ground(cx, cy)
    if lod == 0:
        m.polygon("concrete", [(cx - 18, cy - 7), (cx + 18, cy - 7), (cx + 18, cy + 5), (cx - 18, cy + 5)], z + .02)


def build(cell, m, lod):
    if lod >= 2:
        return
    b = _b(MEGA)
    if b:
        _cladding(m, b, lod)
    _press_yard(m, lod)


def _entrance_xy(b, e):
    ring = b.ring
    p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
    L = math.dist(p, q) or 1
    t = min(max(e["at"], 1.0), L - 1.0) / L
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), \
        math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def place(cell):
    r = rng(cell, "mega")

    def put(kind, x, y, dz=.13, rot=0.0, sc=1.0):
        if _free(x, y):
            return [(kind, x, y, ground(x, y) + dz, rot, sc)]
        return []

    b = _b(MEGA)
    if b:
        ring = b.ring
        for e in (b.entrances or [])[:2]:                   # entrance plaza: benches, bins, shelter
            (x, y), ang = _entrance_xy(b, e)
            ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            nx, ny = uy, -ux                                # outward normal of the ring edge
            ox, oy = x + nx * 6, y + ny * 6
            yield from put("furniture/bench_iron", x + nx * 3, y + ny * 3, .13, ang + 90, 1.0)
            yield from put("furniture/bin_steel", ox, oy, .13, ang, 1.0)
            yield from put("furniture/bike_rack", ox + 4, oy - 2, .13, ang, 1.0)
        # tree row along the south facade of the complex
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 20:
                continue
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = uy, -ux
            if ny > -.5:                                    # only south-facing fronts
                continue
            for k in range(int(L // 9)):
                x, y = p[0] + ux * (6 + k * 9) + nx * 5, p[1] + uy * (6 + k * 9) + ny * 5
                yield from put("trees/plane", x, y, .06, r.uniform(0, 360), 1.0)
    for p in [p for p in D.points.get("tree", []) if p["cell"] == cell]:
        yield from put(r.choice(["trees/lime", "trees/ash", "trees/maple"]), p["x"], p["y"], .06,
                       r.uniform(0, 360), r.uniform(.85, 1.15))
    for p in [p for p in D.points.get("light_pole", []) if p["cell"] == cell][:6]:
        yield from put("lights/lamp_steel", p["x"], p["y"], .13, r.uniform(0, 360), 1.0)
    yield from put("furniture/shelter", 7452.2, -1786.0, .13, 50, 1.0)
    for x, y in ((7457.2, -1793.2), (7418.2, -1758.3)):     # bins at the crossings
        yield from put("furniture/bin_steel", x, y, .13, r.uniform(0, 180), 1.0)