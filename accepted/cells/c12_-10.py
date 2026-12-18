"""Hand-made details of c12_-10 - the forest footway by the Ring Road embankment.

A wooded slope with one mapped footway and no furniture at all: the cell adds
three rest spots beside the path (paved pads with benches), an information
board at the trail head, a bin at the middle rest, and two wood stacks by the
warehouse yard. Everything follows the terrain.
Standalone file: every helper below is copied here on purpose.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, roads

PATHS = ["w1228497731", "w260500508"]        # footway through the wood, then the path further south
WH = "w221305360"                            # the warehouse at the south end


def _path_rows(cell):
    """Longest footway/path of the cell as profile rows (x, y, z, dx, dy, s)."""
    best = None
    for rid in PATHS:
        for r in D.roads:
            if r.get("id") != rid: continue
            p = roads.profile(r, 1.0)
            if best is None or p[-1, 5] > best[-1, 5]: best = p
    return best


def _buildings_hs(cell):
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    g = []
    for b in D.buildings:
        try: p = b.poly()
        except Exception: p = Polygon(b["ring"])
        if p.intersects(bx): g.append(p)
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def _free(pt, hs, m=.3):
    if roads.in_lane(pt[0], pt[1], m): return False
    if hs.buffer(-.1).contains(Point(pt)): return False
    return True


def _rest_spots(P):
    """Three points beside the path at 30/55/80% of its length, 1.6 m to one side."""
    tot = P[-1, 5]
    out = []
    for f in (.3, .55, .8):
        i = int(f * (len(P) - 1))
        x, y, z, dx, dy, s = P[i]
        vl = math.hypot(dx, dy) or 1e-9
        nx, ny = -dy / vl, dx / vl
        out.append((x + nx * 1.6, y + ny * 1.6, dx / vl, dy / vl))
    return out


def build(cell, m, lod):
    P = _path_rows(cell)
    hs = _buildings_hs(cell)
    if P is not None:
        for x, y, ux, uy in _rest_spots(P):
            if not _free((x, y), hs): continue
            r = rng(round(x), round(y), "rest")
            # paved pad under the bench, aligned with the path
            c = [(x - ux * .9 - uy * .55, y - uy * .9 + ux * .55), (x + ux * .9 - uy * .55, y + uy * .9 + ux * .55),
                 (x + ux * .9 + uy * .55, y + uy * .9 - ux * .55), (x - ux * .9 + uy * .55, y - uy * .9 - ux * .55)]
            m.drape("paving_slab", Polygon(c), .13, 2.0, "#c6c1b5")
    # wood stacks by the warehouse, against its long east wall away from the path
    b = D.by_id.get(WH)
    if b is not None:
        ring = b["ring"]
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
        ex, ey = max(xs), (min(ys) + max(ys)) / 2
        for k, oy in enumerate((-3.4, -0.6, 2.2)):
            x, y = ex + 1.0, ey + oy
            if not _free((x, y), hs, .6): continue
            r = rng(WH, "wood", k)
            rot = r.uniform(-6, 6)
            h = 1.0 + r.uniform(-.08, .12)
            gz = ground(x, y)
            m.box("wood", (x, y, gz + h / 2 - .05), (1.2, 2.4, h), rot, "#8b765e")
            cx, cy, top, trot = x, y, h - .05, rot
            if r.uniform(0, 1) < .8:                               # a second tier on top
                h2 = .7 + r.uniform(-.05, .15)
                cx, cy, trot = x + r.uniform(-.08, .08), y + r.uniform(-.15, .15), rot + r.uniform(-4, 4)
                m.box("wood", (cx, cy, gz + h + h2 / 2 - .06), (1.1, 2.2, h2), trot, "#96806a")
                top = h + h2 - .06
            m.box("bark", (cx, cy, gz + top + .02), (1.1 if top > h else 1.2, 2.2 if top > h else 2.4, .1), trot, "#6e5a45")


def place(cell):
    P = _path_rows(cell)
    if P is None: return
    hs = _buildings_hs(cell)
    spots = _rest_spots(P)
    out = []
    for i, (x, y, ux, uy) in enumerate(spots):
        if not _free((x, y), hs): continue
        # bench faces the path (its side offset was n = (-uy, ux), so toward the path is (uy, -ux))
        rot = math.degrees(math.atan2(-ux, uy))
        out.append(("furniture/bench", x, y, ground(x, y) + .13, rot, 1.0))
    # info board at the trail head, beside the path, front to the walker
    x, y, ux, uy = spots[0]
    hx, hy = x - ux * 2.2 - uy * 1.2, y - uy * 2.2 + ux * 1.2
    if _free((hx, hy), hs):
        out.append(("furniture/info_board", hx, hy, ground(hx, hy), math.degrees(math.atan2(-ux, uy)), 1.0))
    x, y, ux, uy = spots[1]
    bx, by = x - uy * 1.1, y + ux * 1.1
    if _free((bx, by), hs):
        out.append(("furniture/bin_steel", bx, by, ground(bx, by), 0, 1.0))
    yield from out
