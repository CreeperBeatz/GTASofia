"""c-4_43: the workshop edge of Obelya - single-storey sheds for metalwork and storage along the
service road w437284426, a garage co-op north of it, and a row of old houses on the east edge.
What the generic modules leave empty: the worn dirt tracks the workshops' carts take around the
south and east of the yard, the gravel court in front of the garages, drives to the houses,
front-yard fences and a waste container by the sheds."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box

BX = None  # cell bounds, set in build()

# ---------------------------------------------------------------- helpers (copied, cells are standalone)
def _strip(pts, w):
    """A worn strip along a line: w metres wide, square ends."""
    return LineString(pts).buffer(w / 2.0, cap_style=2, join_style=1)


def _in_cell(g, pad=0.0):
    x0, y0, x1, y1 = BX
    return g.intersection(sbox(x0 - pad, y0 - pad, x1 + pad, y1 + pad))


_BLD = None


def _clear(g):
    """Clip a ground drape so worn tracks never draw inside a shed."""
    global _BLD
    if _BLD is None:
        x0, y0, x1, y1 = BX
        _BLD = shapely.union_all([b.poly() for b in D.buildings
                                  if b.poly().intersects(sbox(x0 - 5, y0 - 5, x1 + 5, y1 + 5))])
    return g.difference(_BLD.buffer(.2))


def _post(m, x, y, h, w=.09, color="#8a7a5e", mat="wood"):
    g = ground(x, y)
    z0 = g - .15
    r = [(x - w / 2, y - w / 2), (x + w / 2, y - w / 2), (x + w / 2, y + w / 2), (x - w / 2, y + w / 2)]
    m.prism(mat, r, z0, g + h, color=color)


def _fence_run(m, p, q, h=1.15, step=2.6, posts=True):
    """Low wire fence: wooden posts, two steel wires. p, q = 2D points."""
    L = math.dist(p, q)
    if L < 1.0:
        return
    n = max(2, int(round(L / step)) + 1)
    zs = []
    for i in range(n):
        t = i / (n - 1)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if posts:
            _post(m, x, y, h)
        zs.append(ground(x, y))
    for hv in (.45, .58):
        pts = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + hv * h / 1.15) for t, z in ((i / (n - 1), zz) for i, zz in enumerate(zs))]
        m.tube("metal_dark", pts, .012, 4, "#6f7276")


def _clothes_line(m, p, q):
    """Two posts and a sagging wire between them."""
    L = math.dist(p, q)
    if L < 3 or L > 14:
        return
    for t in (0.0, 1.0):
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        _post(m, x, y, 1.9, w=.07, color="#9a8a6a")
    pts = []
    for i in range(7):
        t = i / 6.0
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        sag = .22 * math.sin(math.pi * t)
        pts.append((x, y, max(ground(p[0], p[1]), ground(q[0], q[1])) + 1.78 - sag))
    m.tube("metal_dark", pts, .008, 4, "#8b8e92")


def _tyres(m, x, y, n=2):
    """A stack of old car tyres at a yard corner."""
    g = ground(x, y)
    for k in range(n):
        z0 = g + k * .24
        ring = [(x + .31 * math.cos(a), y + .31 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
        m.prism("rubber", ring, z0, z0 + .22, color="#3a3a38")


# ---------------------------------------------------------------- the workshops
def build(cell, m, lod):
    """lod 0 only: worn tracks, courts, fences and small things. lod 1 and up: nothing."""
    global BX, _BLD
    if lod > 0:
        return
    BX = D.cells[cell]["bounds"]
    _BLD = None
    r = rng(cell, "detail")

    # ---- the dirt track around the south and east of the workshop yard:
    # from the end of w690344009 (-2524.5,7088) south of the sheds, up the east side, onto w437284426
    track = [(-2524.5, 7088.0), (-2508.0, 7080.0), (-2496.0, 7076.0), (-2480.0, 7074.0), (-2466.0, 7076.0),
             (-2459.0, 7085.0), (-2457.0, 7098.0), (-2456.0, 7110.0), (-2455.5, 7122.0), (-2455.0, 7128.3)]
    m.drape("gravel", _clear(_in_cell(_strip(track, 4.0))), .09, 4, "#c6b28c")
    # a second rut parallel to the first where the second gate is
    m.drape("gravel", _clear(_in_cell(_strip([(-2496.0, 7077.6), (-2480.0, 7075.6), (-2466.5, 7077.4)], 2.2))), .08, 4, "#bfae8b")

    # ---- garage co-op north of the road: spur + worn court in front of the doors
    m.drape("gravel", _clear(_in_cell(_strip([(-2460.0, 7132.6), (-2460.0, 7141.0)], 4.0))), .09, 4, "#c9b48f")
    m.drape("gravel", _clear(_in_cell(Point(-2460.0, 7137.0).buffer(5.5, resolution=2))), .07, 4, "#c2ae8a")

    # ---- the houses on the east edge: track from the road north past w26672077, and a drive to w26672774
    m.drape("gravel", _clear(_in_cell(_strip([(-2413.0, 7132.3), (-2415.0, 7142.0), (-2416.0, 7152.0),
                                              (-2416.5, 7160.0), (-2417.0, 7166.0)], 3.0))), .09, 4, "#c9b48f")
    m.drape("gravel", _clear(_in_cell(_strip([(-2413.0, 7132.3), (-2411.5, 7127.0), (-2410.5, 7124.9)], 3.0))), .09, 4, "#c6b28c")
    # worn court between w26672804 and w26672774 (yards of the two houses)
    m.drape("gravel", _clear(_in_cell(Point(-2412.0, 7108.0).buffer(5.0, resolution=2))), .07, 4, "#c2ae8a")

    # ---- short spurs: w26672253 off w437284426, the two sheds by the east edge, w26665763 in the field
    m.drape("gravel", _clear(_in_cell(_strip([(-2592.9, 7124.6), (-2592.9, 7119.6)], 3.5))), .09, 4, "#c9b48f")
    m.drape("gravel", _clear(_in_cell(Point(-2407.0, 7073.5).buffer(4.5, resolution=2))), .07, 4, "#c2ae8a")
    m.drape("gravel", _clear(_in_cell(Point(-2574.0, 7041.0).buffer(4.0, resolution=2))), .07, 4, "#c2ae8a")

    # ---- front-yard fences where none is mapped
    fences = [
        ((-2483.0, 7126.3), (-2466.0, 7126.3)),     # workshop row front, along the street
        ((-2419.0, 7150.0), (-2419.0, 7165.5)),     # house track, west side
    ]
    for run in fences:
        for i in range(len(run) - 1):
            _fence_run(m, run[i], run[i + 1])

    # ---- a clothes line and tyre planters in the house row
    _clothes_line(m, (-2421.5, 7163.0), (-2427.0, 7161.0))
    _tyres(m, -2418.5, 7157.5)
    _tyres(m, -2410.8, 7127.6)


def place(cell):
    """Props: a waste container by the workshop row, steel bins at the yards, benches by the
    trees on the street, fruit trees in the house gardens. z from ground(); pavement gets +0.13."""
    sf = surfaces(cell)
    pav = [sf[k] for k in ("pavement", "path_paved") if k in sf and not sf[k].is_empty]
    pav = shapely.union_all(pav) if pav else None

    def z_of(x, y):
        z = float(ground(x, y))
        if pav is not None and pav.contains(Point(x, y)):
            z += .13
        return z

    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    nb = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    near_b = [b for b in D.buildings if b.poly().intersects(nb)]

    def free(x, y, near=0.0):
        if R_in_lane(x, y):
            return False
        for b in near_b:
            if b.poly().buffer(near).contains(Point(x, y)):
                return False
        return True

    out = []
    # benches: under big trees where the street bends, facing the sheds
    trees = [t for t in D.points.get("tree", []) if t["cell"] == cell]
    for (bx, by, rot) in ((-2440.0, 7132.0, 270), (-2418.0, 7160.0, 180)):
        near = sorted(trees, key=lambda t: (t["x"] - bx) ** 2 + (t["y"] - by) ** 2)[:1]
        if not near:
            continue
        tx, ty = near[0]["x"], near[0]["y"]
        a = math.radians(rot)
        x, y = tx + 1.7 * math.cos(a), ty + 1.7 * math.sin(a)
        if free(x, y, .5):
            out.append(("furniture/bench", x, y, z_of(x, y), rot, 1.0))
    # waste container by the workshop row + steel bins at the yards
    for (x, y, rot) in ((-2473.5, 7126.0, 90), (-2458.0, 7139.0, 0)):
        if free(x, y, .5):
            out.append(("furniture/container", x, y, z_of(x, y), rot, 1.0))
    for (x, y) in ((-2486.5, 7102.5), (-2462.0, 7126.0), (-2414.5, 7127.5)):
        if free(x, y, .5):
            out.append(("furniture/bin_steel", x, y, z_of(x, y), r_rot(x, y), 1.0))
    # fruit trees in the house gardens
    for (x, y, s) in ((-2419.5, 7162.0, .5), (-2422.0, 7152.0, .52), (-2410.0, 7110.5, .48),
                      (-2414.0, 7168.5, .5), (-2430.0, 7164.0, .52), (-2405.5, 7127.0, .5)):
        if free(x, y, 1.0):
            out.append(("trees/fruit", x, y, float(ground(x, y)), r_rot(x, y), s))
    return out


def r_rot(x, y):
    return (int(x * 7 + y * 13) % 360)


def R_in_lane(x, y):
    from ks import roads as R
    return R.in_lane(x, y)