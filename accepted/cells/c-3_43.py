"""c-3_43: the old mahala of Obelya - village houses, garages and sheds on a gravel lane.
What the generic modules leave empty: the worn footpaths and driveways people actually take
between house and lane, front-yard fences (only 5 fences are mapped), clothes lines,
tyre planters, a couple of benches under the trees and fruit trees in the gardens."""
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
    """Clip a ground drape so worn paths never draw inside a house."""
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


def _fence_run(m, p, q, h=1.05, step=2.6, posts=True):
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
    for k, hv in ((.45, .42), (.85, .58)):
        pts = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + hv * h / 1.05) for t, z in ((i / (n - 1), zz) for i, zz in enumerate(zs))]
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
    """A stack of old car tyres at a garden corner."""
    g = ground(x, y)
    for k in range(n):
        z0 = g + k * .24
        ring = [(x + .31 * math.cos(a), y + .31 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
        m.prism("rubber", ring, z0, z0 + .22, color="#3a3a38")


def _bed(m, cx, cy, w, h):
    """A small fenced vegetable bed: dark soil, low edge."""
    g = ground(cx, cy)
    ring = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    m.polygon("soil", ring, g + .1, color="#7d6a4e")
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        m.tube("wood", [(p[0], p[1], g + .12), (q[0], q[1], g + .12)], .05, 4, "#8a7a5e")


# ---------------------------------------------------------------- the village
def build(cell, m, lod):
    """lod 0 only: paths, fences and small things. lod 1 and up: nothing (far away the grass reads fine)."""
    global BX, _BLD
    if lod > 0:
        return
    BX = D.cells[cell]["bounds"]
    _BLD = None
    r = rng(cell, "detail")

    # ---- the village lane (service road) and the two main streets: worn gravel verges where carts turn
    lane = [(-2354.0, 7142.6), (-2353.1, 7136.4), (-2350.9, 7127.6), (-2348.7, 7121.9), (-2347.3, 7116.2),
            (-2347.5, 7113.4), (-2347.1, 7109.6), (-2346.0, 7106.3), (-2336.8, 7087.1), (-2315.4, 7054.7),
            (-2297.4, 7028.2), (-2290.9, 7016.8), (-2280.4, 6995.2), (-2277.0, 6984.9)]
    # footpaths from the lane to the houses on its west side (gate -> house door)
    west = [
        ((-2350.0, 7127.0), (-2362.0, 7126.0), (-2376.0, 7124.0)),      # to w26649941 / w26649992
        ((-2348.5, 7121.0), (-2360.0, 7118.0), (-2374.0, 7112.0)),      # to w26672521
        ((-2347.0, 7110.0), (-2358.0, 7106.0), (-2368.0, 7103.0)),      # to w26672448
        ((-2344.0, 7096.0), (-2358.0, 7092.0), (-2370.0, 7086.0)),      # to the shed row w26672006/w26672847
        ((-2338.0, 7086.0), (-2352.0, 7082.0), (-2366.0, 7080.0)),      # to w26672917
        ((-2352.5, 7137.0), (-2368.0, 7140.0), (-2382.0, 7138.0)),      # to w26673111 (1941)
        ((-2351.0, 7160.0), (-2362.0, 7164.0), (-2372.0, 7166.0)),      # to w26669386 / w26670585
    ]
    for line in west:
        m.drape("gravel", _clear(_in_cell(_strip(line, 1.6))), .09, 4, "#c9b48f")
    # east side of the lane: garages and the 2fl house
    east = [
        ((-2322.0, 7052.0), (-2316.0, 7048.0)),                          # garage row w26671275/573/488
        ((-2330.0, 7070.0), (-2334.0, 7072.0)),                          # w26670690 garages
        ((-2341.0, 7066.0), (-2341.0, 7068.0)),                          # w26670595
        ((-2317.0, 7034.0), (-2311.0, 7033.0)),                          # w26650205 / w26670988
        ((-2320.0, 7020.0), (-2315.0, 7020.0)),                          # m1768527019
    ]
    for line in east:
        m.drape("gravel", _clear(_in_cell(_strip(line, 2.2))), .09, 4, "#c9b48f")

    # ---- the "3-та" row on Mara Mihaylova: short drives from the street to each house
    mara = [(-2261.4, 7156.9), (-2220.0, 7105.0), (-2180.0, 7055.0), (-2144.3, 7012.8)]
    row = [
        ((-2223.0, 7128.0), (-2223.0, 7124.0)),                          # w546199533 garage
        ((-2231.0, 7141.0), (-2229.0, 7144.0)),                          # w546199609
        ((-2244.0, 7152.0), (-2256.0, 7172.0)),                          # w544887574
        ((-2226.0, 7137.0), (-2220.0, 7141.0)),                          # w546199642
        ((-2210.0, 7117.0), (-2208.0, 7114.0)),                          # w546199651 (1965)
    ]
    for line in row:
        m.drape("gravel", _clear(_in_cell(_strip(line, 2.4))), .09, 4, "#c6b28c")

    # ---- yard of the garage co-op at the lane bend: worn gravel court
    court = Point(-2317.5, 7049.0).buffer(9.0, resolution=2)
    m.drape("gravel", _clear(_in_cell(court)), .07, 4, "#c2ae8a")

    # ---- front-yard fences: only where no fence is mapped. Posts + two wires, garden side of the lane.
    fences = [
        ((-2354.8, 7123.0), (-2354.8, 7131.5)),                          # w26649992 garden, lane side
        ((-2360.5, 7103.0), (-2360.5, 7114.5)),                          # w26672448 front, shed row side
        ((-2401.0, 7132.5), (-2394.0, 7132.5)),                          # w26673111 (1941) front
        ((-2378.0, 7160.8), (-2369.0, 7160.8)),                          # w26669386 front
    ]
    for run in fences:
        for i in range(len(run) - 1):
            _fence_run(m, run[i], run[i + 1])

    # ---- clothes lines and tyre planters in two gardens
    _clothes_line(m, (-2357.5, 7135.5), (-2365.0, 7137.5))
    _clothes_line(m, (-2353.0, 7084.0), (-2359.5, 7086.5))
    _tyres(m, -2362.0, 7110.0)
    _tyres(m, -2358.5, 7085.5)
    # little vegetable beds behind two houses
    _bed(m, -2371.0, 7128.5, 3.0, 5.0)
    _bed(m, -2354.0, 7077.5, 2.4, 3.6)


def place(cell):
    """Props: benches under the trees by the lane, a waste container at the garage co-op,
    fruit trees and bins in the gardens. z from ground(); pavement gets +0.13."""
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
    # benches: under big trees where the lane bends, facing the street
    trees = [t for t in D.points.get("tree", []) if t["cell"] == cell]
    for (bx, by, rot) in ((-2352.0, 7135.5, 118), (-2262.0, 7160.0, 300)):
        # nearest tree within 12 m -> bench 1.6 m to its side
        near = sorted(trees, key=lambda t: (t["x"] - bx) ** 2 + (t["y"] - by) ** 2)[:1]
        tx = near[0]["x"] if near else bx
        ty = near[0]["y"] if near else by
        a = math.radians(rot)
        x, y = tx + 1.7 * math.cos(a), ty + 1.7 * math.sin(a)
        if free(x, y, .5):
            out.append(("furniture/bench", x, y, z_of(x, y), rot, 1.0))
    # waste container + steel bins by the garage co-op and the sheds
    for (x, y, rot) in ((-2324.5, 7054.0, 20), (-2375.5, 7097.0, 100)):
        if free(x, y, .5):
            out.append(("furniture/container", x, y, z_of(x, y), rot, 1.0))
    for (x, y) in ((-2354.5, 7124.5), (-2350.0, 7103.0), (-2231.0, 7131.0)):
        if free(x, y, .5):
            out.append(("furniture/bin_steel", x, y, z_of(x, y), r_rot(x, y), 1.0))
    # fruit trees in the gardens (small, 2.5-3 m)
    for (x, y, s) in ((-2366.0, 7131.0, .52), (-2359.0, 7082.0, .48), (-2372.5, 7106.0, .55),
                      (-2246.0, 7152.0, .5), (-2232.0, 7136.0, .55), (-2216.0, 7146.0, .5)):
        if free(x, y, 1.0):
            out.append(("trees/fruit", x, y, float(ground(x, y)), r_rot(x, y), s))
    return out


def r_rot(x, y):
    return (int(x * 7 + y * 13) % 360)


def R_in_lane(x, y):
    from ks import roads as R
    return R.in_lane(x, y)