"""c40_12: church of света Троица, the sports hall and the park edge. What the generic modules
leave empty: flower beds with a brick kerb along the church walk, worn shortcuts the feet have
already cut beside the paved path, a spur and bollard row at the hall door, bins and benches."""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BOX = None
S = {}
LANE = None

FLOWER_COLS = ("#9c5250", "#b09c55", "#cfc9bb", "#9e6473", "#77688f")   # geranium, marigold, white, petunia, sage
BUSH_COL = "#5f6f45"


def _setup(cell):
    global BOX, S
    if BOX is None:
        BOX = cell_box(cell)
        S = surfaces(cell)
    return S


def _cls(x, y):
    for k, g in S.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _lane():
    """Union of the drivable carriageways (plus a hand-width), so paths stop at the kerb."""
    global LANE
    if LANE is None:
        near = BOX.buffer(30)
        LANE = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                                  for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e9, 1e9)])
    return LANE


def _open(pts, margin=.4):
    for x, y in pts:
        if _cls(x, y) in ("building", "carriageway", None):
            return False
        if R.in_lane(x, y, margin):
            return False
    return True


def _path(m, pts, w, mat, dz, step=2.0, clip=True):
    """Worn / paved strip through pts, kept inside the cell; clipped where it meets a lane."""
    g = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(BOX)
    if g.is_empty or g.area < 1:
        return
    if R.in_lane(pts[0][0], pts[0][1], .2):
        return                      # do not start a trail in the carriageway
    if clip:
        g = g.difference(_lane())
    if g.is_empty or g.area < 1:
        return
    m.drape(mat, g, dz, step)


def _bed(m, x, y, L, Wd, rot, seed):
    """Flower bed: soil dish, low brick kerb, crossed colour cards for flowers."""
    r = rng(seed, "bed")
    a = math.radians(rot)
    u = (math.cos(a), math.sin(a))
    v = (-u[1], u[0])
    cz = float(ground(x, y))
    ring = [(x + u[0] * sx * L / 2 + v[0] * sy * Wd / 2,
             y + u[1] * sx * L / 2 + v[1] * sy * Wd / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if not _open(ring + [(x, y)], .3):
        return
    m.drape("soil", Polygon(ring), .10, 1.0)
    m.drape("grass", Polygon(ring).buffer(-.16), .17, 1.0)     # green carpet over the dish
    # brick kerb: one box per side, sunk 4 cm into the soil dish
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        side = math.dist(p, q)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        zz = float(ground(mx, my))
        m.box("brick", (mx, my, zz + .09), (side + .16, .16, .26), ang, "#8a604e")
    # low bushes first, then flowers on crossed quads
    for k in range(10):
        sx = r.uniform(-1, 1) * (L / 2 - .4)
        sy = r.uniform(-1, 1) * (Wd / 2 - .32)
        fx = x + u[0] * sx + v[0] * sy
        fy = y + u[1] * sx + v[1] * sy
        h = r.uniform(.14, .22)
        w = .13
        for da in (0, 90):
            aa = math.radians(da + r.uniform(-25, 25))
            dx, dy = math.cos(aa) * w, math.sin(aa) * w
            m.quad("flat", [fx - dx, fy - dy, cz + .15], [fx + dx, fy + dy, cz + .15],
                   [fx + dx, fy + dy, cz + h], [fx - dx, fy - dy, cz + h], BUSH_COL)
    for k in range(22):
        sx = r.uniform(-1, 1) * (L / 2 - .35)
        sy = r.uniform(-1, 1) * (Wd / 2 - .3)
        fx = x + u[0] * sx + v[0] * sy
        fy = y + u[1] * sx + v[1] * sy
        h = r.uniform(.22, .34)
        c = r.choice(FLOWER_COLS)
        w = .07
        for da in (0, 90):
            aa = math.radians(da + r.uniform(-20, 20))
            dx, dy = math.cos(aa) * w, math.sin(aa) * w
            m.quad("flat", [fx - dx, fy - dy, cz + .16], [fx + dx, fy + dy, cz + .16],
                   [fx + dx, fy + dy, cz + h], [fx - dx, fy - dy, cz + h], c)


def _build(cell, m, lod):
    _setup(cell)
    if lod != 0:
        return

    # ---- flower beds along the church walk (paved path winds through at x 6204-6238)
    _bed(m, 6210.5, 849.5, 4.6, 1.5, 24, "c40_12_bed1")
    _bed(m, 6229.5, 858.8, 4.2, 1.5, 38, "c40_12_bed2")
    _bed(m, 6233.8, 869.0, 3.6, 1.4, 55, "c40_12_bed3")

    # ---- worn shortcuts beside the paved path (dirt 9 cm above the grass)
    _path(m, [(6225.5, 851.0), (6229.0, 855.0), (6232.0, 860.0), (6233.5, 864.0)], .5, "soil", .09, 2.0)
    # spur from the path to the playground gate
    _path(m, [(6233.0, 871.5), (6230.0, 874.5), (6227.5, 876.5)], .5, "soil", .09, 2.0)
    # and one from the church walk up towards the park benches
    _path(m, [(6214.0, 850.0), (6218.0, 856.0), (6222.0, 862.0)], .45, "soil", .09, 2.0)

    # ---- sports hall: worn line from the parking to the door + paved apron + bollards
    # door = main-edge midpoint of w597064893, (6334.7, 828.6) on the east wall
    _path(m, [(6332.0, 852.0), (6336.0, 842.0), (6335.4, 831.0)], .6, "soil", .09, 2.0)
    apron = sbox(6335.9, 827.2, 6338.6, 830.2)
    if _open([(6337, 828.7)], .3):
        m.drape("paving_slab", apron, .13, 2.0)
    # bollard row: cars stop 1.5 m short of the apron
    for k in range(4):
        bx, by = 6339.6, 824.5 + k * 3.0
        if _open([(bx, by)], .3):
            zz = float(ground(bx, by)) + .06
            m.box("metal", (bx, by, zz + .45), (.09, .09, .9), 0, "#7d8286")
            m.box("metal", (bx, by, zz + .92), (.12, .12, .05), 0, "#9a9fa3")


def place(cell):
    """Benches and bins where the mapped points leave gaps: church walk, hall door, playground."""
    _setup(cell)
    out = []
    r = rng("c40_12", "place")

    def add(name, x, y, rot=None):
        if not _open([(x, y)], .3):
            return
        c = _cls(x, y)
        dz = .13 if c in ("pavement", "path_paved") else (.06 if c in ("grass", "yard", "wood") else .02)
        out.append((name, x, y, float(ground(x, y)) + dz, r.uniform(0, 360) if rot is None else rot, 1.0))

    add("furniture/bench_iron", 6211.8, 847.6, 215)     # on the church walk, facing the church
    add("furniture/bench_iron", 6230.6, 866.8, 305)     # by the third bed, facing the path
    add("furniture/bin_steel", 6216.6, 851.2)           # church walk
    add("furniture/bin_steel", 6228.2, 874.8)           # playground spur
    add("furniture/bin_steel", 6337.6, 832.4)           # hall apron
    add("furniture/bollard", 6331.0, 853.5, 0)          # kerb where the hall trail meets the parking
    return iter(out)


def build(cell, m, lod):
    _build(cell, m, lod)