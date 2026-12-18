"""Cell c15_13 (кв. Крива река, south Krasno Selo): the bits the generic modules leave empty.

- the school forecourt: Елин Пелин mural on the facade, flower beds, worn path to the gate
- panel-block courtyards (бл. 18/20, Крива река бл. 11, Райко Жинзифов 4): worn gravel paths
  people actually walk, clothes lines, small fenced garden plots
- the little square by the fountain at Яков Крайков / Ами Буе: benches, flower beds
Only lod 0 gets geometry; lod 1 stays empty (the budget is tiny)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as RD

PATH_DZ = 0.10        # worn gravel paths sit on the yard apron (0.08), under the pavement (0.13)
PLAZA_DZ = 0.135      # new paving: 5 mm above the pavement slabs, no flicker
PATH_W = 2.0          # m, worn path width
GRAVEL_TINT = "#d8d4cc"


def _ok_outside_buildings(g, cell, pad=0.3):
    """True where the geometry does not cut a building."""
    blds = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    q = shapely.make_valid(g).buffer(pad)
    for b in blds:
        if q.intersects(b): return False
    return True


def _lanes(cell, lane_margin=0.0):
    import shapely
    from ks import roads as RO
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1 + lane_margin, cap_style=2) for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
    return shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)


def _free(m, g, cell, lane_margin=0.0):
    """True where a ground patch may lie: clear of buildings (0.5 m) and traffic lanes."""
    blds = [Polygon(b.ring).buffer(0.5) for b in D.in_cell("buildings", cell)]
    if any(g.intersects(x) for x in blds): return False
    return g.intersection(_lanes(cell, lane_margin)).area < 0.05


def _path(m, pts, cell, w=PATH_W, dz=PATH_DZ, mat="gravel", color=GRAVEL_TINT):
    """A worn path: each segment is drawn only where it fits between the buildings
    and off the lanes, so the route adapts to the yard instead of vanishing."""
    for a, b in zip(pts, pts[1:]):
        seg = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2)
        if not _free(m, seg, cell): continue
        m.drape(mat, seg, dz, 4, color)


def _free_spot(cell, x, y, pad=0.4):
    """True where a person-sized object may stand: no lane, no building."""
    if RD.in_lane(x, y, margin=pad): return False
    for b in D.in_cell("buildings", cell):
        if Point(x, y).distance(Polygon(b.ring)) < pad: return False
    return True


def _clothes_line(m, a, b, z, cell=None):
    """Two steel poles and a sagging wire between them."""
    if cell is not None and not all(_free_spot(cell, x, y) for x, y in (a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))):
        return
    for (x, y) in (a, b):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.1)], 0.024, 6, "#5a564e")
    ax, ay = a; bx, by = b
    L = math.dist(a, b)
    if L > 14 or L < 3: return
    za = z + 2.0; zb = z + 2.0; zm = z + 1.86
    mx, my = (ax + bx) / 2, (ay + by) / 2
    dx, dy = (bx - ax) / L, (by - ay) / L
    t = 0.03
    m.quad("metal_dark", (ax, ay, za), (bx, by, zb), (bx, by, zb - t), (ax, ay, za - t), "#6a665e")
    m.quad("metal_dark", (mx - dy * t, my + dx * t, zm + t), (mx + dy * t, my - dx * t, zm + t),
           (mx + dy * t, my - dx * t, zm - t), (mx - dy * t, my + dx * t, zm - t), "#6a665e")


def _garden_plot(m, x0, y0, w, d, z):
    """A small fenced kitchen garden: soil bed, thin posts, two wires."""
    r = sbox(x0, y0, x0 + w, y0 + d)
    m.drape("soil", r, 0.10, 4, "#b0977c")
    posts = [(x0, y0), (x0 + w / 2, y0), (x0 + w, y0), (x0 + w, y0 + d / 2), (x0 + w, y0 + d),
             (x0 + w / 2, y0 + d), (x0, y0 + d), (x0, y0 + d / 2)]
    for (px, py) in posts:
        m.tube("metal_dark", [(px, py, z + 0.08), (px, py, z + 0.95)], 0.02, 5, "#6a665e")
    for (p, q) in zip(posts, posts[1:] + posts[:1]):
        for h in (0.55, 0.9):
            m.quad("metal_dark", (*p, z + h), (*q, z + h), (*q, z + h - 0.012), (*p, z + h - 0.012), "#77736b")


def _mural(m, x, y, nx, ny, zg):
    """The Елин Пелин mural: framed oil painting on the school facade, 4 cm off the wall."""
    # ---- the Елин Пелин mural: framed oil painting on the school facade, 4 cm off the wall.
    #      Light ochre ground so it reads as a painting from the street, dark portrait, lit face.
    tx, ty = -ny, nx                        # along the wall
    hw, hc = 0.85, 0.62                     # half width, half height of the canvas
    zc = zg + 2.45
    off = 0.045
    P = lambda u, v: (x + tx * u + nx * off, y + ty * u + ny * off, zc + v)
    Q = lambda u, v: (x + tx * u + nx * (off - 0.02), y + ty * u + ny * (off - 0.02), zc + v)
    m.quad("wood", P(-hw - .08, -hc - .08), P(hw + .08, -hc - .08), P(hw + .08, hc + .08), P(-hw - .08, hc + .08), "#4a3826")
    m.quad("plaster", Q(-hw, -hc), Q(hw, -hc), Q(hw, hc), Q(-hw, hc), "#c9b98e")          # canvas ground, sun-faded ochre
    m.quad("plaster", Q(-hw * .55, -hc * .85), Q(hw * .3, -hc * .85), Q(hw * .3, hc * .3), Q(-hw * .55, hc * .3), "#5d4c35")   # the portrait field, dark umber
    m.quad("plaster", Q(-hw * .32, -hc * .15), Q(hw * .12, -hc * .15), Q(hw * .12, hc * .7), Q(-hw * .32, hc * .7), "#b39b6e")  # the face lit
    m.quad("plaster", Q(-hw * .42, -hc * .62), Q(hw * .2, -hc * .62), Q(hw * .2, -hc * .3), Q(-hw * .42, -hc * .3), "#3f4a3a")  # dark jacket / green field
    m.quad("plaster", Q(-hw, -hc - .34), Q(hw, -hc - .34), Q(hw, -hc - .14), Q(-hw, -hc - .14), "#d8d2c0")  # name plaque


def build(cell, m, lod):
    if lod > 0: return
    cb = cell_box(cell)

    # ---- school forecourt (north of the school, along Феликс Каниц)
    b = D.by_id["w166218366"]
    e = b.edges[10]
    p, q = b.ring[10], b.ring[11]
    L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx                                    # outward normal (0.41, 0.91)
    zg = ground(1254.2, 1058.3)
    _mural(m, 1254.18, 1058.28, nx, ny, zg)
    # flower beds flank the mural along the wall (4 m to either side), never in front of it
    for (fx, fy) in ((1258.5, 1057.5), (1249.8, 1060.9)):
        g = Point(fx, fy).buffer(1.05, resolution=8)
        if g.intersects(cb) and _ok_outside_buildings(g, cell, 0.05):
            m.drape("soil", g, 0.16, 4, "#8a6f52")
    _path(m, [(1257.0, 1057.5), (1262.0, 1062.0), (1268.0, 1064.0)], cell, w=1.8)   # gate to the pavement

    # ---- courtyards: worn paths between the houses (the router drops segments that do not fit)
    _path(m, [(1258.0, 1062.0), (1272.0, 1064.0), (1284.0, 1076.0)], cell)          # school yard into the court
    _path(m, [(1330.0, 1090.0), (1338.0, 1080.0), (1336.0, 1062.0)], cell)          # north strip between the blocks
    _path(m, [(1338.0, 1080.0), (1341.0, 1098.0)], cell)                            # down the middle
    _path(m, [(1358.0, 1145.0), (1360.0, 1162.0)], cell)                            # east court
    _path(m, [(1344.0, 1192.0), (1348.0, 1199.0)], cell)                            # gap in the south houses to the fountain
    _path(m, [(1360.0, 1180.0), (1368.0, 1192.0)], cell)                            # east court to the corner
    _path(m, [(1222.0, 1196.0), (1240.0, 1196.0)], cell)                            # along the south houses

    # ---- clothes lines in the courtyards
    _clothes_line(m, (1268.0, 1157.0), (1273.0, 1162.0), ground(1270.0, 1160.0), cell)
    _clothes_line(m, (1333.0, 1095.0), (1338.0, 1102.0), ground(1335.0, 1098.0), cell)
    _clothes_line(m, (1392.0, 1155.0), (1396.0, 1162.0), ground(1394.0, 1158.0), cell)

    # ---- small fenced kitchen gardens in the yards
    for (gx, gy, gw, gd) in ((1264.0, 1152.0, 4.0, 3.0), (1352.0, 1180.0, 3.5, 4.0)):
        g = sbox(gx, gy, gx + gw, gy + gd)
        corners = ((gx, gy), (gx + gw, gy), (gx, gy + gd), (gx + gw, gy + gd))
        if _ok_outside_buildings(g, cell, 0.2) and all(_free_spot(cell, px, py, 0.3) for px, py in corners):
            _garden_plot(m, gx, gy, gw, gd, ground(gx + gw / 2, gy + gd / 2))

    # ---- the little square by the fountain (Яков Крайков / Ами Буе): flower beds only,
    #      the data already has a paved area here
    for (fx, fy) in ((1336.5, 1200.5), (1346.5, 1193.5)):
        g = Point(fx, fy).buffer(0.9, resolution=8)
        if _ok_outside_buildings(g, cell, 0.05):
            m.drape("soil", g, 0.16, 4, "#8a6f52")

    m.cover("c15_13")


def place(cell):
    """Benches and shrubs of this cell that are not in the map data."""
    fz = ground(1341.7, 1198.0)
    for (bx, by) in ((1337.0, 1200.0), (1346.0, 1194.0)):        # benches facing the fountain
        rot = math.degrees(math.atan2(1198.0 - by, 1341.7 - bx))
        yield "furniture/bench", bx, by, fz + 0.135, rot, 0.95
    # shrubs in the school beds and the square beds
    r = rng("c15_13", "shrubs")
    for (fx, fy) in ((1258.5, 1057.5), (1249.8, 1060.9), (1336.5, 1200.5), (1346.5, 1193.5)):
        for i in range(3):
            x = fx + r.uniform(-.7, .7); y = fy + r.uniform(-.7, .7)
            yield "trees/" + r.choice(["shrub", "shrub_b"]), x, y, ground(x, y) + 0.1, r.uniform(0, 360), 0.8 + 0.5 * r.random()