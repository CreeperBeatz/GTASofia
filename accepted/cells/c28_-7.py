"""c28_-7: villa strip (Димитър Шишманов), Morocco + Venezuela embassy residences,
Симеоновско шосе 43-60 flats, Яна Язова corner block.

build: worn gravel path between the old villas, compound walls round the two embassy
residences, a clothes line in one villa garden. place: bins, benches, bike racks.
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


def gravel_path(m, cell, pts, width=1.6, dz=.09):
    """Worn gravel footpath: buffered polyline minus roads and buildings, draped on terrain."""
    sf = surfaces(cell)
    g = shapely.LineString(pts).buffer(width / 2, cap_style=2)
    for k in ("carriageway", "building", "water"):
        s = sf.get(k)
        if s is not None:
            g = g.difference(s.buffer(.3))
    if g.is_empty:
        return
    m.drape("gravel", g, dz, 2)


def clothes_line(m, p, q, h=2.05):
    """Two wooden posts and a sagging line with a few garments; fabric is double-sided."""
    zp, zq = ground(*p), ground(*q)
    for (x, y), z in ((p, zp), (q, zq)):
        m.box("wood", (x, y, z + h / 2 - .1), (.07, .07, h + .2), color="#7d6b52")
    a = (p[0], p[1], zp + h)
    b = (q[0], q[1], zq + h - .06)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - .12)
    m.quad("metal", a, mid, (mid[0], mid[1], mid[2] - .015), (a[0], a[1], a[2] - .015))
    m.quad("metal", mid, b, (b[0], b[1], b[2] - .015), (mid[0], mid[1], mid[2] - .015))
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L                            # garments hang across the line
    for t, w, hgt, col in ((.22, .75, .95, "#c9c4b4"), (.42, .6, .8, "#8f9aa4"),
                           (.63, .8, 1.0, "#96604e"), (.8, .55, .7, "#cfc7a8")):
        x = a[0] + dx * t
        y = a[1] + dy * t
        zt = a[2] + (b[2] - a[2]) * t - .12 * math.sin(math.pi * t)
        m.quad("fabric", (x - nx * w / 2, y - ny * w / 2, zt), (x + nx * w / 2, y + ny * w / 2, zt),
               (x + nx * w / 2, y + ny * w / 2, zt - hgt), (x - nx * w / 2, y - ny * w / 2, zt - hgt), col)


def build(cell, m, lod):
    if lod > 1:
        return
    hs = _walls_around(cell)
    # worn path through the old villa strip along Димитър Шишманов
    gravel_path(m, cell, [(3803, -2988), (3806, -2977), (3805, -2964), (3809, -2957)], width=1.4)
    clothes_line(m, (3814, -2963), (3820.5, -2962.5))
    if lod == 0:
        wall_ring(m, D.by_id["w166110004"].poly().buffer(5), hs, color="#d6cfbc")   # Morocco
        wall_ring(m, D.by_id["w166109695"].poly().buffer(5), hs, color="#d1c9b6")   # Venezuela


def place(cell):
    S = _Site(cell)
    r = rng(cell, "c28_7")
    for n, x, y, rot in [
            # Яна Язова 7 corner: convenience store front
            ("furniture/bench", 3823.9, -2923.1, 300),
            # Яна Язова 3 block
            ("furniture/bin_steel", 3814.9, -2844.3, 0),
            ("furniture/bike_rack", 3823.9, -2859.3, 120),
            # Симеоновско 51 (9 floors) courtyard
            ("furniture/bench", 3931.6, -2910.2, 150),
            ("furniture/bin_steel", 3900.1, -2887.7, 0),
            # yard by Симеоновско 43
            ("furniture/trashbag", 3854, -2803, 0)]:
        if not S.ok(x, y):
            continue
        yield n, x, y, S.z(x, y), rot + r.uniform(-6, 6), .95 + .1 * r.random()