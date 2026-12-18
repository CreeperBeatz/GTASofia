"""c11_11 (the park south of бул. Цар Борис III, бл. 23А, the restaurant pavilion):
the sculpture alley "Семейство" gets a worn paved walk and small plazas, flower beds beside the
benches, paved pads under the two bench groups; the info board stands at the main sculpture and
the court clock hangs on the arm of the court building that lies in this cell."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, cell_box
from ks import roads as R

SOIL = "#8a7a63"
LEAF = ("#5f7a4a", "#6d8654", "#556e42", "#7a8a52")
PAVE_DZ = 0.13
# the sculpture alley, mapped as artwork points
ALLEY = [(463, 609), (465, 615), (476, 615), (479, 641), (493, 650), (504, 645), (512, 663), (522, 657)]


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
    if cell is not None:
        x0, y0, x1, y1 = cell_box(cell).bounds
        if not (x0 + rad < x < x1 - rad and y0 + rad < y < y1 - rad):
            return False
    p = Point(x, y).buffer(rad)
    return not lane.intersects(p) and not hs.intersects(p)


def _disc(cx, cy, r, n=18):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bed(m, lane, hs, cell, x, y, r, rng_):
    if not _ok(lane, hs, x, y, r + .3, cell):
        return
    m.polygon("soil", _disc(x, y, r), z=lambda xs, ys: ground(xs, ys) + .12, color=SOIL)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng_.uniform(-.3, .3)
        rr = r * .55
        bx, by = x + rr * math.cos(a), y + rr * math.sin(a)
        m.box("grass", (bx, by, float(ground(bx, by)) + .32), (.72, .72, .60),
              rot=rng_.uniform(0, 90), color=rng_.choice(LEAF))


def _path(m, pts, width, dz=.03, mat="soil"):
    m.drape(mat, LineString(pts).buffer(width / 2, cap_style=2), dz, step=3.0)


def build(cell, m, lod):
    lane, hs = _guards(cell)
    r = rng(cell, "details")
    if lod >= 1:
        _path(m, ALLEY[1:6], 2.2, PAVE_DZ, "paving_slab")
        m.polygon("paving_slab", _disc(476, 615, 3.5, 14),
                  z=lambda xs, ys: ground(xs, ys) + PAVE_DZ, color="#c9c5bb")
        return
    # ---- paved walk along the sculpture alley + plaza at the "Семейство" group
    if _ok(lane, hs, 476, 615, 4.0, cell):
        _path(m, ALLEY[1:6], 2.2, PAVE_DZ, "paving_slab")
        m.polygon("paving_slab", _disc(476, 615, 3.5),
                  z=lambda xs, ys: ground(xs, ys) + PAVE_DZ, color="#c9c5bb")
    # ---- flower beds beside the walk and the benches
    for (bx, by) in ((468, 622), (484, 634), (498, 648), (516, 660)):
        _bed(m, lane, hs, cell, bx, by, 1.1, r)
    # ---- paved pads under the two bench groups at the park edge
    for (bx, by) in ((540, 607.5), (445, 606.5)):
        if _ok(lane, hs, bx, by, 3.0, cell):
            m.polygon("paving_slab", _disc(bx, by, 2.6, 14),
                      z=lambda xs, ys: ground(xs, ys) + PAVE_DZ, color="#c9c5bb")
    # ---- worn dirt links from the walk to the bench groups and the fitness area
    _path(m, [(504, 645), (520, 630), (536, 612), (541, 608)], 1.4)
    _path(m, [(465, 615), (455, 610), (445, 607)], 1.4)
    # ---- the court clock at the courtyard entrance: a dark square plate on the wall,
    # pale face, two hands (poi amenity=clock on edge 11; the arm lies in this cell)
    b = D.by_id["w1559872284"]
    e = b.edges[11]
    p0, p1 = b.ring[11], b.ring[12]
    at = LineString([p0, p1]).interpolate(4.91)
    n = e["normal"]
    cx, cy = at.x + n[0] * .10, at.y + n[1] * .10
    cz = b.zg + 3.6
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    m.box("metal_dark", (cx, cy, cz), (.80, .10, .80), rot=ang, color="#4a4d50")
    m.box("flat", (cx + n[0] * .07, cy + n[1] * .07, cz), (.62, .05, .62), rot=ang, color="#e8e4da")
    m.box("metal_dark", (cx + n[0] * .11, cy + n[1] * .11, cz + .12), (.05, .04, .30), rot=ang, color="#23262a")
    m.box("metal_dark", (cx + n[0] * .11, cy + n[1] * .11, cz + .02), (.22, .04, .05), rot=ang, color="#23262a")


def place(cell):
    yield "furniture/info_board", 473.0, 612.0, float(ground(473.0, 612.0)) + .13, 55.0, 1.0