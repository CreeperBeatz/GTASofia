"""Streets and courtyards of c33_05 (iztok NW): the little square пл. Хосе Марти
by Незабравка gets its flower beds and brick edging, and the house yards between
Академик Методи Попов / Никола Мирчев get worn paths, a clothes line or two,
benches under the mapped trees and a waste container by the yards.

Sizes in metres, constants below. lod 0 full detail, lod 1 only the flat paths.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c33_05"

PATH_DZ = 0.075         # path surface above the terrain (yard drapes at .06)
BED_DZ = 0.19           # flower bed soil above the square paving (.13)
BED_EDGE_H = 0.22       # brick edging above the paving
POLE_H = 2.3            # clothes-line pole
LINE_SAG = 0.22
MEMORIAL = (4941.56, -524.4)     # the Хосе Марти bust: keep the beds clear of it
CLOTH = ["#c9c5ba", "#8fa3b0", "#b0563f", "#d8d3c4", "#7c8a6f", "#a8836a"]


# ---------------------------------------------------------------- helpers
def _polys(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _yards(cell, cb, min_area=140.0):
    out = []
    for p in _polys(surfaces(cell).get("yard")):
        p = p.intersection(cb)
        if not p.is_empty and p.area >= min_area:
            out.append(p)
    return out


def _mbr_angle(poly):
    co = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, ba = -1, 0.0
    for i in range(len(co) - 1):
        d = math.hypot(co[i + 1][0] - co[i][0], co[i + 1][1] - co[i][1])
        if d > best:
            best, ba = d, math.degrees(math.atan2(co[i + 1][1] - co[i][1], co[i + 1][0] - co[i][0]))
    return ba


def _trees(cell):
    return [p for p in D.points.get("tree", ()) if p.get("cell") == CELL]


# ---------------------------------------------------------------- pieces
def worn_paths(m, cell, cb, lod):
    """One trodden line across every yard, along its long axis with jitter."""
    r = rng(cell, "paths")
    for poly in _yards(cell, cb):
        c = poly.representative_point()
        a = math.radians(_mbr_angle(poly) + r.uniform(-24, 24))
        L = math.sqrt(poly.area) * 1.5
        p0 = (c.x - math.cos(a) * L / 2, c.y - math.sin(a) * L / 2)
        p1 = (c.x + math.cos(a) * L / 2, c.y + math.sin(a) * L / 2)
        mid = (c.x + r.uniform(-2.5, 2.5), c.y + r.uniform(-2.5, 2.5))
        line = LineString([p0, mid, p1])
        strip = line.buffer(r.uniform(.85, 1.15), cap_style=2).intersection(poly).intersection(cb)
        if strip.is_empty or strip.area < 10:
            continue
        m.drape("gravel", strip, PATH_DZ, 2, "#cfc8ba")     # trodden dirt-gravel path


def flower_beds(m, poly, r):
    """Round flower beds with a low brick edge in the square, clear of the bust."""
    inner = poly.buffer(-2.0)
    if inner.is_empty:
        return
    x0, y0, x1, y1 = inner.bounds
    cand = []
    for gx in range(math.ceil(x0 / 6), math.floor(x1 / 6) + 1):
        for gy in range(math.ceil(y0 / 6), math.floor(y1 / 6) + 1):
            x, y = gx * 6 + r.uniform(-1.5, 1.5), gy * 6 + r.uniform(-1.5, 1.5)
            if inner.contains(Point(x, y)) and math.hypot(x - MEMORIAL[0], y - MEMORIAL[1]) > 6.0:
                cand.append((x, y))
    r.shuffle(cand)
    for (x, y) in cand[:4]:
        rad = r.uniform(1.1, 1.6)
        ring = [(x + rad * math.cos(t), y + rad * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]]
        bed = Polygon(ring)
        m.drape("soil", bed, BED_DZ, 1.5, "#6a5b46")
        pts = [(px, py, ground(px, py) + BED_DZ + BED_EDGE_H) for px, py in ring]
        m.sweep("brick", [(-.09, -BED_DZ), (.09, -BED_DZ), (.09, BED_EDGE_H), (-.09, BED_EDGE_H)],
                pts, z=lambda xs, ys: ground(xs, ys) + BED_DZ, closed=True, color="#9a6a52")
        # a few blooms: small tinted cards above the soil
        for k in range(r.randint(5, 9)):
            a = r.uniform(0, 2 * math.pi)
            rr = r.uniform(0, rad - .35)
            bx, by = x + math.cos(a) * rr, y + math.sin(a) * rr
            z = ground(bx, by) + BED_DZ
            col = r.choice(["#a04a5a", "#b08a3a", "#8a5a8a", "#c05a3a"])
            s = r.uniform(.10, .18)
            m.box("flat", (bx, by, z + r.uniform(.15, .3)), (2 * s, .02, r.uniform(.2, .38)), rot=0, color=col)


def clothes_line(m, x0, y0, x1, y1, r):
    """Two poles and two sagging wires with a few pieces of laundry."""
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("metal", [(x, y, gz - .05), (x, y, gz + POLE_H)], .035, 5, color="#8f8c85")
    for k, h in enumerate((POLE_H - .12, POLE_H - .52)):
        pts = []
        for t in (0.0, .25, .5, .75, 1.0):
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            z = g0 + (g1 - g0) * t + h - LINE_SAG * math.sin(math.pi * t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, .008, 3, color="#6a6b6e")
        if k == 0:
            n = r.randint(2, 4)
            for i in range(n):
                t = (i + .5) / n + r.uniform(-.06, .06)
                x = x0 + (x1 - x0) * t
                y = y0 + (y1 - y0) * t
                z = g0 + (g1 - g0) * t + h - LINE_SAG * math.sin(math.pi * t)
                w, hgt = r.uniform(.5, .9), r.uniform(.6, 1.1)
                col = r.choice(CLOTH)
                m.box("flat", (x, y, z - hgt / 2), (w, .014, hgt), rot=0, color=col)   # thin slab, visible both sides


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    cb = _box(cell)
    r = rng(cell, "court")
    worn_paths(m, cell, cb, lod)
    if lod:
        return
    # the square: flower beds
    for a in D.in_cell("areas", cell):
        if a["kind"] == "place=square":
            poly = Polygon(a["ring"]).intersection(cb)
            if poly.area > 60:
                flower_beds(m, poly, r)
    # clothes lines in the house yards
    for poly in _yards(cell, cb, 350.0):
        if r.random() < .45:
            continue
        c = poly.representative_point()
        a = math.radians(_mbr_angle(poly) + r.uniform(-15, 15))
        L = r.uniform(6.0, 9.0)
        x0, y0 = c.x - math.cos(a) * L / 2, c.y - math.sin(a) * L / 2
        x1, y1 = c.x + math.cos(a) * L / 2, c.y + math.sin(a) * L / 2
        if poly.buffer(-1.5).contains(Point(x0, y0)) and poly.buffer(-1.5).contains(Point(x1, y1)) \
                and not R.in_lane(x0, y0, 1.0) and not R.in_lane(x1, y1, 1.0):
            clothes_line(m, x0, y0, x1, y1, r)


def place(cell):
    """Benches under the mapped trees and a container by one yard."""
    cb = _box(cell)
    r = rng(cell, "place")
    sf = surfaces(cell)
    yards = _polys(sf.get("yard"))

    def in_yard(x, y):
        return any(p.buffer(-1.0).covers(Point(x, y)) for p in yards)

    n = 0
    for t in _trees(cell):
        if n >= 5 or r.random() > .25:
            continue
        x, y = t["x"], t["y"]
        if not cb.buffer(-3).contains(Point(x, y)) or R.in_lane(x, y, 1.5):
            continue
        a = r.uniform(0, 2 * math.pi)
        bx, by = x + math.cos(a) * 1.7, y + math.sin(a) * 1.7
        if not in_yard(bx, by):
            continue
        z = float(ground(bx, by)) + .06
        yield "furniture/bench", bx, by, z, r.uniform(0, 360), r.uniform(.92, 1.05)
        n += 1
    for poly in _yards(cell, cb, 500.0):
        c = poly.representative_point()
        ang = _mbr_angle(poly)
        x, y = R.push_out(c.x + r.uniform(-4, 4), c.y + r.uniform(-4, 4), 1.0) or (c.x, c.y)
        if R.in_lane(x, y, 1.0) or not in_yard(x, y):
            continue
        yield "furniture/container", x, y, float(ground(x, y)) + .06, ang + r.uniform(-5, 5), 1.0
        break