"""c-6_10 - the south-west corner of the quarter: a big restaurant on the corner of
Васил Цонев, a 1970s brick slab, three modern 5-floor blocks and the scrub slope
between them and Акад. Пашев.

What the generic modules leave empty, filled here (lod 0 only):
  - the restaurant's south forecourt: a paved terrace along the facade, parking-bay
    divider lines on the grass, a worn walk from the forecourt to the street;
  - worn earth desire-lines through the modern blocks' yards and between them;
  - a worn path on the west side of the brick slab into the scrub;
  - clothes-lines in the open ground south of the modern blocks;
  - parked cars nose-in on the restaurant forecourt, picnic tables and benches on
    the terrace, bins and a container group by the entrances.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- helpers (cell files stand alone: copied, not imported) ----
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
ZD = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "bare": .0, "parking": .0}
CARS = ("punto", "hatch", "logan", "wagon", "suzuki", "compact", "hatch5", "saloon")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if g is not None and k not in _BLOCK and shapely.covers(g, pt): return k
    return None


def _is(sf, x, y, *kinds):
    pt = Point(x, y)
    return any(sf.get(k) is not None and shapely.covers(sf[k], pt) for k in kinds)


def _z(sf, x, y):
    return float(ground(x, y)) + ZD.get(_cls(sf, x, y) or "", .06)


def _walk_pts(sf, p0, p1, allow=("yard", "grass", "bare"), step=1.0):
    """Points from p0 towards p1 while the ground stays in `allow`."""
    d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(2, int(d / step)); out = []
    for i in range(n + 1):
        t = i / n
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        if _cls(sf, x, y) not in allow: break
        out.append((x, y))
    return out


def _strip(m, pts, width, dz, mat, step=2.0):
    if len(pts) < 2: return
    m.drape(mat, LineString(pts).buffer(width / 2, cap_style=2, join_style=2), dz, step)


def _clothesline(m, p0, p1, z, h=2.2, sag=.14):
    for (x, y) in (p0, p1):
        m.tube("metal", [(x, y, z), (x, y, z + h)], .035, 5, "#7d8286")
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    m.tube("metal_dark", [(p0[0], p0[1], z + h - .05), (mx, my, z + h - sag), (p1[0], p1[1], z + h - .05)], .012, 4)


# ---- the geometry ----
def build(cell, m, lod):
    if lod: return                                   # lod 1/2: nothing, the blocks say enough
    sf = surfaces(cell)
    r = rng(cell, "court")

    # restaurant forecourt: terrace + parking bays + walk to the street
    b = D.by_id["w167324384"]; Rr = b["ring"]
    p0, p1 = Rr[1], Rr[2]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)          # along the facade
    n = (u[1], -u[0])                                        # outward (south)
    if n[1] > 0: n = (-n[0], -n[1])
    a = (p0[0] + u[0] * 4 + n[0] * 3.2, p0[1] + u[1] * 4 + n[1] * 3.2)
    c = (p0[0] + u[0] * (L - 4) + n[0] * 3.2, p0[1] + u[1] * (L - 4) + n[1] * 3.2)
    _strip(m, [a, c], 4.5, .10, "paving_slab")               # paved terrace
    for t in range(7, int(L) - 6, 3):                        # parking-bay dividers
        s = (p0[0] + u[0] * t + n[0] * 6.4, p0[1] + u[1] * t + n[1] * 6.4)
        e = (p0[0] + u[0] * t + n[0] * 11.4, p0[1] + u[1] * t + n[1] * 11.4)
        _strip(m, [s, e], .12, .085, "marking", step=2.5)
    mid = (p0[0] + u[0] * 24 + n[0] * 11.8, p0[1] + u[1] * 24 + n[1] * 11.8)
    pts = _walk_pts(sf, mid, (mid[0] + n[0] * 16, mid[1] + n[1] * 16),
                    allow=("yard", "grass", "pavement", "path_paved"))
    _strip(m, pts, 1.4, .14, "paving_slab")

    # worn desire-lines through the modern cluster and past the brick slab
    for p0, p1 in (((-2922.9, 561.6), (-2937, 554.5)),      # 008 west yard -> wood
                   ((-2904.1, 568.1), (-2894.5, 562.0)),    # between 008 and 006
                   ((-2877.4, 551.4), (-2873.5, 540.0)),    # 006 south yard -> open ground
                   ((-2906.2, 494.4), (-2919, 491.5))):     # brick slab west yard -> scrub
        pts = _walk_pts(sf, p0, p1, allow=("yard", "grass", "bare", "wood", "path_unpaved"))
        if len(pts) >= 3:
            _strip(m, pts, 1.5, .09, "soil")

    # clothes-lines in the open ground south of the modern blocks / by the slab
    for (x0, y0), (x1, y1) in (((-2882, 546), (-2876, 544)), ((-2887, 496), (-2881, 498))):
        if all(_is(sf, x, y, "grass", "yard", "bare") and not R.in_lane(x, y, .5) for x, y in ((x0, y0), (x1, y1))):
            _clothesline(m, (x0, y0), (x1, y1), _z(sf, x0, y0))

    m.cover(*[b["id"] for b in D.in_cell("buildings", cell)])


# ---- the props ----
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")

    # cars nose-in on the restaurant forecourt
    b = D.by_id["w167324384"]; Rr = b["ring"]
    p0, p1 = Rr[1], Rr[2]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    n = (u[1], -u[0])
    if n[1] > 0: n = (-n[0], -n[1])
    heading = math.degrees(math.atan2(n[1], n[0]))
    for i, t in enumerate((8, 13.5, 19, 24.5, 30, 35.5)):
        if r.random() < .22: continue
        x = p0[0] + u[0] * t + n[0] * 9.4 + r.uniform(-.25, .25)
        y = p0[1] + u[1] * t + n[1] * 9.4 + r.uniform(-.25, .25)
        if R.in_lane(x, y, 1.2) or not _is(sf, x, y, "grass", "yard"): continue
        yield "vehicles/" + r.choice(CARS), x, y, _z(sf, x, y), heading + r.uniform(-4, 4), 1.0

    # picnic tables and benches on the terrace
    for t in (14, 32):
        x = p0[0] + u[0] * t + n[0] * 4.6; y = p0[1] + u[1] * t + n[1] * 4.6
        if _is(sf, x, y, "yard", "grass", "pavement") and not R.in_lane(x, y, .5):
            yield "furniture/picnic_table", x, y, _z(sf, x, y), math.degrees(math.atan2(u[1], u[0])) + r.uniform(-8, 8), 1.0
    for t in (21, 38):
        x = p0[0] + u[0] * t + n[0] * 4.4; y = p0[1] + u[1] * t + n[1] * 4.4
        if _is(sf, x, y, "yard", "grass", "pavement") and not R.in_lane(x, y, .5):
            yield "furniture/bench", x, y, _z(sf, x, y), math.degrees(math.atan2(n[1], n[0])) + 90 + r.uniform(-8, 8), 1.0

    # bins by the entrance, bike rack at the end of the terrace
    for kind, t in (("furniture/bin_steel", 23.0), ("furniture/bin_steel", 25.2), ("furniture/bike_rack", 41.0)):
        x = p0[0] + u[0] * t + n[0] * 2.0; y = p0[1] + u[1] * t + n[1] * 2.0
        if _is(sf, x, y, "yard", "grass", "pavement") and not R.in_lane(x, y, .4):
            yield kind, x, y, _z(sf, x, y), math.degrees(math.atan2(u[1], u[0])) + r.uniform(-5, 5), 1.0

    # container group at the east side of the brick slab
    x, y = -2881.0, 474.0
    if not R.in_lane(x, y, .4):
        for i in range(2):
            xx, yy = x + math.cos(math.radians(100)) * 1.7 * i, y + math.sin(math.radians(100)) * 1.7 * i
            if _is(sf, xx, yy, "yard", "grass") and not R.in_lane(xx, yy, .4):
                yield "furniture/container", xx, yy, _z(sf, xx, yy), 100 + r.uniform(-4, 4), 1.0
        for i in range(r.choice((1, 2))):
            xx = x + r.uniform(-1, 2.5); yy = y + r.uniform(-1.2, 1.2)
            if _is(sf, xx, yy, "yard", "grass") and not R.in_lane(xx, yy, .4):
                yield "furniture/trashbag", xx, yy, _z(sf, xx, yy), r.uniform(0, 360), r.uniform(.85, 1.1)

    # a bench where the modern-blocks' yards meet the open ground
    x, y = -2899.0, 563.0
    if not R.in_lane(x, y, .5) and _is(sf, x, y, "yard", "grass"):
        yield "furniture/bench_iron", x, y, _z(sf, x, y), 20 + r.uniform(-6, 6), 1.0