"""c07_11: the top terrace by Хайдушка поляна.

An office/works compound (the 8-floor zigzag, the panel block 8A) with the trees and
pavements the generic modules already plant. What is missing: the walk from the lane to
the panel's stairs, a bench or two in the shade, bins at the doors, a rack for bikes,
and a small paved front with shrubs where the 3-floor office opens on the yard.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, Wall, ground, rng, surfaces
from ks import roads as R

PATH_DZ = .095
FURN_DZ = .10

# worn paths: lane -> panel 8A stairs, lane -> the works doors, round the corner
PATHS = [
    ((-325, 632), (-329, 636), (-333, 638)),          # up to the panel entrance (edge 2)
    ((-317, 646), (-322, 649), (-327, 651)),          # second stairwell
    ((-268, 626), (-262, 630), (-256, 634)),          # works gate towards the lane
    ((-238, 700), (-232, 694), (-226, 690)),          # small office block by w437682548
]
PATH_W = 2.4

BENCHES = [(-327.5, 634.5, 300), (-322, 645.5, 260)]      # by the two stairwells, facing the block
BINS = [(-330, 630, 0), (-320, 648, 0), (-266, 628, 0)]
BIKE = [(-256.5, 631.5, 45)]


def _free(sf, g):
    keep = None
    for k in ("industrial", "yard", "pavement", "path_paved"):
        if sf.get(k) is not None and not sf[k].is_empty:
            keep = sf[k] if keep is None else keep.union(sf[k])
    if keep is None:
        return None
    for k in ("building", "carriageway", "cut", "water", "tram_bed", "steps", "cycleway", "parking"):
        g2 = sf.get(k)
        if g2 is not None and not g2.is_empty:
            keep = keep.difference(g2)
    r = g.intersection(keep)
    return r if (not r.is_empty and r.area > 2) else None


def build(cell, m, lod):
    sf = surfaces(cell)
    for pts in PATHS:
        g = LineString(pts).buffer(PATH_W / 2, cap_style=2)
        r = _free(sf, g)
        if r is None:
            continue
        m.drape("gravel", r, PATH_DZ, 4.0 if lod else 2.0)
    if lod:
        return
    # paved front by the 3-floor office (w167324720): slabs, two shrub beds, low kerb strip
    bx, by = _office_front(cell)
    if bx is not None:
        pad = sbox_pad(bx, by, 10.0, 7.0)
        r = _free(sf, pad)
        if r is not None:
            m.drape("paving", r, .11, 2.0)
            for k, off in enumerate(((-3.2, 2.2), (3.2, 2.2))):
                bed = sbox(bx + off[0] - 1.1, by + off[1] - .8, bx + off[0] + 1.1, by + off[1] + .8)
                rb = _free(sf, bed)
                if rb is not None:
                    m.drape("soil", rb, .16, 1.0)
                    m.drape("grass", rb.buffer(-.15), .18, 1.0, "#7a8a5a")


def sbox_pad(bx, by, sx, sy):
    from shapely.geometry import box as sbox
    return sbox(bx - sx / 2, by - sy / 2, bx + sx / 2, by + sy / 2)


def _office_front(cell):
    """A point 3 m out from the middle of w167324720's south facade."""
    b = D.by_id.get("w167324720") if hasattr(D, "by_id") else None
    if b is None:
        for x in D.buildings:
            if x.get("id") == "w167324720":
                b = x
                break
    if b is None:
        return None, None
    R_ = b.ring
    # longest edge facing roughly -y (south)
    best = None
    for i in range(len(R_)):
        p, q = R_[i], R_[(i + 1) % len(R_)]
        L = math.dist(p, q)
        if L < 5:
            continue
        n = (q[1] - p[1], -(q[0] - p[0]))
        n = (n[0] / L, n[1] / L)
        if n[1] < -.5:
            if best is None or L > best[0]:
                best = (L, p, q, n)
    if best is None:
        return None, None
    _, p, q, n = best
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return mid[0] + n[0] * 3.5, mid[1] + n[1] * 3.5


def place(cell):
    r = rng(cell, "a11b")
    for x, y, rot in BENCHES:
        x, y = R.push_out(x, y) or (x, y)
        if not _clear(cell, x, y):
            continue
        yield "furniture/bench_iron", x, y, ground(x, y) + FURN_DZ, rot, 1.0
    for x, y, rot in BINS:
        x, y = R.push_out(x, y) or (x, y)
        if not _clear(cell, x, y):
            continue
        yield "furniture/bin_steel", x, y, ground(x, y) + FURN_DZ, rot + r.uniform(-6, 6), 1.0
    for x, y, rot in BIKE:
        x, y = R.push_out(x, y) or (x, y)
        if not _clear(cell, x, y):
            continue
        yield "furniture/bike_rack", x, y, ground(x, y) + FURN_DZ, rot, 1.0
    # a few shrubs soften the paved front
    bx, by = _office_front(cell)
    if bx is not None:
        for k, off in enumerate(((-3.2, 2.2), (3.2, 2.2), (-3.2, 2.2))):
            sx, sy = bx + off[0] + r.uniform(-.5, .5), by + off[1] + r.uniform(-.3, .3)
            if k == 2:
                sx, sy = bx + r.uniform(-1, 1), by + 3.0
            yield "trees/shrub", sx, sy, ground(sx, sy) + .12, r.uniform(0, 360), r.uniform(.8, 1.2)


def _clear(cell, x, y, gap=.8):
    for b in D.buildings:
        if b.cell == cell and b.poly().buffer(gap).contains(Point(x, y)):
            return False
    return True