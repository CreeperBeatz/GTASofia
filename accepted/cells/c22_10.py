"""c22_10: the west end of Cherni Vrah boulevard - 1930s-1970s blocks, garages and the
neighbourhood garden "Баня Лозенец" (w157725768) in the north-east corner.

The garden already has its paved footway network from the map data; this file adds what the
data does not carry and what every Sofia garden has: worn desire lines cut across the grass
between the bends of the paving, a couple of flower beds along the main walk, and the gravel
apron the garages on Бисер open onto. All helpers are local - cell files stand alone.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng

PARK = "w157725768"
GARAGE = "m2270620474"
SOIL = "#bfb29a"
GRAVEL = "#c6c2b8"
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def _ribbon(pts, w):
    """polygon strip of width w along a polyline"""
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        nrm = np.array([-d[1], d[0]])
        left.append((p[0] + nrm[0] * w / 2, p[1] + nrm[1] * w / 2))
        right.append((p[0] - nrm[0] * w / 2, p[1] - nrm[1] * w / 2))
    return Polygon(left + right[::-1])


def _bezier(a, m, b, n=9):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * m[0] + t ** 2 * b[0],
                    (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * m[1] + t ** 2 * b[1]))
    return out


def _clip(g, bx, pad=1.0):
    c = g.intersection(SBox(*bx).buffer(pad))
    return c if not c.is_empty else None


def _clump(m, x, y, z, w, h, color):
    """two crossed double-sided quads: a flower clump"""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        a, b, c, d = (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
        m.quad("plastic", a, b, c, d, color)
        m.quad("plastic", d, c, b, a, color)


def _flowerbed(m, g, r, lod):
    m.drape("soil", g, .06, 3)
    if lod: return
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], list(g.exterior.coords), closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.2)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(6, min(30, int(g.area / 6)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        _clump(m, cx, cy, ground(cx, cy) + .06, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


def _park_poly(bx):
    near = SBox(*bx).buffer(30)
    bld = shapely.union_all([o.poly() for o in D.buildings if o.poly().intersects(near)])
    for a in D.in_cell("areas", "c22_10"):
        if a["id"] == PARK:
            g = Polygon(a["ring"], a.get("holes") or ()).intersection(SBox(*bx)).difference(bld)
            return g if not g.is_empty else None
    return None


# worn desire lines: both ends on the paved network, a straighter chord across a bend of it
_DESIRE = [((2699.04, 573.92), (2708.6, 566.4), (2715.94, 553.81)),
           ((2691.34, 549.46), (2694.8, 530.5), (2695.5, 511.23)),
           ((2748.79, 566.51), (2756.4, 560.6), (2761.56, 552.14))]


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    park = _park_poly(bx)
    if park is None: return
    r = rng(PARK, "garden")
    # worn strips across the grass, clipped to the garden
    for a, mid, b in _DESIRE:
        ln = LineString(_bezier(a, mid, b, 10))
        g = _clip(_ribbon(list(ln.coords), r.uniform(1.0, 1.3)), bx)
        if g is not None: m.drape("soil", g, .03, 2.0, SOIL)
    # flower beds beside the main west-east walk, on its north side
    walk = LineString([(2684.84, 549.04), (2691.34, 549.46), (2715.94, 553.81), (2748.79, 566.51)])
    for f, side in ((.30, 1), (.62, -1), (.85, 1)):
        c = walk.interpolate(walk.length * f)
        q = walk.interpolate(min(walk.length, walk.length * f + .8)); q0 = walk.interpolate(max(0, walk.length * f - .8))
        dx, dy = q.x - q0.x, q.y - q0.y; dl = math.hypot(dx, dy) or 1
        cx, cy = c.x - dy / dl * 4.6 * side, c.y + dx / dl * 4.6 * side
        bed = Point(cx, cy).buffer(r.uniform(1.9, 2.6)).intersection(park.buffer(-1.5))
        if bed.is_empty or getattr(bed, "geom_type", "") != "Polygon" or bed.area < 6: continue
        _flowerbed(m, bed, r, lod)


def place(cell):
    """the garden already carries its ten bench points; nothing extra to place here"""
    return
    yield