"""c-8_10 - the edge of zh.k. Ovcha kupel 2: three BS-69 panel blocks (bl. 1, 3, 4)
with their gravel yards, a garage and a minor substation, and the scrub-and-trees
slope that the 761-sta / Friedrich Grunanger service road cuts into.

What the generic modules leave empty, filled here (lod 0 only):
  - concrete walk strips from every mapped staircase of bl. 1 / bl. 3 across the
    yard to the pavement (the "aleya" of every Bulgarian block);
  - worn earth desire-lines from the yards through the grass to the wood path;
  - two clothes-lines in the grass strip behind bl. 4;
  - benches by the staircases, groups of grey waste containers at the yard corners,
    a few bags beside them.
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

    # concrete walk strips: every mapped staircase of bl. 1 / bl. 3 -> pavement
    for bid, nrm in (("w167325138", (-.82, .573)), ("w167325625", (-.833, .553))):
        b = D.by_id[bid]
        for e in b.get("entrances", []):
            Rr = b["ring"]; i = e["edge"]
            p0, p1 = Rr[i], Rr[(i + 1) % len(Rr)]
            d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if d < .1: continue
            t = e["at"] / d
            ex, ey = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            pts = _walk_pts(sf, (ex + nrm[0] * 1.2, ey + nrm[1] * 1.2),
                            (ex + nrm[0] * 22, ey + nrm[1] * 22), allow=("yard", "grass"))
            if len(pts) >= 4:
                _strip(m, pts, 1.6, .10, "paving_slab")

    # worn earth desire-lines: where people cut across the grass between the blocks
    for p0, p1 in (((-3295, 570), (-3298, 560)), ((-3266, 570), (-3260, 578)),
                   ((-3388, 532), (-3394, 540))):
        pts = _walk_pts(sf, p0, p1, allow=("yard", "grass", "bare", "path_unpaved"))
        if len(pts) >= 3:
            _strip(m, pts, 1.3, .09, "soil")

    # clothes-lines in the grass corridor between bl. 1 and bl. 4
    for (x0, y0), (x1, y1) in (((-3308, 572), (-3302, 570)), ((-3296, 576), (-3290, 574))):
        if all(_cls(sf, x, y) in ("grass", "yard") and not R.in_lane(x, y, .5) for x, y in ((x0, y0), (x1, y1))):
            _clothesline(m, (x0, y0), (x1, y1), _z(sf, x0, y0))

    m.cover(*[b["id"] for b in D.in_cell("buildings", cell)])


# ---- the props ----
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")

    # benches by the staircases of bl. 1 and bl. 3, facing the road
    for (x, y), rot in (((-3276.0, 549.0), 35), ((-3292.0, 557.0), 35), ((-3385.0, 535.0), 215)):
        if not R.in_lane(x, y, .5) and _cls(sf, x, y) in ("yard", "grass", "pavement"):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot + r.uniform(-5, 5), .95 + .1 * r.random()

    # groups of grey waste containers at the yard corners by the entrances
    for (x, y), ang in (((-3278.0, 547.0), 145), ((-3383.0, 531.0), 146)):
        if R.in_lane(x, y, .4): continue
        z = _z(sf, x, y)
        for i in range(2):
            xx, yy = x + math.cos(math.radians(ang)) * 1.7 * i, y + math.sin(math.radians(ang)) * 1.7 * i
            if _cls(sf, xx, yy) in ("yard", "grass") and not R.in_lane(xx, yy, .4):
                yield "furniture/container", xx, yy, _z(sf, xx, yy), ang + r.uniform(-4, 4), 1.0
        for i in range(r.choice((1, 2, 2, 3))):
            xx = x + r.uniform(-1, 2.5); yy = y + r.uniform(-1.2, 1.2)
            if _cls(sf, xx, yy) in ("yard", "grass") and not R.in_lane(xx, yy, .4):
                yield "furniture/trashbag", xx, yy, _z(sf, xx, yy), r.uniform(0, 360), r.uniform(.85, 1.1)

