"""c28_18 — the quiet block between бул. Васил Левски, бул. Янко Сакъзов, Панайот Волов and
у. Оборище: 1926-1966 brick rows, the Hyatt Regency on its place by the square, a kindergarten
and three shared green yards behind the rows.

The map knows one bench in the whole cell; a Sofia block like this keeps its green alive. This
file adds:
  * worn desire lines across the three big lawns (the same soil shortcuts as in the park);
  * one oval flowerbed with a kerb in the middle yard by Оборище;
  * benches and bins around the lawns where people actually sit, all checked out of the
    traffic lanes and out of the buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WORN_DZ = .085          # 2.5 cm above the lawn / the mottled yard: no flicker
SOIL_DZ = .07
KERB_TOP = .14
BED_RIM = .22


# ------------------------------------------------------------------ small helpers (copied, cells stand alone)
def _free(x, y, cell, pad=.4):
    """True when a person can stand there: out of the traffic lanes and out of the buildings."""
    if R.in_lane(x, y, pad): return False
    pt = Point(x, y)
    for b in D.buildings:
        if b.poly().contains(pt): return False
    return True


def _z(x, y, sf):
    pt = Point(x, y)
    for k in ("path_paved", "pavement", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt): return ground(x, y) + .13
    return ground(x, y) + .06


def _ellipse(c, rx, ry, ang, n=16):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    x = c[0] + rx * np.cos(t) * ca - ry * np.sin(t) * sa
    y = c[1] + rx * np.cos(t) * sa + ry * np.sin(t) * ca
    return Polygon(np.column_stack([x, y]))


def _curve(a, b, bend, r):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    n = np.array([-d[1], d[0]]) / (L + 1e-9)
    m = (a + b) / 2 + n * bend * r.uniform(-1, 1) * min(L * .12, 4.0)
    return LineString([a, m, b])


def _spots(poly, n, sep, r, rad=3.0):
    inner = poly.buffer(-rad)
    if inner.is_empty: inner = poly.buffer(-rad * .4)
    if inner.is_empty: return []
    x0, y0, x1, y1 = inner.bounds
    step = max(2.0, min(8.0, (x1 - x0) / 8))
    cand = []
    yy = y0 + step / 2
    while yy <= y1:
        xx = x0 + step / 2
        while xx <= x1:
            if inner.contains(Point(xx, yy)): cand.append((xx, yy))
            xx += step
        yy += step
    r.shuffle(cand)
    out = []
    for p in cand:
        if all(math.dist(p, q) > sep for q in out): out.append(p)
        if len(out) == n: break
    return out


def _lawns(cell):
    sf = surfaces(cell)
    g = sf.get("grass")
    if g is None or g.is_empty: return []
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return sorted((p for p in parts if p.area > 240), key=lambda p: -p.area)


def _worn(cell):
    out = []
    for i, g in enumerate(_lawns(cell)):
        r = rng(cell, "worn", i)
        pts = _spots(g, 3, 16.0, r, rad=2.5)
        if len(pts) < 2: continue
        polys = []
        for k in range(2 if g.area > 1200 else 1):
            a, b = pts[k], pts[(k + 1) % len(pts)]
            w = r.uniform(1.0, 1.6)
            line = _curve(a, b, .5, r).buffer(w / 2, resolution=4)
            for e in (a, b):
                line = unary_union([line, _ellipse(e, w * .9, w * .6, r.uniform(0, math.pi), 10)])
            polys.append(line.intersection(g))
        u = unary_union([p for p in polys if not p.is_empty])
        if u.area > 10: out.append(u)
    return out


def _bed(cell):
    """The one flowerbed: middle of the biggest lawn that is not on a road corner."""
    for i, g in enumerate(_lawns(cell)[:4]):
        r = rng(cell, "bed", i)
        c = g.representative_point()
        rx, ry = r.uniform(2.2, 3.0), r.uniform(1.4, 1.9)
        ang = r.uniform(0, math.pi)
        bed = _ellipse((c.x, c.y), rx + BED_RIM, ry + BED_RIM, ang)
        if not g.contains(bed): continue
        if not _free(c.x, c.y, cell, 1.2): continue
        return (c.x, c.y, rx, ry, ang)
    return None


# ------------------------------------------------------------------ the mesh
def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    for u in _worn(cell):
        m.drape("grass_dry", u, WORN_DZ, step)
    bed = _bed(cell)
    if bed:
        (cx, cy, rx, ry, ang) = bed
        zc = ground(cx, cy)
        inner = _ellipse((cx, cy), rx, ry, ang)
        outer = _ellipse((cx, cy), rx + BED_RIM, ry + BED_RIM, ang)
        m.drape("soil", inner, SOIL_DZ, step)
        if not lod:
            m.prism("kerb", list(outer.exterior.coords)[:-1], zc - .1, zc + KERB_TOP,
                    holes=[list(inner.exterior.coords)[:-1]], top_color="#b9b4ab")
    return m


# ------------------------------------------------------------------ the props
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "yards")
    mapped = [p for p in D.points.get("bench", ()) if p["cell"] == cell]
    out = []
    # benches: one or two per lawn, facing its middle, never on the mapped spot
    for i, g in enumerate(_lawns(cell)):
        if len(out) >= 7: break
        rr = rng(cell, "lawnbench", i)
        for (x, y) in _spots(g, 1, 14.0, rr, rad=2.5):
            if any(math.dist((x, y), (p["x"], p["y"])) < 8 for p in mapped): continue
            if not _free(x, y, cell, .5): continue
            c = g.representative_point()
            rot = math.degrees(math.atan2(c.y - y, c.x - x))
            out.append(("furniture/bench", x, y, rot))
            break
    # bins: one by each big lawn
    for i, g in enumerate(_lawns(cell)[:3]):
        rr = rng(cell, "lawnbin", i)
        (x, y) = g.representative_point().coords[0]
        x += rr.uniform(-3, 3); y += rr.uniform(-3, 3)
        if _free(x, y, cell, .5): out.append(("furniture/bin_steel", x, y, rr.uniform(0, 360)))
    for nm, x, y, rot in out:
        yield nm, x, y, _z(x, y, sf), rot, 1.0
