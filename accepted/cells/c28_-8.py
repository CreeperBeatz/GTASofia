"""c28_-8: Симеоновско шосе 57-74 (slabs, hotel Брод), Iran embassy + two unnamed
embassy offices, school "Светлина", old villas on Димитър Шишманов.

build: compound walls round the Iran embassy and the office at №59, three flag poles
in front of the hotel. place: benches, bins, bike racks, bollards in the yards.
Standalone: helpers copied, nothing imported from other cell files."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_OPEN = ("yard", "grass", "pavement", "path_paved", "parking", "bare", "wood")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


class _Site:
    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, pt):
                return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) in _OPEN and not R.in_lane(x, y, .25)

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)


def _walls_around(cell):
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    return shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])


def wall_ring(m, poly, hs, h=1.1, t=.24, color="#cfc9b8", cap="#b6b0a0"):
    """Low plaster compound wall following a polygon's outline, standing on the terrain.
    Skips segments that cross a traffic lane or stand inside a building."""
    for g in ([poly] if poly.geom_type == "Polygon" else getattr(poly, "geoms", [])):
        ring = list(g.exterior.coords)[:-1]
        if len(ring) < 3:
            continue
        n = len(ring)
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            L = math.dist(p, q)
            if L < .3:
                continue
            k = max(1, int(L / 2.2))
            dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = dy, -dx
            for j in range(k):
                a = (p[0] + dx * L * j / k, p[1] + dy * L * j / k)
                b = (p[0] + dx * L * (j + 1) / k, p[1] + dy * L * (j + 1) / k)
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if R.in_lane(mid[0], mid[1], .4):
                    continue
                if hs.contains(Point(mid)):
                    continue
                zg = ground(mid[0], mid[1])
                z0, z1 = zg - .2, zg + h
                A = (a[0] + nx * t / 2, a[1] + ny * t / 2)
                B = (b[0] + nx * t / 2, b[1] + ny * t / 2)
                C = (b[0] - nx * t / 2, b[1] - ny * t / 2)
                E = (a[0] - nx * t / 2, a[1] - ny * t / 2)
                m.quad("plaster", (*A, z0), (*B, z0), (*B, z1), (*A, z1), color)
                m.quad("plaster", (*C, z0), (*E, z0), (*E, z1), (*C, z1), color)
                m.quad("plaster", (*A, z1), (*B, z1), (*C, z1), (*E, z1), cap)


def flag_pole(m, x, y, h=7.0, dirdeg=225):
    """Steel pole with a small tricolour flag hanging to one side (muted colours)."""
    z = ground(x, y)
    m.box("metal", (x, y, z + h / 2), (.09, .09, h))
    a = math.radians(dirdeg)
    dx, dy = math.cos(a), math.sin(a)
    w, top = 1.3, z + h - .15
    for i, col in enumerate(("#e8e4da", "#5a7a62", "#a85a44")):   # white, green, red
        z0, z1 = top - i * .3, top - (i + 1) * .3
        m.quad("fabric", (x, y, z0), (x + dx * w, y + dy * w, z0 - .08),
               (x + dx * w, y + dy * w, z1 - .08), (x, y, z1), col)


def build(cell, m, lod):
    if lod > 1:
        return
    hs = _walls_around(cell)
    flag_pole(m, 3852.5, -3052.5, dirdeg=215)
    flag_pole(m, 3854.2, -3050.8, dirdeg=215)
    flag_pole(m, 3855.9, -3049.1, dirdeg=215)
    if lod == 0:
        wall_ring(m, D.by_id["w166110628"].poly().buffer(5), hs, h=1.2, color="#ccc6b4")   # Iran
        wall_ring(m, D.by_id["w166110619"].poly().buffer(5), hs, h=1.1, color="#d2cbba")   # №59 offices


def place(cell):
    S = _Site(cell)
    r = rng(cell, "c28_8")
    for n, x, y, rot in [
            # hotel Брод forecourt
            ("furniture/bench", 3855.1, -3051.1, 135),
            ("furniture/bench", 3828.1, -3043.6, 315),
            ("furniture/bike_rack", 3826.6, -3052.6, 45),
            ("furniture/bin_steel", 3852.1, -3064.6, 0),
            # bollards keeping traffic off the hotel front
            ("furniture/bollard", 3850.6, -3053.4, 0),
            ("furniture/bollard", 3852.3, -3051.7, 0),
            ("furniture/bollard", 3854.0, -3050.0, 0),
            # slab 68 yard
            ("furniture/bench", 3840.5, -3079.4, 300),
            ("furniture/bin_steel", 3825.5, -3091.4, 0),
            ("furniture/bike_rack", 3830.0, -3090.0, 110),
            # school yard by "Светлина"
            ("furniture/bench", 3926.2, -3139.1, 90)]:
        if not S.ok(x, y):
            continue
        yield n, x, y, S.z(x, y), rot + r.uniform(-5, 5), .95 + .1 * r.random()