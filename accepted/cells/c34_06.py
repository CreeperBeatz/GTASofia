"""Streets and courtyards of c34_06 (iztok NW): the yards between the brick co-op
rows (bl. 52-64) and the panel blocks get what the generic ground leaves empty -
worn dirt paths people actually walk, clothes lines between the blocks, small
fenced vegetable gardens, a sandbox by the playground, benches under the mapped
trees and waste containers by the entrances.

Sizes in metres, all constants below. lod 0 full detail, lod 1 only the flat paths.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c34_06"

PATH_W = 2.0            # worn path width
PATH_DZ = 0.075         # path surface above the terrain (yard drapes at .06)
GRASS_DZ = 0.06
POLE_H = 2.3            # clothes-line pole
LINE_SAG = 0.22
FENCE_H = 1.05          # low wire fence of the small gardens
FENCE_POST = 2.2        # post spacing
SAND_BOX = 3.0          # sandbox side
CLOTH = ["#c9c5ba", "#8fa3b0", "#b0563f", "#d8d3c4", "#7c8a6f", "#a8836a"]   # faded laundry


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
        if k == 0:                                    # laundry on the upper line only
            n = r.randint(2, 4)
            for i in range(n):
                t = (i + .5) / n + r.uniform(-.06, .06)
                x = x0 + (x1 - x0) * t
                y = y0 + (y1 - y0) * t
                z = g0 + (g1 - g0) * t + h - LINE_SAG * math.sin(math.pi * t)
                w, hgt = r.uniform(.5, .9), r.uniform(.6, 1.1)
                col = r.choice(CLOTH)
                m.box("flat", (x, y, z - hgt / 2), (w, .014, hgt), rot=0, color=col)   # thin slab, visible both sides


def garden(m, poly, r):
    """Small fenced vegetable plot inside a yard: soil bed, low wire fence, gate gap."""
    L, W = r.uniform(5.5, 8.0), r.uniform(3.6, 4.6)
    ang = _mbr_angle(poly) + r.uniform(-8, 8)
    c = poly.representative_point()
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    rect = Polygon([(c.x + u * ca - v * sa, c.y + u * sa + v * ca)
                    for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))])
    if not poly.buffer(-1.2).contains(rect):
        return False
    bed = rect.buffer(-.25)
    m.drape("soil", bed, .09, 2)
    # crop rows: low ridges of greens along the long side of the bed
    zc = ground(c.x, c.y) + .09
    for v in (-W / 4.2, 0.0, W / 4.2):
        u0, u1 = -L / 2 + .7, L / 2 - .7
        x0r = c.x + u0 * ca - v * sa
        y0r = c.y + u0 * sa + v * ca
        x1r = c.x + u1 * ca - v * sa
        y1r = c.y + u1 * sa + v * ca
        col = r.choice(["#5a6b3f", "#4e6038", "#66754a"])
        m.box("flat", ((x0r + x1r) / 2, (y0r + y1r) / 2, zc + .06), (u1 - u0, .38, .13), rot=ang, color=col)
    ring = list(rect.exterior.coords)
    gate = r.randrange(4)                             # one side left open as the gate
    for i in range(4):
        if i == gate:
            continue
        p, q = ring[i], ring[i + 1]
        Ln = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(2, round(Ln / FENCE_POST))
        prev = None
        for k in range(n + 1):
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            gz = ground(x, y)
            m.tube("metal", [(x, y, gz - .03), (x, y, gz + FENCE_H)], .028, 4, color="#85827a")
            if prev is not None:
                for h in (.5, .95):
                    m.tube("metal_dark", [(prev[0], prev[1], gz + h), (x, y, gz + h)], .01, 3, color="#63645f")
            prev = (x, y)
    return True


def sandbox(m, x, y, r):
    """Wood-framed sandbox on the grass."""
    s = SAND_BOX
    z = ground(x, y)
    m.drape("sand", Polygon([(x - s / 2 + .1, y - s / 2 + .1), (x + s / 2 - .1, y - s / 2 + .1),
                             (x + s / 2 - .1, y + s / 2 - .1), (x - s / 2 + .1, y + s / 2 - .1)]), z + .12, 1.5)
    for (cx, cy, sx, sy) in ((x, y - s / 2 + .04, s, .08), (x, y + s / 2 - .04, s, .08),
                             (x - s / 2 + .04, y, .08, s - .16), (x + s / 2 - .04, y, .08, s - .16)):
        m.box("wood", (cx, cy, z + .17), (sx, sy, .34), rot=0, color="#9c7c54")


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    cb = _box(cell)
    r = rng(cell, "court")
    worn_paths(m, cell, cb, lod)
    if lod:
        return
    yards = _yards(cell, cb, 300.0)
    # clothes lines in the wide yards between the block rows
    for poly in yards:
        if poly.area < 700 or r.random() < .35:
            continue
        c = poly.representative_point()
        a = math.radians(_mbr_angle(poly) + r.uniform(-15, 15))
        L = r.uniform(6.0, 9.0)
        x0, y0 = c.x - math.cos(a) * L / 2, c.y - math.sin(a) * L / 2
        x1, y1 = c.x + math.cos(a) * L / 2, c.y + math.sin(a) * L / 2
        if poly.buffer(-1.5).contains(Point(x0, y0)) and poly.buffer(-1.5).contains(Point(x1, y1)) \
                and not R.in_lane(x0, y0, 1.0) and not R.in_lane(x1, y1, 1.0):
            clothes_line(m, x0, y0, x1, y1, r)
    # one small garden and, near the playground, a sandbox
    for poly in yards:
        if poly.area > 350 and r.random() < .7:
            garden(m, poly, r)
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=playground":
            poly = Polygon(a["ring"]).intersection(cb)
            if poly.area < 30:
                continue
            c = poly.representative_point()
            x, y = R.push_out(c.x + r.uniform(-3, 3), c.y + r.uniform(-3, 3), 1.2) or (c.x, c.y)
            if not R.in_lane(x, y, 1.0):
                sandbox(m, x, y, r)


def place(cell):
    """Benches under the mapped courtyard trees, containers and a picnic table."""
    cb = _box(cell)
    r = rng(cell, "place")
    sf = surfaces(cell)
    yards = _polys(sf.get("yard"))

    def in_yard(x, y):
        return any(p.buffer(-1.0).covers(Point(x, y)) for p in yards)

    # benches: some of the trees standing in a yard get one 1.6 m away
    n = 0
    for t in _trees(cell):
        if n >= 6 or r.random() > .3:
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
    # waste containers and a bin by the yards, aligned with the block rows
    for poly in _yards(cell, cb, 500.0):
        c = poly.representative_point()
        if r.random() < .5:
            continue
        ang = _mbr_angle(poly)
        x, y = R.push_out(c.x + r.uniform(-4, 4), c.y + r.uniform(-4, 4), 1.0) or (c.x, c.y)
        if R.in_lane(x, y, 1.0) or not in_yard(x, y):
            continue
        yield "furniture/container", x, y, float(ground(x, y)) + .06, ang + r.uniform(-5, 5), 1.0
        yield "furniture/bin_steel", x + 1.4, y + .3, float(ground(x, y)) + .06, ang, 1.0
    # picnic table by the pitch / wood edge
    for a in D.in_cell("areas", cell):
        if a["kind"] in ("leisure=pitch", "leisure=playground"):
            poly = Polygon(a["ring"]).intersection(cb)
            if poly.area < 40:
                continue
            c = poly.representative_point()
            x, y = c.x + r.uniform(-3, 3), c.y + r.uniform(-3, 3)
            if R.in_lane(x, y, 1.0):
                x, y = c.x, c.y
            yield "furniture/picnic_table", x, y, float(ground(x, y)) + .06, r.uniform(0, 180), 1.0
            break