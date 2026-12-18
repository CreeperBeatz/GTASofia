"""c19_-9 - the west side of bul. Cherni vrah: five-storey flats of the 1990s-2000s,
an office, shops and two old industrial sheds behind the yard of the DIMITAR MANCHEV
slabs. The yard between the slabs and the boulevard is bare dirt in the data; this
file lays the worn crossing people actually take from the zebra to the slab doors,
the parked cars of the courtyard, benches and a bike rack by the slabs, bins and a
postbox at the zebra, and the transformer hut the network really keeps on the verge.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

Z_DZ = (("pavement", .13), ("path_paved", .13), ("steps", .13),
        ("grass", .06), ("yard", .06), ("wood", .06), ("playground", .06), ("flowerbed", .06))


def _z(cs, x, y):
    s = surfaces(cs)
    for k, dz in Z_DZ:
        g = s.get(k)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y))


def _path(m, cs, pts, width=1.15, zoff=.09):
    """A worn dirt strip along pts, clipped so it never reaches into the carriageway."""
    car = surfaces(cs).get("carriageway")
    line = LineString(pts)
    if car is not None:
        line = line.difference(car.buffer(-.25))
    parts = [line] if line.geom_type == "LineString" else \
        [g for g in line.geoms if g.geom_type == "LineString" and g.length > 1.2]
    for g in parts:
        n = max(2, int(g.length / 2.2))
        P = [g.interpolate(g.length * i / n) for i in range(n + 1)]
        for a, b in zip(P, P[1:]):
            dx, dy = b.x - a.x, b.y - a.y
            d = math.hypot(dx, dy) or 1.0
            px, py = -dy / d * width / 2, dx / d * width / 2
            q = [(a.x + px, a.y + py), (b.x + px, b.y + py), (b.x - px, b.y - py), (a.x - px, a.y - py)]
            m.quad("soil", *[(x, y, float(ground(x, y)) + zoff) for x, y in q])


def _hut(m, x, y, rot):
    """Concrete transformer hut on the verge: door, vent grille, low parapet."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + 1.1), (2.4, 1.8, 2.2), rot, "#b3aea2")
    m.box("concrete", (x, y, z + 2.28), (2.6, 2.0, .16), rot, "#9d9a92")
    for u in (-.55, .55):
        px, py = x + (u * c - .92 * s), y + (u * s + .92 * c)
        m.box("metal_dark", (px, py, z + 1.0), (.06, 1.1, 1.9), rot, "#6f7a76")
    for h in (1.7, 1.85):
        p0 = (x - 1.0 * c - .93 * s, y - 1.0 * s + .93 * c, z + h)
        p1 = (x + 1.0 * c - .93 * s, y + 1.0 * s + .93 * c, z + h)
        m.tube("metal", [p0, p1], .02, 4)


def build(cell, m, lod):
    if lod: return                                          # lod 1: the yard reads fine from far
    r = rng(cell, "c19")
    # ---- worn crossing from the service road across the yard to the slab doors
    _path(m, cell, [(2126, -3266), (2122, -3258), (2118, -3252), (2116, -3248), (2117, -3245)])
    _path(m, cell, [(2117, -3245), (2124, -3247), (2132, -3252), (2140, -3258), (2150, -3260), (2158, -3259)])
    _hut(m, 2190.0, -3290.0, 90)


def place(cell):
    # ---- benches and a bike rack in the courtyard between the slabs
    for x, y in ((2116.0, -3249.0), (2124.0, -3250.0)):
        yield "furniture/bench_iron", x, y, _z(cell, x, y), 250.0, 1.0
    yield "furniture/bike_rack", 2120.0, -3246.0, _z(cell, 2120.0, -3246.0), 302.6, 1.0
    # ---- bins and a postbox at the zebra and the bus stop
    for x, y, rot in ((2157.0, -3301.0, 0), (2160.0, -3257.0, 90)):
        if R.in_lane(x, y):
            q = R.push_out(x, y)
            if q is None: continue
            x, y = q
        yield "furniture/bin_steel", x, y, _z(cell, x, y), rot, 1.0
    x, y = 2162.0, -3256.0
    if R.in_lane(x, y):
        q = R.push_out(x, y)
        if q is not None: x, y = q
        else: x, y = 2159.0, -3259.0
    yield "furniture/postbox", x, y, _z(cell, x, y), 90.0, 1.0
    # ---- the cars the courtyard belongs to: a row parallel to the slabs' south-east
    #      facade (the slabs stand rotated ~32.6 deg, so an axis-aligned row lands
    #      inside them).  u along the facade, n out of it: 4 m off the wall.
    ux, uy, nx, ny = .842, .538, .540, -.840
    ox, oy = 2110.5 + nx * 4.0, -3233.1 + ny * 4.0
    for i in range(6):
        x, y = ox + ux * i * 5.5, oy + uy * i * 5.5
        if R.in_lane(x, y): continue
        yield ("vehicles/saloon" if i % 2 else "vehicles/logan"), x, y, _z(cell, x, y), 32.6, 1.0
    # ---- vans at the two sheds
    for x, y, rot, n in ((2125.0, -3315.0, 90, "vehicles/ducato"), (2196.0, -3318.0, 0, "vehicles/ducato")):
        if R.in_lane(x, y):
            q = R.push_out(x, y)
            if q is None: continue
            x, y = q
        yield n, x, y, _z(cell, x, y), rot, 1.0
