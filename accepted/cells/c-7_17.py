"""c-7_17: the back half of the institute campus (Ovcha Kupel NW2).

What the map holds: a 5-floor dormitory slab (w167324984) standing north-south
in the middle, a service road curving along its east side, a gate stub from
Suhodolska street at the west edge, a big grass park with old trees filling the
east and south, a small clay pitch at the south edge and two sheds by the
street.  What the generic modules leave empty: the worn desire lines people
walk (gate -> service road -> dorm -> pitch), a little paved landing at the
dorm's north corner where the bicycles stand, and the street furniture a
dorm yard needs: benches, bins, a bike rack, cars parked along the service
road.  No new buildings; the park keeps its trees.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import ground, rng, surfaces, cell_box
from ks import roads as R

# --------------------------------------------------------------- helpers (copied, not imported)
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "pitch": .06, "playground": .06}

def _site(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if R.line(r).intersects(bx.buffer(30))]) or Point(1e7, 1e7)
    shapely.prepare(lane)
    return sf, lane

def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and shapely.contains(g, Point(x, y)):
            return k
    return "yard"

def zof(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y), 0.0)

def _lay(m, mat, g, sf, lod, dz_land, dz_road=.03, color=None):
    """Drape a worn path over the ground: land pieces 3 cm above the grass/yard,
    carriageway pieces 3 cm above the asphalt; pavement pieces are left alone."""
    if g is None or g.is_empty:
        return
    step = 2 if lod == 0 else 6
    for k in ("yard", "grass", "industrial", "bare", "wood"):
        p = g.intersection(sf[k]) if k in sf else None
        if p is not None and not p.is_empty:
            m.drape(mat, p, dz=dz_land, step=step, color=color)
    for k in ("carriageway", "parking", "tram_bed"):
        p = g.intersection(sf[k]) if k in sf else None
        if p is not None and not p.is_empty:
            m.drape(mat, p, dz=dz_road, step=step, color=color)

def _box(m, mat, x, y, z0, sx, sy, sz, rot=0.0, color=None):
    m.box(mat, (x, y, z0 + sz / 2), (sx, sy, sz), rot=rot, color=color)

def _fence(m, pts, lod, h=1.1, color="#8d8f8c"):
    """post-and-rail wire fence along a polyline: steel posts, two thin rails"""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .3:
            continue
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        z = float(ground(mx, my))
        for hz in (.55, 1.02):
            _box(m, "metal_dark", mx, my, z + hz, L, .04, .04, ang, color)
        if lod == 0:
            n = max(2, int(L / 2.5) + 1)
            for k in range(n):
                t = k / (n - 1)
                px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                _box(m, "metal_dark", px, py, float(ground(px, py)), .06, .06, h, 0.0, color)

def _clothesline(m, x, y, along=8.0, rot=0.0, lod=0):
    """two steel poles, a wire between them and a few hanging cloths"""
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    z = float(ground(x, y))
    for s in (-.5, .5):
        px, py = x + dx * along * s, y + dy * along * s
        _box(m, "metal_dark", px, py, float(ground(px, py)) - .1, .07, .07, 2.0)
    m.tube("metal_dark", [(x - dx * along / 2, y - dy * along / 2, z + 1.85),
                          (x + dx * along / 2, y + dy * along / 2, z + 1.85)], .012, 4)
    if lod == 0:
        cloth = ("#b9b4a8", "#7d8894", "#a88f6c", "#c4c0b4", "#6e7a82")
        for k in range(5):
            t = -0.36 + k * .18
            cx, cy = x + dx * along * t, y + dy * along * t
            _box(m, "fabric", cx, cy, z + 0.95, .02, .62, .85, rot, cloth[k % len(cloth)])

# ===============================================================================
#  the worn path network, all of it drape (flat, so it may cross the yards)
TRAILS = (
    # gate stub from Suhodolska down to the bend of the service road
    ([(-3198.0, 1946.0), (-3197.0, 1930.0), (-3195.5, 1910.0), (-3194.0, 1892.0), (-3192.0, 1888.0)], 0.7),
    # the bend down along the dorm's west side to the landing at its north corner
    ([(-3192.0, 1888.0), (-3193.0, 1875.0), (-3194.0, 1862.0), (-3190.0, 1858.5)], 0.65),
    # the landing across to the service road
    ([(-3182.5, 1862.0), (-3176.0, 1863.5), (-3170.5, 1866.0)], 0.65),
    # along the service road's west shoulder and cut east to the pitch
    ([(-3170.0, 1866.0), (-3162.0, 1845.0), (-3155.0, 1825.0), (-3145.0, 1812.0),
      (-3130.0, 1806.0), (-3110.0, 1804.0), (-3104.0, 1804.5)], 0.75),
)

def build(cell, m, lod):
    sf, lane = _site(cell)
    # ---- worn trails, soil a few cm above the grass, never over the pavement.
    #      The soil texture is russet; a cool darkening tint takes the pink out.
    for line, w in TRAILS:
        _lay(m, "soil", LineString(line).buffer(w, 6), sf, lod, .09, color="#bfb8ad")
    # ---- a paved landing north of the dorm's north corner: slabs where the bikes stand
    _lay(m, "paving_slab", sbox(-3191.5, 1859.0, -3182.5, 1864.5), sf, lod, .13)
    # ---- clothesline in the dorm yard, parallel to its west facade
    _clothesline(m, -3197.0, 1846.0, 5.0, 105, lod)
    # ---- low wire fence round the pitch's north-west corner, kept open to the trail
    _fence(m, [(-3116.0, 1800.5), (-3116.0, 1806.0), (-3110.0, 1808.0)], lod, h=1.0)
    # ---- the pitch is mapped grass with white lines (the areas module lays grass at
    #      dz .06 and the lines at .09): a full soil drape under it would be invisible,
    #      so wear it only with a few muted dirt patches standing above the lines
    p = sf.get("pitch")
    if p is not None and not p.is_empty:
        rp = rng(cell, "pitch")
        for _ in range(7):
            cx, cy = -3103.0 + rp.random() * 38.0, 1801.5 + rp.random() * 8.0
            m.drape("soil", Point(cx, cy).buffer(.7 + rp.random() * 1.1, 8), dz=.10, step=2, color="#9c8064")

def place(cell):
    sf, lane = _site(cell)
    # benches: one at the service-road bend looking at the dorm, one on the gate trail
    yield "furniture/bench_iron", -3172.0, 1867.5, zof(sf, -3172.0, 1867.5), 200, 1.0
    yield "furniture/bench", -3192.5, 1878.0, zof(sf, -3192.5, 1878.0), 0, 1.0
    # bins at the bend and on the gate trail
    yield "furniture/bin_steel", -3173.5, 1864.0, zof(sf, -3173.5, 1864.0), 0, 1.0
    yield "furniture/bin_steel", -3195.0, 1918.0, zof(sf, -3195.0, 1918.0), 0, 1.0
    # bike rack on the paved landing north of the dorm's corner
    yield "furniture/bike_rack", -3187.0, 1861.5, float(ground(-3187.0, 1861.5)) + .13, 105, 1.0
    # cars parked along the service road's west shoulder, nose to the kerb
    for n, x, y in (("vehicles/hatch", -3167.0, 1846.0), ("vehicles/wagon", -3163.0, 1832.0),
                    ("vehicles/punto", -3158.5, 1818.0)):
        yield n, x, y, float(ground(x, y)) + .02, 107, 1.0
    # and two vans by the gate stub, out of the lane
    for n, x, y in (("vehicles/ducato", -3196.0, 1927.0), ("vehicles/saloon", -3195.5, 1921.0)):
        yield n, x, y, float(ground(x, y)) + .02, 90, 1.0
