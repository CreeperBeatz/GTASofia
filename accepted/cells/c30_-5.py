"""c30_-5 — the street Проф. Христо Вакарелски and its courtyards (Dianabad / Student town edge).

A diagonal residential street with a row of 5-6 floor blocks (shops on the ground floor towards the
street), a long row of garages behind the pavement, a small wood above the street and the big L-shaped
dormitory "бл. 36" to the east. Hand-made here: benches and waste points along the street, a fenced
community garden in the pocket south of the street, clothes lines, worn gravel paths, shrubs.
All coordinates verified against surfaces("c30_-5"); everything follows ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- site helpers
_DZ = {"carriageway": 0.0, "parking": 0.0, "tram_bed": 0.0, "pavement": .13, "path_paved": .13,
       "cycleway": .13, "steps": .13, "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "playground": .06, "pitch": .06, "bare": .04, "water": -.6}
_ORDER = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "steps", "grass",
          "yard", "bare", "wood", "flowerbed", "parking", "playground", "pitch", "water")
_FREE = ("yard", "grass", "bare", "pavement", "path_paved", "path_unpaved", "wood")


class Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self.cb = cell_box(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _ORDER:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)

    def free(self, x, y):
        return self.cls(x, y) in _FREE and not R.in_lane(x, y, .3)

    def land(self, g):
        """keep only the part of g that stands on yard / grass / bare ground"""
        out = []
        for k in ("yard", "grass", "bare", "wood"):
            s = self.sf.get(k)
            if s is not None:
                q = g.intersection(s)
                out.extend(shapely.get_parts(q)) if q.geom_type.startswith("Multi") else ([q] if not q.is_empty else [])
        return shapely.unary_union([p for p in out if p.geom_type == "Polygon" and p.area > .5]) if out else None


def _resample(pts, step=2.5):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)


def _fence(m, pts, h=1.15, kind="palissade", color="#79a988", closed=True):
    """Low garden fence following the terrain: steel/wood posts + painted boards or wire."""
    P = _resample(list(pts) + ([pts[0]] if closed else []))
    Z = ground(P[:, 0], P[:, 1])
    wood = kind == "palissade"
    # posts every ~2.5 m
    acc = 0.0
    for i in range(len(P) - 1):
        seg = math.dist(P[i], P[i + 1])
        acc += seg
        if acc < 2.5 and i < len(P) - 2:
            continue
        acc = 0.0
        x, y = P[i]
        m.box("wood", (x, y, Z[i] + (h + .2) / 2), (.09, .09, h + .2), color="#6d5842" if wood else "#7d8388")
    if wood:                                     # painted boards, one double-sided quad every .45 m
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            d = math.dist(a, b)
            if d < 1e-6:
                continue
            n = max(1, int(d / .45))
            for k in range(n):
                t0, t1 = k / n, (k + .72) / n
                x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
                x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
                z0, z1 = ground(x0, y0) + .05, ground(x1, y1) + h
                m.quad("wood", (x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1), color)
                m.quad("wood", (x1, y1, z0), (x0, y0, z0), (x0, y0, z1), (x1, y1, z1), color)
    else:                                        # 3 wires
        for hv in (.35, .72, 1.05):
            zz = Z + hv
            m.tube("metal", np.column_stack([P, zz]), .012, 4, caps=False)


def _clothes(m, a, b, h=2.1):
    """Two steel posts with two sagging wires between them."""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", np.array([[p[0], p[1], z], [p[0], p[1], z + h]]), .035, 6)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for dh in (h - .05, h - .5):
        m.tube("metal", np.array([[a[0], a[1], za + dh], [mid[0], mid[1], za + dh - .12], [b[0], b[1], zb + dh]]), .006, 4, caps=False)


def _worn(m, site, pts, w=1.6, color="#8d8271"):
    """Worn gravel path, drawn only where yard/grass/bare ground is."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(site.cb)
    q = site.land(g)
    if q is not None:
        m.drape("gravel", q, .08, 2.0, color)


# ---------------------------------------------------------------- the places
STREET = LineString([(4207, -2544), (4257, -2489), (4361, -2414)])       # Проф. Христо Вакарелски
BENCHES = [          # along the pavement, facing the street
    (4218, -2537), (4226, -2529), (4254, -2498), (4271, -2472),
    (4307, -2449), (4326, -2445), (4350, -2427),
]
PARK_BENCHES = [(4300, -2565), (4310, -2560), (4350, -2520)]             # at the edge of the wood
BINS = [(4256, -2499), (4272, -2471), (4327, -2444), (4351, -2426), (4293, -2468)]
CONTAINERS = [(4290, -2545, 30), (4294, -2467, 120)]                     # x, y, rot: waste container groups
RACKS = [(4365, -2546), (4312, -2444)]                                   # bike racks: dorm 36, block 10
GARDEN = box(4291, -2474, 4299.5, -2466)                                 # community garden pocket south of the street
CLOTHES = [((4293, -2472), (4297.5, -2468)), ((4289, -2544), (4293, -2541))]


def place(cell):
    S = Site(cell)
    r = rng(cell, "cellprops")
    for x, y in BENCHES:
        if not S.free(x, y):
            continue
        q = nearest_points(Point(x, y), STREET)[1]
        rot = math.degrees(math.atan2(q.y - y, q.x - x)) + r.uniform(-6, 6)
        yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, S.z(x, y), rot, .95 + .1 * r.random()
    for x, y in PARK_BENCHES:
        if S.free(x, y):
            yield "furniture/bench_iron_flat", x, y, S.z(x, y), r.uniform(0, 360), 1.0
    for x, y in BINS:
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), r.uniform(0, 360), 1.0
    for x, y, rot in CONTAINERS:
        if S.free(x, y):
            yield "furniture/container", x, y, S.z(x, y), rot + r.uniform(-4, 4), 1.0
            for k in range(2):
                if r.random() < .6:
                    yield "furniture/trashbag", x + r.uniform(-1.6, 1.6), y + r.uniform(-1.2, 1.2), S.z(x, y), r.uniform(0, 360), .9 + .2 * r.random()
    for x, y in RACKS:
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), r.uniform(0, 180), 1.0
    # shrubs along the garden fence and at the wood edge
    g = GARDEN.intersection(S.sf.get("yard")) if S.sf.get("yard") is not None else None
    if g is not None and not g.is_empty:
        x0, y0, x1, y1 = g.bounds
        for x in np.arange(x0 + 1.2, x1 - 1.0, 1.6):
            for y in (y0 + .7, y1 - .7):
                if S.free(x, y):
                    yield "trees/shrub", x + r.uniform(-.2, .2), y + r.uniform(-.2, .2), S.z(x, y), r.uniform(0, 360), .8 + .4 * r.random()


def build(cell, m, lod):
    if lod > 0:
        return
    S = Site(cell)
    # ---- community garden: palissade fence, soil beds
    g = GARDEN.intersection(S.sf["yard"]) if S.sf.get("yard") is not None else None
    if g is not None and not g.is_empty and g.geom_type == "Polygon":
        ring = list(g.exterior.coords)[:-1]
        _fence(m, ring, 1.05, "palissade", "#7fa98c")
        beds = g.buffer(-1.0)
        if not beds.is_empty:
            m.drape("soil", beds, .1, 1.0, "#6d5a44")
    # ---- clothes lines in the two courtyards
    for a, b in CLOTHES:
        if all(S.free(*p) for p in (a, b)):
            _clothes(m, a, b)
    # ---- worn paths: street -> garden, along the garages, into the wood
    _worn(m, S, [(4295, -2469), (4294, -2472)], 1.4)
    _worn(m, S, [(4300, -2560), (4310, -2558), (4330, -2545)], 1.5)
    _worn(m, S, [(4256, -2499), (4262, -2494)], 1.4)