"""c49_-4: the ATM hotel corner on Tsarigradsko shose: a pool deck squeezed between
the hotel and the office slab, the construction-site fence along the empty plot, and
two flowerbeds in the university yard where the monuments already stand."""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng
from ks import roads as R

POOL = Polygon([(8174, -2400), (8184, -2400), (8184, -2390), (8174, -2390)])
DECK = Polygon([(8171.5, -2401.5), (8186.5, -2401.5), (8186.5, -2387.5), (8171.5, -2387.5)])
SITE = [(8066, -2401.5), (8066, -2344), (8171, -2344), (8171, -2401.5)]   # landuse=construction, south edge outside the cell
BEDS = [(8130.0, -2235.0, 3.2, 2.4), (8145.0, -2228.0, 3.6, 2.6)]        # cx, cy, w, h
FABRIC = ["#8d4a3c", "#4f6b52", "#9a8f76"]


def _quad(m, mat, cx, cy, cz, nx, ny, w, h, color=None):
    """One vertical quad w x h centred (cx, cy, cz), front face towards (nx, ny)."""
    tx, ty = -ny, nx
    p = lambda su, sv: (cx + tx * su * w / 2, cy + ty * su * w / 2, cz + sv * h / 2)
    m.quad(mat, p(-1, -1), p(1, -1), p(1, 1), p(-1, 1), color)


def _parasol(m, x, y, z, r):
    m.box("metal_dark", (x, y, z + 1.3), (.07, .07, 2.6))
    m.revolve("fabric", [(0.0, 2.72), (1.35, 2.06), (1.30, 2.02), (0.0, 2.66)], (x, y, z), sides=8,
              color=r.choice(FABRIC))


def _free(cell, poly, road_w=3.6, foot_w=2.0):
    """poly minus every building footprint (even a neighbour's that leans in) and road corridor."""
    g = poly
    for b in D.buildings:
        p = b.poly()
        if p.intersects(poly):
            g = g.difference(p)
    for r in D.in_cell("roads", cell):
        ln = LineString([p[:2] for p in r["pts"]])
        w = foot_w if r.get("kind") in ("footway", "steps", "cycleway") else road_w
        g = g.difference(ln.buffer(w))
    return g


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "det")

    # ---- hotel pool deck: the mapped pool plot is clipped by the hotel, the office slab and a neighbour annex
    pool_free = POOL
    for b in D.buildings:
        pool_free = pool_free.difference(b.poly())
    deck_free = _free(cell, DECK)
    m.drape("paving_slab", deck_free, .06, step=2)
    if not pool_free.is_empty:
        m.drape("water", pool_free, -.08, step=2)
        m.drape("kerb", pool_free.buffer(.35).difference(pool_free), .12, step=2)
    if deck_free.contains(Point(8172.8, -2398)):
        _parasol(m, 8172.8, -2398, ground(8172.8, -2398) + .06, r)

    # ---- construction-site fence around the empty plot, gaps where roads and buildings run in
    bs = [b.poly() for b in D.buildings if b.poly().intersects(shapely.box(8000, -2404, 8200, -2340))]
    for (ax, ay), (bx, by) in zip(SITE, SITE[1:]):          # west, north, east; the plot runs on south of the cell
        L = math.hypot(bx - ax, by - ay)
        if L < 4:
            continue
        ux, uy = (bx - ax) / L, (by - ay) / L
        s = 2.0
        while s < L - 1.5:
            cx, cy = ax + ux * s, ay + uy * s
            s += 4.0
            if cy < -2402 or cx < 8002 or cx > 8198:
                continue
            p = Point(cx, cy)
            if any(poly.contains(p) or poly.exterior.distance(p) < 3.2 for poly in bs):
                continue
            if any(R.in_lane(cx + ux * t, cy + uy * t, 1.2) for t in (-1.95, 0, 1.95)):
                continue
            z = ground(cx, cy)
            m.box("metal", (cx, cy, z + .98), (3.9, .07, 1.9), math.degrees(math.atan2(uy, ux)), color="#98a0a5")

    # ---- flowerbeds in the university yard
    for cx, cy, w, h in BEDS:
        z = ground(cx, cy)
        for ex, ey, ew, eh in [(0, h / 2, w + .16, .16), (0, -h / 2, w + .16, .16), (w / 2, 0, .16, h + .16), (-w / 2, 0, .16, h + .16)]:
            m.box("concrete", (cx + ex, cy + ey, z + .11), (ew, eh, .24), color="#b6b1a4")
        m.drape("soil", Polygon([(cx - w / 2 + .1, cy - h / 2 + .1), (cx + w / 2 - .1, cy - h / 2 + .1),
                                 (cx + w / 2 - .1, cy + h / 2 - .1), (cx - w / 2 + .1, cy + h / 2 - .1)]), .05, step=2)


def place(cell):
    r = rng(cell, "pl")
    for cx, cy, w, h in BEDS:
        for dx, dy in [(-.9, .2), (.3, -.35), (1.0, .45)]:
            x, y = cx + dx, cy + dy
            yield "trees/shrub", x, y, ground(x, y) + .05, r.uniform(0, 360), r.uniform(.8, 1.15)
    # two benches looking at the monuments they do not block
    for x, y, mx, my in [(8140.8, -2243.8, 8138.4, -2242.2), (8167.2, -2228.6, 8169.3, -2226.9)]:
        rot = math.degrees(math.atan2(mx - x, -(my - y)))
        yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0