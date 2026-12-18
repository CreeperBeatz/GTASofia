"""c-6_01: the school pair on the north-west edge and the industrial sheds south.

What the generic modules leave empty here: paved paths from the pavement to the
doors of the two school buildings, a bench, bins and a bike rack by the main
school gate, a football goal in the school yard between the two buildings, a
football-free landing and seats for the panel flat at 218-style rows, worn
gravel gate aprons with a parked van at the workshops, and a clothes line and
flower bed by the little house on the south-west lane.
"""
import math
import numpy as np
import shapely
from shapely.affinity import rotate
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

    def to_pavement(self, x, y, reach=50.0):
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


def _way(m, G, x, y, reach=50.0, w=1.5, mat="gravel"):
    """A worn path from a door to the nearest pavement, if it does not cross anything."""
    end = G.to_pavement(x, y, reach)
    if not end: return
    mx, my = (x + end[0]) / 2 + 0.8, (y + end[1]) / 2 - 0.6      # slight bend, not a ruler line
    _path(m, G, [(x, y), (mx, my), end], w, mat)


def _padg(m, G, g, mat, lift=0.02, step=2.0):
    if not G.free_poly(g): return
    dz = _DZ.get(_cls(G.sf, g.centroid.x, g.centroid.y) or "", 0.0) + lift
    m.drape(mat, g, dz=dz, step=step)


def _apron(cx, cy, L, W, ang=0.0):
    g = SBox(cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2)
    return rotate(g, ang, origin=(cx, cy))


def _goal(m, G, cx, cy, w=7.3, h=2.44, d=1.8):
    """Football goal: white posts, crossbar, two back legs; stands on the yard grass."""
    if not G.free(cx, cy) or not G.free(cx, cy + d): return
    z0 = float(ground(cx, cy)) + 0.05
    for sx in (-w / 2, w / 2):
        m.tube("metal", [(cx + sx, cy, z0), (cx + sx, cy, z0 + h)], 0.05, 6, color="#e8e8e4")
        m.tube("metal", [(cx + sx, cy, z0 + h), (cx + sx, cy + d, z0)], 0.04, 5, color="#e8e8e4")
    m.tube("metal", [(cx - w / 2, cy, z0 + h), (cx + w / 2, cy, z0 + h)], 0.05, 6, color="#e8e8e4")
    m.tube("metal", [(cx - w / 2, cy + d, z0 + 0.02), (cx + w / 2, cy + d, z0 + 0.02)], 0.03, 5, color="#e8e8e4")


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
    r = rng(cell, "c601")
    step = 2.0 if lod == 0 else 8.0

    # --- the two school buildings: ways from their doors to the pavement
    _way(m, G, -2906, -1238, reach=30, w=1.8, mat="paving")     # main school, north-west door
    _way(m, G, -2931, -1263, reach=30, w=1.6, mat="gravel")     # main school, south-west end
    _way(m, G, -2853, -1241, reach=55, w=1.6, mat="gravel")     # second school, north-west door
    _way(m, G, -2977.5, -1242.9, reach=30, w=1.5, mat="gravel")  # the flat at the west end

    if lod: return                                              # lod 1: paths only

    # --- football goal in the yard between the two schools
    _goal(m, G, -2874, -1252)

    # --- clothes line and flower bed by the little house on the south-west lane
    _clothes(m, G, (-2994.5, -1381), (-2991, -1375), r)
    _bed(m, G, -2993.5, -1371.5, 2.0, 1.0, r)
    _padg(m, G, _apron(-2991, -1377, 2.2, 2.6), "paving")       # its door landing

    # --- workshop gate aprons (gravel) on the yard side of the sheds
    _padg(m, G, _apron(-2937, -1281.5, 7.0, 5.0), "gravel")     # Bross Holding
    _padg(m, G, _apron(-2860, -1342.5, 7.0, 5.0), "gravel")     # shed north of the lane
    _padg(m, G, _apron(-2899.5, -1384, 5.0, 6.0), "gravel")     # big shed, west gate
    _padg(m, G, _apron(-2975, -1291.5, 8.0, 5.0), "gravel")     # Bulgargeomin


# ------------------------------------------------------------------ props
def place(cell):
    G = _Guard(cell)
    sf = G.sf

    spots = [                                                   # prop, x, y, rot(deg, +x = where it looks)
        ("furniture/bench", -2916.5, -1224.5, -55),             # main school gate, looking at the door
        ("furniture/bench", -2919.5, -1227.5, -55),
        ("furniture/bin_steel", -2913.5, -1227.0, 0),
        ("furniture/bike_rack", -2908.5, -1236.0, 35),
        ("furniture/bench", -2941.0, -1225.0, -56),             # panel flat, along the street
        ("furniture/bike_rack", -2934.0, -1230.5, 34),
        ("furniture/info_board", -2944.5, -1222.5, -56),
        ("vehicles/ducato", -2937.5, -1281.5, 90),              # at the Bross gate
        ("vehicles/punto", -2859.0, -1343.0, 100),              # at the shed gate
    ]
    for name, x, y, rot in spots:
        if not G.free(x, y): continue
        yield name, x, y, _z(sf, x, y), rot, 1.0