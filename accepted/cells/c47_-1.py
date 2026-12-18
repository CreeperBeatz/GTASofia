"""c47_-1  Polygona towers (бл. 43-47) and the small industrial shed.

The tower archetype carries the facades; this module adds the courtyard life
the archetypes never place: entrance slabs and planters at the staircase
doors, benches and bins on the paved courts, tree rows along the internal
street, and a few parked cars.
"""
import math
import shapely
from ks import Wall, D, ground, rng
from ks import roads as R

CELL = "c47_-1"
CONC = "#a9a79e"
TOWERS = ("w224204079", "w908987194", "w224204074", "w1563711730", "w1563097999")


def _b(bid):
    for b in D.buildings:
        if b.id == bid:
            return b
    return None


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


def _boxfree(cx, cy, ang, hx, hy):
    """Rotated rectangle fully clear: centre and all four corners."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    if not _free(cx, cy):
        return False
    return all(_free(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((hx, hy), (hx, -hy), (-hx, hy), (-hx, -hy)))


def _ent(b, e):
    ring = b.ring
    p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
    L = math.dist(p, q) or 1
    t = min(max(e["at"], 1.0), L - 1.0) / L
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), \
        (ux, uy), (uy, -ux), math.degrees(math.atan2(uy, ux))


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "court")
    for bid in TOWERS:
        b = _b(bid)
        if not b:
            continue
        for e in (b.entrances or []):                       # slab + two planters at each stair door
            (x, y), (ux, uy), (nx, ny), ang = _ent(b, e)
            z = ground(x, y)
            if lod == 0 and _boxfree(x + nx * 1.2, y + ny * 1.2, ang, 1.7, 1.1):
                m.box("concrete", (x + nx * 1.2, y + ny * 1.2, z + .08), (3.4, 2.2, .16), ang, CONC)
                for s in (-1, 1):
                    px, py = x + ux * s * 2.6 + nx * 1.2, y + uy * s * 2.6 + ny * 1.2
                    if _boxfree(px, py, ang, .55, .55):
                        m.box("concrete", (px, py, z + .3), (1.1, 1.1, .6), ang, "#9b988e")
    # low planters in the court between the towers (middle of the cell)
    if lod == 0:
        for x, y in ((7660, -1700), (7700, -1720), (7740, -1690), (7680, -1660)):
            if _boxfree(x, y, r.uniform(0, 90), 1.2, 1.2):
                m.box("concrete", (x, y, ground(x, y) + .25), (2.4, 2.4, .5), r.uniform(0, 90), CONC)


def place(cell):
    r = rng(cell, "poly")

    def put(kind, x, y, dz=.13, rot=0.0, sc=1.0):
        if _free(x, y):
            return [(kind, x, y, ground(x, y) + dz, rot, sc)]
        return []

    doors = []
    for bid in TOWERS:
        b = _b(bid)
        if not b:
            continue
        for e in (b.entrances or []):
            (x, y), (ux, uy), (nx, ny), ang = _ent(b, e)
            doors.append((x, y, ang))
            ox, oy = x + nx * 3.0, y + ny * 3.0
            yield from put("furniture/bench_iron", ox, oy, .13, ang + 90, 1.0)
            yield from put("furniture/bin_steel", ox + ux * 2.2, oy + uy * 2.2, .13, ang, 1.0)
            yield from put("furniture/bike_rack", ox - ux * 2.5, oy - uy * 2.5, .13, ang, 1.0)
    for p in [p for p in D.points.get("tree", []) if p["cell"] == cell]:
        yield from put(r.choice(["trees/lime", "trees/ash", "trees/maple", "trees/chestnut"]), p["x"], p["y"], .06,
                       r.uniform(0, 360), r.uniform(.85, 1.2))
    # tree row along the internal street on the south side of the towers
    for x in range(7620, 7800, 10):
        yield from put("trees/lime", x, -1790.0, .06, r.uniform(0, 360), 1.0)
    for x, y in ((7627.6, -1671.7), (7637.9, -1662.7)):     # cars by the lift gates
        for k in range(4):
            cx, cy = x + k * 2.9, y - 4
            if R.in_lane(cx, cy, .4) or not _free(cx, cy):
                continue
            yield "vehicles/" + r.choice(["hatch", "saloon", "wagon", "compact"]), cx, cy, ground(cx, cy), 0, 1.0