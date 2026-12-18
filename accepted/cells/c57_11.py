"""c57_11: the south-west edge of the old airport: a big-box store with a sea of parking,
gravel service roads, a few sheds and a house. Life is thin but not absent: worn desire
lines from the parking to the store entrance and the crossing, a small entrance plaza with
benches and a bike rack, planters against the blank west wall, dumpsters round the back.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("carriageway", "pavement", "building", "steps", "tram_bed", "cycleway")
STORE = "w263316663"
HOUSE = "m2967720732"
SHED = "m2965920677"


def _sf(cell):
    return surfaces(cell)


def _clear(sf, x, y, pad=0.5, block=BLOCK):
    """True when a point (plus pad) stands on nothing that blocks pedestrians"""
    p = Point(x, y).buffer(pad, quad_segs=8) if pad > 0 else Point(x, y)
    for k in block:
        g = sf.get(k)
        if g is not None and g.intersects(p):
            return False
    return True


def _outward(b, i, off):
    """point off metres outside edge i of a ccw ring, at its middle"""
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q)
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                                  # ccw ring -> n points out
    return ((p[0] + q[0]) / 2 + n[0] * off, (p[1] + q[1]) / 2 + n[1] * off,
            math.degrees(math.atan2(n[1], n[0])))


def _walk(sf, x0, y0, x1, y1, r, stop=2.0):
    """a worn line of steps from (x0,y0) towards (x1,y1), stopped before blockers"""
    a = math.atan2(y1 - y0, x1 - x0)
    pts, x, y = [(x0, y0)], x0, y0
    for _ in range(40):
        x += 1.4 * math.cos(a); y += 1.4 * math.sin(a)
        a += math.radians(r.uniform(-16, 16))
        if not _clear(sf, x, y, 0.7):
            break
        pts.append((x, y))
        if math.hypot(x1 - x, y1 - y) < stop:
            break
    return pts if len(pts) > 2 else None


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    r = rng(cell, "paths")
    store = D.by_id[STORE]

    # ---- worn desire lines: parking -> crossing at the service road, house -> store,
    #      shed -> parking. Dirt ribbons, never onto a carriageway or a building.
    lines = [
        ((9642, 726), (9719, 791)),          # middle of the parking to the mapped crossing
        ((9652, 700), (9700, 760)),          # parking corner -> store south-west corner
        ((9676, 727), (9688, 712)),          # house door -> towards the store
        ((9659, 677), (9650, 692)),          # shed -> parking
    ]
    for (x0, y0), (x1, y1) in lines:
        pts = _walk(sf, x0, y0, x1, y1, r)
        if pts:
            m.ribbon("soil", pts, 1.1 + r.uniform(-.1, .25),
                     lambda xs, ys: ground(xs, ys) + 0.03, color="#a29174")

    # ---- concrete planters with soil against the blank west wall of the store
    for i, off in ((16, 2.0), (15, 2.0), (17, 2.0)):
        x, y, ang = _outward(store, i, off)
        if not _clear(sf, x, y, 0.9, ("carriageway", "pavement", "building", "steps")):
            continue
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + .3), (1.5, 1.5, .6), ang, "#b4b0a6")
        m.box("soil", (x, y, z + .58), (1.3, 1.3, .06), ang, "#6b5a44")


def place(cell):
    sf = _sf(cell)
    store = D.by_id[STORE]
    r = rng(cell, "plaza")

    # ---- entrance plaza on the street side (edge 5, the service road): benches,
    #      a bin, a bike rack and a row of bollards keeping cars off the pavement
    ex, ey, eang = _outward(store, 5, 3.0)
    ca, sa = math.cos(math.radians(eang)), math.sin(math.radians(eang))
    px, py = -sa, ca                                       # along the facade
    for k, (along, off) in enumerate(((-6, 0), (0, .4), (6, 0))):
        x, y = ex + px * along + ca * off, ey + py * along + sa * off
        if not _clear(sf, x, y, 0.5):
            continue
        z = float(ground(x, y)) + .13
        if k == 0:
            yield "furniture/bench_iron", x, y, z, eang + 90, 1.0
        elif k == 1:
            yield "furniture/bin_steel", x, y, z, r.uniform(0, 360), 1.0
        else:
            yield "furniture/bike_rack", x, y, z, eang, 1.0
    for k in range(6):                                      # bollards between parking and plaza
        x, y = ex + px * (-9 + k * 3.6), ey + py * (-9 + k * 3.6)
        if not R.in_lane(x, y, .2) and _clear(sf, x, y, 0.3):
            yield "furniture/bollard", x, y, float(ground(x, y)) + .13, 0, 1.0

    # ---- dumpsters and bags round the back (north side, edge 10)
    bx, by, bang = _outward(store, 10, 4.3)
    if _clear(sf, bx, by, 1.2, ("carriageway", "pavement", "building", "steps")):
        ca, sa = math.cos(math.radians(bang)), math.sin(math.radians(bang))
        yield "furniture/container", bx, by, float(ground(bx, by)), bang + 90, 1.0
        x2, y2 = bx - sa * 2.0, by + ca * 2.0
        if _clear(sf, x2, y2, 1.2, ("carriageway", "pavement", "building", "steps")):
            yield "furniture/container_green", x2, y2, float(ground(x2, y2)), bang + 90, 1.0
        for k in range(3):
            x3, y3 = bx + r.uniform(-2, 2) - sa * r.uniform(-1, 1), by + r.uniform(-2, 2) + ca * r.uniform(-1, 1)
            if _clear(sf, x3, y3, 0.4, ("carriageway", "pavement", "building", "steps")):
                yield "furniture/trashbag", x3, y3, float(ground(x3, y3)), r.uniform(0, 360), r.uniform(.8, 1.1)

    # ---- shrubs in the planters on the west wall
    for i in (16, 15, 17):
        x, y, ang = _outward(store, i, 2.0)
        if _clear(sf, x, y, 0.9, ("carriageway", "pavement", "building", "steps")):
            yield "trees/shrub", x, y, float(ground(x, y)) + .6, r.uniform(0, 360), r.uniform(.8, 1.1)

    # ---- a bin and a bench by the house where the path starts
    hx, hy = D.by_id[HOUSE].ring[0]
    for nm, dx, dy, rot in (("furniture/bin_steel", 1.6, -1.0, 20), ("furniture/bench", -2.2, -1.6, 115)):
        x, y = hx + dx, hy + dy
        if _clear(sf, x, y, 0.5) and not R.in_lane(x, y, .2):
            yield nm, x, y, float(ground(x, y)) + .05, rot, 1.0