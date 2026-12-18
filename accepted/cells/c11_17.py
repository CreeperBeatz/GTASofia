"""c11_17 - the garage co-op, the Lukoil + market corner on бул. Възкресение,
and the little park north of the boulevard with the playground.

The park paths are already drawn by ground.paths; what is missing is benches and bins beside them,
a couple of hard standing spots, and some life near the two stops. The garage co-op yard gets a
cabinet and a bin at the gate side, away from the service lane.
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
    for k in ("pavement", "path_paved", "carriageway", "parking", "playground", "grass", "yard", "industrial"):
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

    # benches and bins along the park paths in the north (y > 1900, away from the boulevard)
    if g is not None:
        taken = []
        for x, y, ang in _along(g, 24.0):
            if y < 1900: continue
            for s in (1, -1):
                a = math.radians(ang + 90 * s)
                px, py = x + math.cos(a) * 1.6, y + math.sin(a) * 1.6
                if not _ok(px, py, bx, hs): continue
                if g.contains(Point(px, py)): continue            # not on the path itself
                if any(math.hypot(px - q[0], py - q[1]) < 26 for q in taken): continue
                taken.append((px, py))
                yield "furniture/bench", px, py, _z(px, py, sf), math.degrees(math.atan2(y - py, x - px)) + r.uniform(-6, 6), r.uniform(.95, 1.05)
                if len(taken) == 2:
                    qx, qy = px + math.cos(a) * .9, py + math.sin(a) * .9
                    if _ok(qx, qy, bx, hs) and not g.contains(Point(qx, qy)):
                        yield "furniture/bin_steel", qx, qy, _z(qx, qy, sf), r.uniform(0, 360), 1.0
                break
            if len(taken) >= 6: break

    # the two stops: a bench and a bin pushed just off the lane
    for sx, sy, rot in ((406.9, 1878.9, 155.0), (543.0, 1953.2, 100.0)):
        for nm, dx, dy in (("furniture/bench_iron", 2.2, 0.0), ("furniture/bin_steel", 3.1, .8)):
            px, py = sx + dx, sy + dy
            if R.in_lane(px, py, .3):
                px, py = R.push_out(px, py, gap=.8) or (px, py)
            if _ok(px, py, bx, hs, .3):
                yield nm, px, py, _z(px, py, sf), rot + r.uniform(-5, 5), 1.0

    # garage co-op yard: cabinet and bin by the sheds, clear of the service road
    for nm, px, py, rot in (("furniture/cabinet", 470.0, 1814.0, 90.0), ("furniture/bin_steel", 471.4, 1815.2, 0.0)):
        if _ok(px, py, bx, hs, .3): yield nm, px, py, _z(px, py, sf), rot, 1.0

    # a bench on the pavement by the market entrance (west end of the boulevard)
    px, py = 415.0, 1873.0
    if _ok(px, py, bx, hs, .3): yield "furniture/bench_iron", px, py, _z(px, py, sf), 160.0, 1.0


# ---------- own geometry ----------
def build(cell, m, lod):
    if lod > 0: return
    bx, hs = _site(cell)
    sf = surfaces(cell)
    r = rng(cell, "plaza")
    g = sf.get("path_paved")
    if g is None: return

    # worn-hard spots where the park paths meet and people linger: slab paving 3 cm above the path drape
    spots = [(x, y) for x, y, _ in _along(g, 60.0) if y > 1905]
    spots += [(x, y) for x, y in _grid(g, 65.0) if y > 1905]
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

    # a concrete apron in front of the garage co-op gates (between the sheds and the industrial strip)
    if True:
        x0, y0, x1, y1 = 466.0, 1818.0, 480.0, 1824.0
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if all(_ok(x, y, bx, hs, .0) for x, y in ring):
            m.polygon("paving_slab", ring, lambda xs, ys: ground(xs, ys) + .15, color="#adaba2")