"""c10_18 - Хъшове street, the park behind bl.28 and the little football pitch.

The park is a loose grove of oaks with winding paved paths (already drawn by ground.paths);
what it misses is the life around those paths: benches, bins, a couple of hard spots where
people gather. The block courtyard side gets benches by the wall and the pitch a bench and a bin.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, surfaces, rng
from ks import roads as R


# ---------- small local helpers (copied, cells are standalone) ----------
def _site(cell):
    bx = shapely.box(*D.cells[cell]["bounds"])
    hs = shapely.union_all([b.poly() for b in D.buildings if shapely.intersects(bx, b.poly())]) if D.buildings else shapely.GeometryCollection()
    return bx, hs


def _ok(x, y, bx, hs, margin=.3):
    x0, y0, x1, y1 = bx.bounds
    if not (x0 + 1 <= x <= x1 - 1 and y0 + 1 <= y <= y1 - 1): return False
    if hs.contains(Point(x, y)): return False
    if R.in_lane(x, y, margin): return False
    return True


def _cls(x, y, sf):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "carriageway", "parking", "pitch", "playground", "grass", "yard"):
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    return "grass"


def _along(geom, step):
    """(x, y, tangent deg) every `step` metres along the outside of a thin path polygon."""
    out = []
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon" or g.area > 400: continue
        c = np.asarray(g.exterior.coords)
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        if d[-1] < 3 * step: continue
        s = np.arange(step * .5, d[-1], step)
        xs = np.interp(s, d, c[:, 0]); ys = np.interp(s, d, c[:, 1])
        for i in range(len(s)):
            j, k = min(i + 1, len(s) - 1), max(i - 1, 0)
            out.append((float(xs[i]), float(ys[i]), math.degrees(math.atan2(ys[j] - ys[k], xs[j] - xs[k]))))
    return out


def _grid(geom, step):
    """points on a lattice that fall inside a (possibly sprawling) path polygon"""
    x0, y0, x1, y1 = geom.bounds
    return [(float(gx), float(gy)) for gx in np.arange(x0, x1 + step, step)
            for gy in np.arange(y0, y1 + step, step) if geom.contains(Point(gx, gy))]


def _z(x, y, sf):
    c = _cls(x, y, sf)
    return float(ground(x, y)) + (.13 if c in ("pavement", "path_paved") else .06)


# ---------- props ----------
def place(cell):
    bx, hs = _site(cell)
    sf = surfaces(cell)
    r = rng(cell, "furniture")
    g = sf.get("path_paved")

    # benches and bins along the winding park paths (thin ribbons sampled by length,
    # the big grove network by lattice points, then nudged off the paving)
    if g is not None:
        cands = [(x, y, a) for x, y, a in _along(g, 26.0)]
        cands += [(x, y, None) for x, y in _grid(g, 28.0)]
        taken = []
        for x, y, ang in cands:
            if x < 255: continue                                  # street side, not the grove
            px, py, a2 = None, None, None
            if ang is None:
                for k in range(12):                               # find a verge spot facing the path
                    a = 2 * math.pi * k / 12
                    for d in (1.8, 2.5):
                        qx, qy = x + math.cos(a) * d, y + math.sin(a) * d
                        if _ok(qx, qy, bx, hs) and not g.contains(Point(qx, qy)):
                            px, py, a2 = qx, qy, math.degrees(a) + 180
                            break
                    if px is not None: break
                if px is None: continue
            else:
                for s in (1, -1):
                    a = math.radians(ang + 90 * s)
                    qx, qy = x + math.cos(a) * 1.6, y + math.sin(a) * 1.6
                    if _ok(qx, qy, bx, hs) and not g.contains(Point(qx, qy)):
                        px, py, a2 = qx, qy, math.degrees(math.atan2(y - qy, x - qx))
                        break
                if px is None: continue
            if any(math.hypot(px - q[0], py - q[1]) < 24 for q in taken): continue
            taken.append((px, py))
            yield "furniture/bench", px, py, _z(px, py, sf), a2 + r.uniform(-6, 6), r.uniform(.95, 1.05)
            if len(taken) == 2:
                qx, qy = px + math.cos(math.radians(a2)) * -.9, py + math.sin(math.radians(a2)) * -.9
                if _ok(qx, qy, bx, hs) and not g.contains(Point(qx, qy)):
                    yield "furniture/bin_steel", qx, qy, _z(qx, qy, sf), r.uniform(0, 360), 1.0
            if len(taken) >= 6: break

    # the pitch: a bench and a bin at the gate side
    for nm, px, py in (("furniture/bench", 224.0, 2107.0), ("furniture/bin_steel", 225.5, 2110.5)):
        if _ok(px, py, bx, hs): yield nm, px, py, _z(px, py, sf), 200.0, 1.0

    # bl.28 street side: benches on the east pavement by the tree strip
    for px, py, rot in ((279.5, 2101.0, 90.0), (279.5, 2110.0, 90.0)):
        if _ok(px, py, bx, hs, .3): yield "furniture/bench_iron", px, py, _z(px, py, sf), rot, 1.0


# ---------- own geometry ----------
def build(cell, m, lod):
    if lod > 0: return
    bx, hs = _site(cell)
    sf = surfaces(cell)
    r = rng(cell, "plaza")
    g = sf.get("path_paved")
    if g is None: return

    # two small worn-hard spots where paths meet and people stop: slab paving, a kerb-free patch
    spots = [(x, y) for x, y, _ in _along(g, 55.0) if x > 260]
    spots += [(x, y) for x, y in _grid(g, 60.0) if x > 260]
    spots = spots[:2]
    for (x, y), rad in zip(spots, (2.2, 2.6)):
        if not _ok(x, y, bx, hs, .0): continue
        n = 14
        ring = [(x + math.cos(2 * math.pi * i / n) * rad * r.uniform(.92, 1.08),
                 y + math.sin(2 * math.pi * i / n) * rad * r.uniform(.92, 1.08)) for i in range(n)]
        m.polygon("paving_slab", ring, lambda xs, ys: ground(xs, ys) + .16, color="#b9b4a8")
        # a couple of slabs lifted at the edge
        for i in r.sample(range(n), 2):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p0 = (x + math.cos(a0) * rad, y + math.sin(a0) * rad)
            p1 = (x + math.cos(a1) * rad, y + math.sin(a1) * rad)
            m.quad("paving_slab", (*p0, ground(*p0) + .16), (*p1, ground(*p1) + .16),
                   (x + math.cos(a1) * (rad + .35), y + math.sin(a1) * (rad + .35), ground(*p1) + .145),
                   (x + math.cos(a0) * (rad + .35), y + math.sin(a0) * (rad + .35), ground(*p0) + .145), color="#a8a49a")