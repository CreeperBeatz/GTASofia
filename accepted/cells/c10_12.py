"""c10_12 (ЖК Лагера, west half): courtyard life between the 4-floor brick rows and the towers.
Worn paths and pads where people walk, a bench cluster pad, flower beds at the block entries,
clothes lines in the courtyard, playground equipment at the mapped playground points."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, cell_box
from ks import roads as R

CLOTH = ("#b9c4c9", "#c9c2b4", "#8fa0ad", "#c4a99a", "#a8b09a")   # sun-faded sheets
SOIL = "#8a7a63"
LEAF = ("#5f7a4a", "#6d8654", "#556e42", "#7a8a52")
PAVE_DZ = 0.13
DIRT_DZ = 0.03


def _guards(cell):
    bx = cell_box(cell).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(bx)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(bx)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane)
    shapely.prepare(hs)
    return lane, hs


def _ok(lane, hs, x, y, rad=0.6, cell=None):
    """Free spot: inside the cell, out of traffic lanes and out of buildings."""
    if cell is not None:
        x0, y0, x1, y1 = cell_box(cell).bounds
        if not (x0 + rad < x < x1 - rad and y0 + rad < y < y1 - rad):
            return False
    p = Point(x, y).buffer(rad)
    return not lane.intersects(p) and not hs.intersects(p)


def _pad(m, ring, dz, color=None):
    m.polygon("paving_slab", ring, z=lambda xs, ys: ground(xs, ys) + dz, color=color)


def _disc(cx, cy, r, n=18):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bed(m, lane, hs, cell, x, y, r, rng_):
    """Flower bed: soil pad with a ring of shrubs, nothing floating."""
    if not _ok(lane, hs, x, y, r + .3, cell):
        return
    m.polygon("soil", _disc(x, y, r), z=lambda xs, ys: ground(xs, ys) + .12, color=SOIL)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng_.uniform(-.3, .3)
        rr = r * .55
        bx, by = x + rr * math.cos(a), y + rr * math.sin(a)
        m.box("grass", (bx, by, float(ground(bx, by)) + .32), (.72, .72, .60),
              rot=rng_.uniform(0, 90), color=rng_.choice(LEAF))


def _line(m, lane, hs, cell, x, y, ang, ln, rng_):
    """Clothes line across a courtyard: two poles, two wires, a few sheets."""
    if not all(_ok(lane, hs, x + math.cos(math.radians(ang)) * ln / 2 * s,
                   y + math.sin(math.radians(ang)) * ln / 2 * s, .5, cell) for s in (-1, 0, 1)):
        return
    if not _ok(lane, hs, x, y, .5, cell):
        return
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    g = float(ground(x, y))
    for s in (-1, 1):
        px, py = x + ca * ln / 2 * s, y + sa * ln / 2 * s
        m.tube("metal_dark", [(px, py, g - .05), (px, py, g + 2.1)], .035, sides=6, color="#3c3f43")
    for h in (1.95, 1.62):
        m.tube("metal_dark", [(x - ca * ln / 2, y - sa * ln / 2, g + h),
                              (x + ca * ln / 2, y + sa * ln / 2, g + h)], .010, sides=4, color="#4a4d50")
    for i in range(3):
        t = (-.62, .0, .62)[i]
        m.box("fabric", (x + ca * t, y + sa * t, g + 1.55), (.75, .03, .78),
              rot=math.degrees(math.atan2(sa, ca)) + rng_.uniform(-6, 6), color=rng_.choice(CLOTH))


def _path(m, pts, width, dz=.03):
    m.drape("soil", LineString(pts).buffer(width / 2, cap_style=2), dz, step=3.0)


def build(cell, m, lod):
    lane, hs = _guards(cell)
    r = rng(cell, "details")
    if lod >= 1:
        # far view: only the flat pads and paths, a few hundred triangles
        _path(m, [(352, 936), (352, 919), (360, 903)], 1.6)
        _path(m, [(305, 820), (335, 812), (362, 808)], 2.0)
        return
    # ---- bench cluster pad on the south edge, where the benches stand
    if _ok(lane, hs, 335, 812, 4.5, cell):
        _pad(m, _disc(335, 812, 4.2), PAVE_DZ, "#c9c5bb")
    # ---- flower beds at the entries of the brick rows
    for (bx, by) in ((345, 823), (372, 893), (356, 928)):
        _bed(m, lane, hs, cell, bx, by, 1.2, r)
    # ---- worn paths: block entries -> bench cluster and along the courtyard
    _path(m, [(352, 936), (352, 919), (360, 903)], 1.6)
    _path(m, [(305, 820), (335, 812), (362, 808)], 2.0)
    _path(m, [(360, 903), (376, 882), (390, 872)], 1.4)
    # ---- clothes lines in the courtyards between the rows
    _line(m, lane, hs, cell, 352, 919, 36, 9.0, r)
    _line(m, lane, hs, cell, 383, 886, -50, 8.0, r)
    # ---- ATM at its mapped spot (the coffee machine is inside a block: dropped)
    if _ok(lane, hs, 215.9, 973.1, .8, cell):
        g = float(ground(215.9, 973.1))
        m.box("metal_dark", (215.9, 973.1, g + .75), (.95, .55, 1.5), rot=0, color="#6e7276")
        m.box("flat", (215.9, 972.80, g + 1.15), (.50, .06, .35), rot=0, color="#20262b")
        m.box("flat", (215.9, 972.80, g + .80), (.40, .06, .18), rot=0, color="#3a4046")


def place(cell):
    r = rng(cell, "play")
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        x0, y0, x1, y1 = cell_box(cell).bounds
        if not (x0 + 3 < x < x1 - 3 and y0 + 3 < y < y1 - 3):
            continue
        ang = r.uniform(0, 180)
        z = float(ground(x, y)) + .06
        yield "furniture/swing", x - 2.0, y, z, ang, 1.0
        yield "furniture/slide", x + 2.0, y + .5, z, ang + 180, 1.0
        if r.random() < .8:
            yield "furniture/climbing_frame", x, y + 3.0, z, ang, 1.0