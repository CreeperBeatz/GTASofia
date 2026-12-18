"""c-7_00: Knyazhevo working street around ДЕП-МУР and the Дамяница crossing.

What the generic modules leave empty here: the ДЕП-МУР hall with its shops and
Minimart on the north face - paved landings outside the staircase door and the
shop corner - the dormitory's way from its door to the pavement, worn gravel
paths from the pavement to the house doors in the tight knot of family houses
north-west of the cross, clothes lines and flower beds in the gaps, and gravel
gate aprons with a parked van at the two industrial sheds.
"""
import math
import numpy as np
import shapely
from shapely.affinity import rotate, scale as sscale
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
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
    """Skips anything that would stand in a traffic lane, in water or inside a building."""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
        self.water = self.sf.get("water")

    def free(self, x, y, margin=0.35):
        if R.in_lane(x, y, margin): return False
        pt = Point(x, y)
        if self.water is not None and shapely.covers(self.water, pt): return False
        return not any(shapely.covers(b, pt) for b in self.blds)

    def free_strip(self, pts, w):
        g = _strip(pts, w / 2 + 0.15)
        if any(g.intersects(b) for b in self.blds): return False
        if self.water is not None and g.intersects(self.water): return False
        c = self.sf.get("carriageway")
        return c is None or not g.intersects(c)

    def free_poly(self, g):
        if self.water is not None and g.intersects(self.water): return False
        c = self.sf.get("carriageway")
        if c is not None and g.intersects(c): return False
        pts = list(g.exterior.coords)
        if not all(self.free(p[0], p[1], 0.1) for p in pts[::2]): return False
        return not any(g.intersects(b) for b in self.blds)

    def to_pavement(self, x, y, reach=40.0):
        """Nearest pavement point that a straight path can actually reach."""
        best = None
        car = self.sf.get("carriageway")
        for k, g0 in self.sf.items():
            if g0 is None or k in _BLOCK or "pavement" not in k and "path" not in k:
                continue
            for g in (g0.geoms if g0.geom_type == "MultiPolygon" else [g0]):
                if not g.intersects(Point(x, y).buffer(reach)): continue
                q = g.exterior.interpolate(g.exterior.project(Point(x, y)))
                d = Point(x, y).distance(q)
                if d < 1.2 or d > reach: continue
                seg = LineString([(x, y), (q.x, q.y)])
                if any(seg.intersects(b) for b in self.blds): continue
                if car is not None and seg.intersects(car): continue
                if self.water is not None and seg.intersects(self.water): continue
                if best is None or d < best[0]:
                    best = (d, (q.x, q.y))
        return best[1] if best else None


def _path(m, G, pts, w, mat, lift=0.02, step=2.0):
    if not G.free_strip(pts, w): return
    g = _strip(pts, w)
    dzs = [_DZ.get(_cls(G.sf, x, y) or "", 0.0) for x, y in (pts[0], pts[len(pts) // 2], pts[-1])]
    m.drape(mat, g, dz=max(dzs) + lift, step=step)


def _padg(m, G, g, mat, lift=0.02, step=2.0):
    """Paved landing from an arbitrary (already placed) polygon."""
    if not G.free_poly(g): return
    dz = _DZ.get(_cls(G.sf, g.centroid.x, g.centroid.y) or "", 0.0) + lift
    m.drape(mat, g, dz=dz, step=step)


def _apron(cx, cy, L, W, ang):
    """A rectangle rotated around (cx, cy); returns the shapely polygon."""
    g = SBox(cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2)
    return rotate(g, ang, origin=(cx, cy))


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
    """Raised flower / vegetable bed: wooden frame, soil and a few blooms inside."""
    if not G.free(x, y): return
    z = ground(x, y)
    m.box("wood", (x, y, z + 0.13), (w, d, 0.26), rot=r.uniform(-6, 6), color=r.choice(["#6b4a33", "#86643f", "#7a5a3d"]))
    m.drape("soil", SBox(x - w / 2 + 0.08, y - d / 2 + 0.08, x + w / 2 - 0.08, y + d / 2 - 0.08), dz=0.28, step=1.0)
    for _ in range(r.randint(5, 9)):
        fx = x + r.uniform(-w / 2 + 0.2, w / 2 - 0.2)
        fy = y + r.uniform(-d / 2 + 0.15, d / 2 - 0.15)
        m.box("leaf", (fx, fy, z + 0.42), (0.16, 0.16, 0.22), color=r.choice(["#7a8f5a", "#8a9f66", "#a85f4a", "#b8a04a"]))


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    G = _Guard(cell)
    r = rng(cell, "c700")
    step = 2.0 if lod == 0 else 8.0

    # --- ДЕП-МУР: staircase door and the Minimart corner on the north face,
    #     paved landings on the pavement side, bench and bin for the queue
    ang9 = math.degrees(math.atan2(0.862, 0.507))          # north facade normal
    _padg(m, G, _apron(-3023.6, -1404.6, 5.0, 2.6, ang9 - 90), "paving")
    ang8 = math.degrees(math.atan2(0.79, -0.61))           # south-east corner facade
    _padg(m, G, _apron(-3015.6, -1412.6, 3.4, 2.4, ang8 - 90), "paving")

    # --- dormitory: worn path from its door to the pavement by the pond
    end = G.to_pavement(-3032, -1588)
    if end:
        _path(m, G, [(-3031, -1588), ((-3031 + end[0]) / 2, (-1588 + end[1]) / 2), end], 1.8, "gravel", step=step)

    # --- the house knot: gravel paths from pavement to every door side we can see
    doors = [(-3186.5, -1582.0), (-3177, -1573.0), (-3138.5, -1579.0), (-3199.5, -1517.0),
             (-3172.5, -1507.0), (-3156, -1488.0), (-3106, -1493.0), (-3051.5, -1518.0),
             (-3110, -1574.0)]
    for hx, hy in doors:
        end = G.to_pavement(hx, hy, reach=45.0)
        if not end: continue
        mx, my = (hx + end[0]) / 2, (hy + end[1]) / 2
        _path(m, G, [(hx, hy), (mx, my), end], 1.5, "gravel", step=step)

    if lod: return                                            # lod 1: paths only

    # --- clothes lines in the gaps of the house knot
    for a, b in [((-3163, -1560), (-3155, -1557)), ((-3172, -1541), (-3163, -1543)),
                 ((-3186, -1502), (-3178, -1500))]:
        _clothes(m, G, a, b, r)
    # --- flower beds in front of two houses and by the dorm door
    for x, y, w, d in [(-3181, -1582, 2.2, 1.0), (-3172, -1570, 2.0, 1.0), (-3033.5, -1585, 2.0, 1.0)]:
        _bed(m, G, x, y, w, d, r)

    # --- industrial sheds: gravel gate aprons on the yard side
    _padg(m, G, _apron(-3069, -1432, 5.0, 7.0, 12), "gravel")     # Smart Organic east gate
    _padg(m, G, _apron(-3095, -1531, 5.0, 6.0, 0), "gravel")      # garage row west gate


# ------------------------------------------------------------------ props
def place(cell):
    G = _Guard(cell)
    sf = G.sf

    spots = [                                                   # prop, x, y, rot(deg, +x = where it looks)
        ("furniture/bench", -3020.5, -1408.5, 55),              # ДЕП-МУР entrance, toward the road
        ("furniture/bin_steel", -3026.5, -1406.0, 0),
        ("furniture/info_board", -3018.5, -1410.0, 55),
        ("furniture/bench", -3034.0, -1586.0, 180),             # dormitory, looking at the door
        ("furniture/bike_rack", -3032.0, -1590.5, 20),
        ("furniture/bin_steel", -3108.0, -1583.5, 0),           # by the second waste point
        ("vehicles/ducato", -3068.0, -1432.0, 95),              # parked at the Smart Organic gate
        ("vehicles/punto", -3095.0, -1530.5, 80),               # at the garage gate
    ]
    for name, x, y, rot in spots:
        if not G.free(x, y): continue
        yield name, x, y, _z(sf, x, y), rot, 1.0