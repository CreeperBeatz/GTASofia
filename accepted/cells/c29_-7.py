"""c29_-7: Студентски град dorms (бл.2-5), Kuwait embassy, American Saloon, parking.

build: worn gravel footpath along the dorm row, low plaster wall round the Kuwait
embassy compound. place: bike racks, benches, bins in the student yards.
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
    """union of building footprints near this cell (same set the checker uses)"""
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


def build(cell, m, lod):
    if lod > 1:
        return
    hs = _walls_around(cell)
    # worn path along the south-east face of the dorm row бл.2 -> бл.5
    gravel_path(m, cell, [(4003, -2810), (4012, -2818), (4023, -2830), (4040, -2840),
                          (4058, -2848), (4072, -2851), (4086, -2857)])
    if lod == 0:
        # Kuwait embassy compound wall (clipped to the cell: the villa sits near the edge)
        wall_ring(m, D.by_id["w166110473"].poly().buffer(5).intersection(shapely.box(*D.cells[cell]["bounds"])), hs, h=1.15, color="#d3ccba", cap="#b9b2a0")


def place(cell):
    S = _Site(cell)
    r = rng(cell, "c29")
    for n, x, y, rot in [
            # bike racks by each dorm entrance
            ("furniture/bike_rack", 4011.8, -2811.4, 20),
            ("furniture/bike_rack", 4030.0, -2836.0, 35),
            ("furniture/bike_rack", 4058.8, -2845.2, 40),
            ("furniture/bike_rack", 4084.5, -2856.3, 25),
            ("furniture/bike_rack", 4163.9, -2875.6, 100),      # American Saloon
            # benches along the student path
            ("furniture/bench", 4018.0, -2810.5, 210),
            ("furniture/bench", 4045.4, -2827.2, 215),
            ("furniture/bench", 4080.0, -2818.8, 200),
            # bins
            ("furniture/bin_steel", 4037.5, -2810.5, 0),
            ("furniture/bin_steel", 4064.8, -2831.7, 0),
            ("furniture/bin_steel", 4063.4, -2879.0, 0),        # Проф. Кирил Попов 5
            # concrete yard blocks (improvised seats)
            ("furniture/block", 4072.5, -2833.8, 15),
            ("furniture/block", 4069.5, -2848.8, 60)]:
        if not S.ok(x, y):
            continue
        yield n, x, y, S.z(x, y), rot + r.uniform(-6, 6), .95 + .1 * r.random()