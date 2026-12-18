"""c-7_10 - the quiet end of Акад. Константин Пашев: two 1970s brick blocks with
their gravel yards, a low retail block on the corner, a house and the scrub/wood
slope that the unpaved track cuts through.

What the generic modules leave empty, filled here (lod 0 only):
  - a paved walk from the long SE face of the big brick block across the yard to
    the pavement of the street, and a short one to the service road;
  - worn earth desire-lines from the NW yards through the grass to the track;
  - two clothes-lines and two little fenced garden plots by the track;
  - a paved forecourt in front of the retail block with a walk to the street;
  - benches by the walks, a waste-container group by the service road, bins.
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


def _garden_plot(m, sf, x0, y0, x1, y1, r):
    """A small fenced plot: soil drape + 6 posts + two wire rails."""
    if not (_is(sf, x0, y0, "grass", "yard", "path_unpaved", "bare") and
            _is(sf, x1, y1, "grass", "yard", "path_unpaved", "bare")): return
    if R.in_lane(x0, y0, .6) or R.in_lane(x1, y1, .6): return
    z = _z(sf, (x0 + x1) / 2, (y0 + y1) / 2)
    m.drape("soil", shapely.box(x0, y0, x1, y1), .09, 2.0)
    xs = (x0, (x0 + x1) / 2, x1); ys = (y0, (y0 + y1) / 2, y1)
    for px in xs:
        for py in ys:
            if (px, py) == ((x0 + x1) / 2, (y0 + y1) / 2): continue
            m.tube("wood", [(px, py, z), (px, py, z + 1.1)], .04, 5, "#8a6f52")
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        for hz in (.55, 1.0):
            m.tube("metal_dark", [(p[0], p[1], z + hz), (q[0], q[1], z + hz)], .008, 4, "#6f6a63")


# ---- the geometry ----
def build(cell, m, lod):
    if lod: return                                   # lod 1/2: nothing, the blocks say enough
    sf = surfaces(cell)
    r = rng(cell, "court")

    # paved walk: middle of the long SE face of the big brick block -> street
    b = D.by_id["w312792839"]; Rr = b["ring"]
    p0, p1 = Rr[1], Rr[2]
    n = (.61, -.80)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    pts = _walk_pts(sf, (mid[0] + n[0] * 1.5, mid[1] + n[1] * 1.5),
                    (mid[0] + n[0] * 26, mid[1] + n[1] * 26),
                    allow=("yard", "grass", "pavement", "path_paved"))
    _strip(m, pts, 1.8, .14, "paving_slab")

    # worn earth desire-lines: NW yards -> grass -> track / wood
    for p0, p1 in (((-3110, 521), (-3124, 539)), ((-3117, 500), (-3131, 518)),
                   ((-3133, 500), (-3146, 517)), ((-3150, 533), (-3162, 549))):
        pts = _walk_pts(sf, p0, p1, allow=("yard", "grass", "bare", "path_unpaved", "wood"))
        if len(pts) >= 3:
            _strip(m, pts, 1.3, .09, "soil")

    # clothes-lines: one in the grass west of the small brick block, one north of it
    for (x0, y0), (x1, y1) in (((-3166, 517), (-3160, 515)), ((-3134, 524), (-3128, 522))):
        if all(_is(sf, x, y, "grass", "yard", "path_unpaved") and not R.in_lane(x, y, .5) for x, y in ((x0, y0), (x1, y1))):
            _clothesline(m, (x0, y0), (x1, y1), _z(sf, x0, y0))

    # two little fenced garden plots on the yard strip north of the small block
    _garden_plot(m, sf, -3145, 535.5, -3140.5, 540, r)
    _garden_plot(m, sf, -3138, 536.5, -3133, 541, r)

    # paved forecourt of the retail block (NE face to the street) + walk
    b = D.by_id["w1125375830"]; Rr = b["ring"]
    p0, p1 = Rr[5], Rr[0]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = (-(p1[1] - p0[1]) / L, (p1[0] - p0[0]) / L)
    if n[1] < 0: n = (-n[0], -n[1])
    a = (p0[0] + (p1[0] - p0[0]) * .12 + n[0] * 2.6, p0[1] + (p1[1] - p0[1]) * .12 + n[1] * 2.6)
    c = (p0[0] + (p1[0] - p0[0]) * .88 + n[0] * 2.6, p0[1] + (p1[1] - p0[1]) * .88 + n[1] * 2.6)
    _strip(m, [a, c], 4.2, .14, "paving_slab")
    mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
    pts = _walk_pts(sf, mid, (mid[0] + n[0] * 16, mid[1] + n[1] * 16),
                    allow=("yard", "grass", "pavement", "path_paved"))
    _strip(m, pts, 1.5, .14, "paving_slab")

    m.cover(*[b["id"] for b in D.in_cell("buildings", cell)])


# ---- the props ----
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")

    # benches beside the main walk of the brick block, facing the street
    for (x, y), rot in (((-3097.5, 482.4), 122), ((-3101.2, 479.6), 122)):
        if not R.in_lane(x, y, .5) and _is(sf, x, y, "yard", "grass", "pavement"):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot + r.uniform(-5, 5), .95 + .1 * r.random()

    # waste-container group at the north yard of the small brick block
    x, y = -3136.5, 532.5
    if not R.in_lane(x, y, .4):
        z = _z(sf, x, y)
        for i in range(2):
            xx, yy = x + math.cos(math.radians(90)) * 1.7 * i, y + math.sin(math.radians(90)) * 1.7 * i
            if _is(sf, xx, yy, "yard", "grass") and not R.in_lane(xx, yy, .4):
                yield "furniture/container", xx, yy, _z(sf, xx, yy), 90 + r.uniform(-4, 4), 1.0
        for i in range(r.choice((1, 2, 2))):
            xx = x + r.uniform(-1, 2.5); yy = y + r.uniform(-1.2, 1.2)
            if _is(sf, xx, yy, "yard", "grass") and not R.in_lane(xx, yy, .4):
                yield "furniture/trashbag", xx, yy, _z(sf, xx, yy), r.uniform(0, 360), r.uniform(.85, 1.1)

    # bins and a bench at the retail forecourt
    for kind, x, y, rot in (("furniture/bin_steel", -3049.5, 498.5, 200),
                            ("furniture/bin_steel", -3044.0, 501.0, 200),
                            ("furniture/bench", -3046.0, 496.0, 205)):
        if not R.in_lane(x, y, .4) and _is(sf, x, y, "yard", "grass", "pavement"):
            yield kind, x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0