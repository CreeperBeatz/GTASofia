"""c-6_00: the block between бул. Цар Борис III and Войводина могила / Планинец.

What the generic modules leave empty here: the college (Адам Смит) entrance from the
pavement, the café terrace of the restaurant at 218 on its east side, the zebra
landing where people cross Войводина могила to reach Войводина могила 51/53А, worn
gravel paths from the pavement to every house door on Планинец, clothes lines and
raised vegetable beds in the house yards, a low wire fence in one yard.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

# ------------------------------------------------------------------ helpers (standalone)
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "bare": 0.06,
       "industrial": 0.06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)


def _strip(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=1, join_style=1)


class _Guard:
    """Skips anything that would stand in a traffic lane or inside a building."""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def free(self, x, y, margin=0.35):
        if R.in_lane(x, y, margin): return False
        pt = Point(x, y)
        return not any(shapely.covers(b, pt) for b in self.blds)

    def free_strip(self, pts, w):
        g = _strip(pts, w / 2 + 0.15)
        pt = g.representative_point()
        if not self.free(pt.x, pt.y): return False
        c = self.sf.get("carriageway")
        return c is None or not g.intersects(c)

    def free_box(self, x0, y0, x1, y1):
        g = SBox(x0, y0, x1, y1)
        c = self.sf.get("carriageway")
        if c is not None and g.intersects(c): return False
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        return all(self.free(x, y, 0.1) for x, y in
                   [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (cx, cy)])


def _path(m, G, pts, w, mat, lift=0.02, step=2.0):
    if not G.free_strip(pts, w): return
    g = _strip(pts, w)
    dzs = [_DZ.get(_cls(G.sf, x, y) or "", 0.0) for x, y in (pts[0], pts[len(pts) // 2], pts[-1])]
    m.drape(mat, g, dz=max(dzs) + lift, step=step)


def _pad(m, G, x0, y0, x1, y1, mat, lift=0.02, step=2.0):
    if not G.free_box(x0, y0, x1, y1): return
    m.drape(mat, SBox(x0, y0, x1, y1), dz=_DZ.get(_cls(G.sf, (x0 + x1) / 2, (y0 + y1) / 2) or "", 0.0) + lift, step=step)


def _fence(m, G, pts, h, r):
    """Low garden fence: concrete posts + two steel rails (stepped, follows ground)."""
    ls = LineString(pts)
    n = max(2, int(ls.length / 2.2))
    P = np.array([(ls.interpolate(ls.length * k / n).x, ls.interpolate(ls.length * k / n).y) for k in range(n + 1)])
    if not all(G.free(p[0], p[1]) for p in P): return
    z = ground(P[:, 0], P[:, 1])
    for i in range(n + 1):
        m.box("concrete", (P[i][0], P[i][1], z[i] + h / 2 - 0.05), (0.09, 0.09, h + 0.1), rot=r.uniform(0, 90), color="#b2aea5")
    for k in range(n):
        a, b = P[k], P[k + 1]
        L = math.dist(a, b)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for vh in (h - 0.06, h * 0.55):
            m.box("metal", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (z[k] + z[k + 1]) / 2 + vh), (L, 0.035, 0.05), rot=ang, color="#7d8388")


def _clothes(m, G, a, b, r):
    if not (G.free(*a) and G.free(*b)): return
    za, zb = ground(*a), ground(*b)
    for (x, y, z) in ((a[0], a[1], za), (b[0], b[1], zb)):
        m.tube("metal_dark", [(x, y, z - 0.05), (x, y, z + 2.1)], 0.025, 5, color="#666c72")
    m.tube("metal", [(a[0], a[1], za + 2.05), (b[0], b[1], zb + 2.05)], 0.008, 4, color="#8a8f92")
    n = r.randint(2, 4)
    cols = ["#b9c2c8", "#c8b7a4", "#8fa3b8", "#d6d0c1", "#a4563c", "#7f8f7a"]
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for i in range(n):
        t = (i + 1) / (n + 1)
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 2.0
        m.box("fabric", (x, y, z - r.uniform(0.35, 0.55)), (r.uniform(0.5, 0.85), 0.03, r.uniform(0.7, 1.1)), rot=ang + r.uniform(-6, 6), color=r.choice(cols))


def _bed(m, G, x, y, w, d, r):
    """Raised vegetable bed: wooden frame, soil inside."""
    if not G.free(x, y): return
    z = ground(x, y)
    m.box("wood", (x, y, z + 0.13), (w, d, 0.26), rot=r.uniform(-6, 6), color=r.choice(["#6b4a33", "#86643f", "#7a5a3d"]))
    m.drape("soil", SBox(x - w / 2 + 0.08, y - d / 2 + 0.08, x + w / 2 - 0.08, y + d / 2 - 0.08), dz=0.28, step=1.0)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    G = _Guard(cell)
    r = rng(cell, "c600")
    step = 2.0 if lod == 0 else 8.0

    # college (Колеж по мениджмънт "Адам Смит") entrance: paved landing in the north
    # court and a short path out to the grass by the pavement
    _pad(m, G, -2924, -1554.5, -2918, -1549.5, "paving")
    _path(m, G, [(-2921, -1554), (-2918, -1560), (-2916, -1563)], 2.2, "paving", step=step)
    # café terrace of the restaurant at бул. Цар Борис III 218, on its east yard side
    _pad(m, G, -2858, -1598, -2850, -1589, "paving")
    # zebra landing at Войводина могила, paths to 53А and to 51
    if lod == 0:
        m.drape("paving", Point(-2842.5, -1498).buffer(1.5, resolution=8), dz=0.15, step=step) if G.free(-2842.5, -1498) else None
    _path(m, G, [(-2844, -1499), (-2846, -1502)], 2.0, "paving", step=step)
    _path(m, G, [(-2841, -1498), (-2836, -1497), (-2831, -1496)], 2.0, "paving", step=step)
    # worn gravel paths from the pavement / yard edge to every house door on Планинец
    for hx0, hy0, hx1, hy1 in [(-2882, -1553.6, -2875.5, -1553), (-2883.5, -1542, -2879, -1542),
                               (-2884, -1527, -2877, -1527), (-2884, -1521, -2869, -1517),
                               (-2878, -1572, -2865, -1572)]:
        _path(m, G, [(hx0, hy0), (hx1, hy1)], 1.6, "gravel", step=step)
    # yard of the two offices between Планинец and the college
    _path(m, G, [(-2940, -1548), (-2925, -1547)], 1.8, "gravel", step=step)

    if lod: return                                            # lod 1: paths only

    # clothes lines and raised beds in the house yards (never in a lane)
    for a, b in [((-2880, -1552), (-2876.5, -1551.5)), ((-2874, -1534), (-2867, -1534)),
                 ((-2872, -1566), (-2866, -1565))]:
        _clothes(m, G, a, b, r)
    for x, y, w, d in [(-2880, -1560, 2.6, 1.1), (-2858, -1545, 2.2, 1.1), (-2870, -1560, 2.2, 1.0)]:
        _bed(m, G, x, y, w, d, r)
    # low wire fence along one yard edge
    _fence(m, G, [(-2879, -1558), (-2879, -1549)], 1.0, r)


# ------------------------------------------------------------------ props
def place(cell):
    G = _Guard(cell)
    sf = G.sf

    spots = [                                                   # prop, x, y, rot(deg, +x = where the sitter looks)
        ("furniture/bench", -2913, -1561, 250),                 # college entrance, looking at the door
        ("furniture/bench_iron", -2840, -1500, 350),            # zebra landing, along the street
        ("furniture/bench", -2856, -1596, 300),                 # café terrace, toward the restaurant
        ("furniture/bin_steel", -2911, -1560, 0),
        ("furniture/bin_steel", -2843, -1502, 0),
        ("furniture/bike_rack", -2916, -1562, 20),
        ("furniture/picnic_table", -2855, -1593, 15),
        ("furniture/picnic_table", -2853, -1590, -20),
    ]
    for name, x, y, rot in spots:
        if not G.free(x, y): continue
        yield name, x, y, _z(sf, x, y), rot, 1.0