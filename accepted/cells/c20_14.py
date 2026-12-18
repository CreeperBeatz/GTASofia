"""c20_14 - streets and courtyards of a pre-war Sredets quarter.

What the generic modules leave empty here:
  * the school yard of ОУ "Тодор Минков" - worn paths between the wings, benches,
    a bike rack, litter bins, a few flower boxes by the entrance;
  * the garden of храм "Св. Георги" - a paved plaza round the "Видра" fountain,
    gravel walks to the church and to the west gate, low flowerbeds, benches,
    and the two mapped playgrounds (sand pads, swings, slide, seesaw);
  * the small plaza of the Димитър Пешев memorial at Цар Самуил;
  * worn dirt paths, a clothes line and a bench in the courts between the
    Гургулят / Цар Асен blocks (people cut their own paths between doors).
Nothing stands in a traffic lane or inside a building; heights come from ground().
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from shapely.geometry import Point, Polygon, LineString

CELL = "c20_14"

# dz of the surface already laid by the ground modules, so an overlay sits above it
_BASE = {"grass": .06, "wood": .06, "flowerbed": .06, "playground": .06, "pitch": .06,
         "yard": .0, "bare": .0, "pavement": .13, "path_paved": .13, "cycleway": .13,
         "steps": .13, "path_unpaved": .02}


def _base_z(sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "cycleway", "steps", "playground", "pitch",
              "flowerbed", "grass", "wood", "path_unpaved"):
        g = sf.get(k)
        if g is not None and g.covers(p):
            return ground(x, y) + _BASE.get(k, .06)
    return ground(x, y)


def _strip(m, sf, mat, a, b, w, dz=None, color=None):
    """A worn path: a draped strip a->b, w wide, above whatever surface it crosses
    (auto dz), trimmed so it never runs into a building."""
    ln = LineString([a, b])
    g = ln.buffer(w / 2, cap_style=2, join_style=2)
    B = sf.get("building")
    if B is not None:
        g = g.difference(B)
        if g.is_empty:
            return
    zs = []
    for t in (0.15, 0.5, 0.85):                         # the highest base surface under the strip
        q = ln.interpolate(t, normalized=True)
        for k in ("pavement", "path_paved", "cycleway", "steps", "playground", "pitch",
                  "flowerbed", "grass", "wood", "path_unpaved"):
            gg = sf.get(k)
            if gg is not None and gg.covers(q):
                zs.append(_BASE.get(k, .06))
                break
        else:
            zs.append(0.0)
    m.drape(mat, g, (dz if dz is not None else max(zs)) + .035, step=2.0, color=color)


def _plaza(m, sf, cx, cy, r, mat, dz=.10, n=28):
    ring = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    g = Polygon(ring)
    m.drape(mat, g, dz, step=2.0)


def _flowerbed(m, sf, cx, cy, dx, dy, r):
    """A small bed: low boxwood edge, soil inside, a few muted flowers."""
    g = Polygon([(cx - dx, cy - dy), (cx + dx, cy - dy), (cx + dx, cy + dy), (cx - dx, cy + dy)])
    z = ground(cx, cy)
    m.drape("soil", g, .09, step=2.0)
    h = .42                                            # boxwood edge, 14 cm wide, knee-high
    w = .14
    for (a, b, c, d) in (((cx - dx - w, cy - dy - w), (cx + dx + w, cy - dy - w), (cx + dx + w, cy - dy), (cx - dx - w, cy - dy)),
                         ((cx - dx - w, cy + dy), (cx + dx + w, cy + dy), (cx + dx + w, cy + dy + w), (cx - dx - w, cy + dy + w)),
                         ((cx - dx - w, cy - dy), (cx - dx, cy - dy), (cx - dx, cy + dy), (cx - dx - w, cy + dy)),
                         ((cx + dx, cy - dy), (cx + dx + w, cy - dy), (cx + dx + w, cy + dy), (cx + dx, cy + dy))):
        m.prism("hedge", [a, b, c, d], z + .06, z + h, top=True, walls=True, color="#5d7050")
    FLOW = ("#9a5560", "#b0a04a", "#a05a48", "#7a5a8a", "#c8c4b0")
    for _ in range(int(dx * dy * 9)):                   # a drift of flowers, not confetti
        x = r.uniform(cx - dx + .1, cx + dx - .1); y = r.uniform(cy - dy + .1, cy + dy - .1)
        hh = r.uniform(.18, .42)
        c = r.choice(FLOW)
        ww = r.uniform(.09, .15)                        # two crossed blades per plant
        m.quad("flat", (x - ww, y, z + .09), (x, y, z + .09 + hh), (x + ww, y, z + .09 + hh * .8), (x + ww, y, z + .09), color=c)
        m.quad("flat", (x + ww, y, z + .09), (x, y, z + .09 + hh), (x - ww, y, z + .09 + hh * .8), (x - ww, y, z + .09), color=c)
        m.quad("flat", (x, y - ww, z + .09), (x, y, z + .09 + hh), (x, y + ww, z + .09 + hh * .8), (x, y + ww, z + .09), color=c)
        m.quad("flat", (x, y + ww, z + .09), (x, y, z + .09 + hh), (x, y - ww, z + .09 + hh * .8), (x, y - ww, z + .09), color=c)


def _clothesline(m, a, b, h=1.9):
    """Two steel poles and two clothes lines between them (courtyard daily life)."""
    za, zb = ground(*a), ground(*b)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * .028, dx / L * .028                   # half-width of the wire ribbon
    for (x, y), z in ((a, za), (b, zb)):
        m.box("metal", (x, y, z + h / 2), (.06, .06, h))
    for lv in (h - .12, h - .52):
        pts = []
        for i in range(5):                                  # sagging line, 4 segments
            t = i / 4
            x = a[0] + dx * t; y = a[1] + dy * t
            z = za + (zb - za) * t + lv - .14 * 4 * t * (1 - t)
            pts.append((x, y, z))
        for p, q in zip(pts, pts[1:]):
            m.quad("metal_dark", (p[0] + px, p[1] + py, p[2]), (q[0] + px, q[1] + py, q[2]),
                   (q[0] - px, q[1] - py, q[2]), (p[0] - px, p[1] - py, p[2]))


def build(cell, m, lod):
    if lod > 0:
        return                                     # far away: the plaza is invisible anyway
    r = rng(cell, "c20_14")
    sf = surfaces(cell)

    # ---------------- school yard of ОУ "Тодор Минков" (wings round an inner court)
    # worn paths between the entrances, cut by the pupils
    _strip(m, sf, "gravel", (2241.5, 1228.0), (2244.0, 1246.0), 1.6)
    _strip(m, sf, "gravel", (2244.0, 1246.0), (2234.0, 1249.5), 1.4)
    _strip(m, sf, "gravel", (2241.5, 1228.0), (2231.0, 1226.5), 1.4)
    _strip(m, sf, "gravel", (2244.0, 1246.0), (2249.0, 1235.0), 1.2)
    _flowerbed(m, sf, 2238.0, 1231.0, 1.6, .6, r)          # flowers by the main door
    _flowerbed(m, sf, 2235.0, 1246.8, 1.5, .6, r)

    # ---------------- garden of храм "Св. Георги": plaza round the fountain "Видра"
    fx, fy = 2233.6, 1337.6
    _plaza(m, sf, fx, fy, 4.6, "paving_slab", .10)
    _plaza(m, sf, fx, fy, 2.2, "paving", .12)              # inner ring, slightly higher
    _strip(m, sf, "gravel", (fx, fy), (2258.0, 1352.0), 2.0)     # to the church
    _strip(m, sf, "gravel", (fx, fy), (2208.0, 1330.0), 2.0)     # to the west gate
    _strip(m, sf, "gravel", (fx, fy), (2233.0, 1320.0), 1.8)     # south, to the pavement
    # low flowerbeds ringing the plaza
    for ang in (20, 90, 160, 230, 300):
        a = math.radians(ang)
        _flowerbed(m, sf, fx + 6.3 * math.cos(a), fy + 6.3 * math.sin(a), 1.5, .6, r)

    # ---------------- Димитър Пешев memorial: a small paved plaza of its own
    _plaza(m, sf, 2297.9, 1323.6, 2.6, "paving_slab", .10, n=20)

    # ---------------- two mapped playgrounds in the Св. Георги garden: sand pads
    # (no playground surface in the data, so the ground leaves them as plain grass)
    _plaza(m, sf, 2270.4, 1377.6, 5.5, "sand", .10, n=24)      # north, the big one
    _plaza(m, sf, 2260.0, 1331.8, 4.5, "sand", .10, n=24)      # south, by the church
    _strip(m, sf, "gravel", (2260.0, 1331.8), (2233.0, 1322.0), 1.6)   # spur to the south walk
    _strip(m, sf, "gravel", (2270.4, 1377.6), (2258.0, 1352.0), 1.6)   # spur from the church walk

    # ---------------- courts between the Гургулят / Цар Асен blocks: worn paths
    _strip(m, sf, "gravel", (2356.0, 1226.0), (2356.0, 1246.0), 1.3)   # court SE, along the wall
    _strip(m, sf, "gravel", (2352.0, 1240.0), (2344.0, 1252.0), 1.2)
    _strip(m, sf, "gravel", (2330.0, 1252.0), (2352.0, 1258.0), 1.3)   # big court N
    _strip(m, sf, "gravel", (2352.0, 1258.0), (2360.0, 1263.0), 1.2)
    _strip(m, sf, "gravel", (2318.0, 1244.0), (2330.0, 1252.0), 1.2)
    _clothesline(m, (2350.0, 1240.0), (2358.0, 1243.0))                 # a line in the SE court
    _flowerbed(m, sf, 2352.0, 1266.8, 1.2, .5, r)                       # someone's window box

    # ---------------- benches, bins, bike racks (props, not triangles)
    # see place() below


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: _base_z(sf, x, y)

    def bench(x, y, tx, ty, iron=False):
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield ("furniture/bench_iron" if iron else "furniture/bench"), x, y, z(x, y) + .0, rot, 1.0

    # church garden: benches around the fountain plaza, facing it
    for ang, rr in ((35, 3.6), (145, 3.6), (255, 3.8), (325, 3.7)):
        a = math.radians(ang)
        x, y = 2233.6 + rr * math.cos(a), 1337.6 + rr * math.sin(a)
        yield from bench(x, y, 2233.6, 1337.6, iron=(ang in (145, 325)))
    # a bench under the chestnuts on the west walk
    yield from bench(2214.0, 1331.0, 2220.0, 1334.0)
    # school yard
    yield from bench(2237.0, 1243.0, 2244.0, 1246.0)
    yield from bench(2243.5, 1234.5, 2241.5, 1228.5, iron=True)
    # the courts
    yield from bench(2359.0, 1247.0, 2366.0, 1250.0)
    yield from bench(2333.0, 1254.0, 2325.0, 1247.0, iron=True)
    # bins: school, church garden, the two courts, memorial
    for x, y in ((2245.5, 1243.0), (2237.5, 1341.5), (2355.0, 1243.0), (2336.0, 1256.5), (2299.8, 1321.8)):
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    # bike racks: school entrance and the Княз Борис I metro entrance
    yield "furniture/bike_rack", 2242.0, 1226.5, z(2242.0, 1226.5), 90.0, 1.0
    yield "furniture/bike_rack", 2303.5, 1291.0, z(2303.5, 1291.0), 20.0, 1.0
    # playgrounds of the Св. Георги garden (the furniture module only fills mapped
    # playground *surfaces*; these two points have none, so nothing was placed)
    rp = rng(CELL, "playground")
    for (px, py), kit in (((2270.4, 1377.6), ("slide", "swing", "seesaw")),
                          ((2260.0, 1331.8), ("swing", "spring_rider"))):
        a0 = rp.uniform(0, 360)
        for i, nm in enumerate(kit):
            a = math.radians(a0 + i * 137.5)                    # spread round the pad
            x, y = px + 2.2 * math.cos(a), py + 2.2 * math.sin(a)
            yield "furniture/" + nm, x, y, z(x, y) + .04, math.degrees(a) + 180.0, 1.0
    # benches watching the children
    for (bx, by, tx, ty) in ((2265.6, 1381.8, 2270.4, 1377.6), (2255.4, 1328.2, 2260.0, 1331.8)):
        rot = math.degrees(math.atan2(ty - by, tx - bx))
        yield "furniture/bench", bx, by, z(bx, by), rot, 1.0