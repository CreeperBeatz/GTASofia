"""Sofia Park quarter, cell c41_-24: the row-house streets continue here, plus the
special places: the little chapel with its paved forecourt, the kindergarten, the
football pitch and its benches, two un-mapped playground points get sand/gravel
pads with equipment, bins and a bench by the post boxes."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces, kit

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06,
       "parking": .0, "carriageway": .0, "bare": .0}


def _z(sf, x, y):
    for k in ("pavement", "path_paved", "path_unpaved", "parking", "carriageway", "grass", "yard", "playground", "wood"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + _DZ[k]
    return ground(x, y) + .06


def _front(b):
    es = [e for e in b.edges if e["party"] < .5] or b.edges
    e = min(es, key=lambda e: (e.get("road_dist", 99), -e["len"]))
    p = np.asarray(b.ring[e["i"]], float); q = np.asarray(b.ring[(e["i"] + 1) % len(b.ring)], float)
    n = np.asarray(e["normal"], float); n = n / (np.linalg.norm(n) or 1)
    return p, q, n, e["len"]


def _ok(pts, bx):
    for x, y, *_ in pts:
        if x < bx[0] - 2 or x > bx[2] + 2 or y < bx[1] - 2 or y > bx[3] + 2:
            return False
    return True


def _hedge(m, a, za, b_, zb, h=.95, lod=0, r=None):
    kit.hedge(m, np.array([a, b_], float), np.array([za, zb], float), h, lod, r or rng(za, zb, "hedge"))


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "yard")
        row = b["area"] <= 130 and b["levels"] == 3
        if not row:
            continue
        p, q, n, L = _front(b)
        if L < 1.4:
            continue
        d = (q - p) / (np.linalg.norm(q - p) or 1)
        mid = (p + q) / 2
        dep = 1.9                # ground.barriers puts the garden fence ~2 m out
        pw = .65
        path = Polygon([p + d * -pw + n * .2, p + d * pw + n * .2, mid + d * pw + n * dep, mid - d * pw + n * dep])
        if not _ok(list(path.exterior.coords), bx):
            continue
        m.drape("paving_slab", path, .10, 2.0)
        for s in (-1, 1):
            u0, u1 = sorted((s * (pw + .25), s * (L / 2 - .3)))
            bed = Polygon([p + d * u0 + n * .45, p + d * u1 + n * .45, p + d * u1 + n * (dep - .3), p + d * u0 + n * (dep - .3)])
            if _ok(list(bed.exterior.coords), bx):
                m.drape("soil", bed, .10, 2.0)
        t = r.random()
        if t < .45:
            off = -2.2
            A, B = mid + d * (-L / 4) - n * off, mid + d * (L / 4) - n * off
            if _ok([(A[0], A[1]), (B[0], B[1])], bx) and lod == 0:
                za, zb = ground(A[0], A[1]), ground(B[0], B[1])
                m.tube("metal", [(A[0], A[1], za), (A[0], A[1], za + 2.1)], .05, 5)
                m.tube("metal", [(B[0], B[1], zb), (B[0], B[1], zb + 2.1)], .05, 5)
                m.tube("metal", [(A[0], A[1], za + 2.0), (B[0], B[1], zb + 2.0)], .012, 4)
                m.tube("metal", [(A[0], A[1], za + 1.7), (B[0], B[1], zb + 1.7)], .012, 4)
        elif t < .7:
            off = -2.6
            g = Polygon([mid - d * 2 - n * off, mid + d * 2 - n * off, mid + d * 2 - n * (off + 2.2), mid - d * 2 - n * (off + 2.2)])
            if _ok(list(g.exterior.coords), bx):
                m.drape("soil", g, .09, 2.0)
    # playgrounds: the two mapped points have no area, give them a pad
    m.drape("sand", sbox2(6482, -6361.5, 6496, -6350.5), .06, 2.0)
    m.drape("gravel", sbox2(6400.5, -6224.5, 6409.5, -6215.5), .06, 2.0)
    # chapel forecourt on the north side
    m.drape("paving_slab", sbox2(6517, -6391.5, 6527, -6387.5), .10, 2.0)
    # kindergarten: a low hedge along the south edge of its plot
    for a, bb in ((6540, 6549), (6559, 6568)):
        A, B = (a, -6357.5), (bb, -6357.5)
        if _ok([A, B], bx):
            _hedge(m, A, ground(*A) + .06, B, ground(*B) + .06, h=1.2, lod=lod)


def sbox2(x0, y0, x1, y1):
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def place(cell):
    sf = surfaces(cell)
    out = []
    for b in D.in_cell("buildings", cell):
        if not (b["area"] <= 130 and b["levels"] == 3):
            continue
        r = rng(b.id, "bin")
        if r.random() >= .55:
            continue
        p, q, n, L = _front(b)
        if L < 1.4:
            continue
        x, y = p + (q - p) * .85 + n * 1.1
        out.append(("furniture/bin_steel" if r.random() < .6 else "furniture/bin_stone", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0))
        if r.random() < .3:
            out.append(("furniture/trashbag", x + .5, y + .2, _z(sf, x, y), 0, 1.0))
    # playground by the pitch
    for nm, x, y, rot in (("swing", 6486, -6356, 20), ("slide", 6491, -6355.5, 160), ("seesaw", 6487, -6359, 80),
                          ("spring_rider", 6492.5, -6359, 250)):
        out.append((f"furniture/{nm}", x, y, ground(x, y) + .06, rot, 1.0))
    out.append(("furniture/bench", 6484, -6352, ground(6484, -6352) + .06, 0, 1.0))
    out.append(("furniture/bin_steel", 6483, -6351, ground(6483, -6351) + .06, 0, 1.0))
    # second playground point at the cell corner
    out.append(("furniture/swing", 6404.5, -6220, ground(6404.5, -6220) + .06, 140, 1.0))
    out.append(("furniture/slide", 6407.5, -6219.5, ground(6407.5, -6219.5) + .06, 300, 1.0))
    # pitch benches on the south touchline
    out.append(("furniture/bench", 6477, -6349.5, ground(6477, -6349.5) + .06, 90, 1.0))
    out.append(("furniture/bench", 6492, -6349.5, ground(6492, -6349.5) + .06, 90, 1.0))
    # kindergarten south side
    out.append(("furniture/bench", 6552, -6359, ground(6552, -6359) + .06, 0, 1.0))
    # post boxes on София парк
    out.append(("furniture/bench", 6563, -6244, ground(6563, -6244) + .13, 90, 1.0))
    out.append(("furniture/bin_steel", 6568.5, -6244.5, ground(6568.5, -6244.5) + .13, 0, 1.0))
    return out