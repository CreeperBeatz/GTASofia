"""c-7_18: the workshop yard and the self-built row (Ovcha Kupel NW2).

What the map holds: a dirt service road along the west edge, a dirt residential
street running north-south through the middle (the workshops' street) with two
groups of workshops, garages and sheds around it, a warehouse at the south end,
and along the north a scattered row of one- and two-storey self-built houses
with gardens.  The vehicles module already parks cars along the dirt street.
What the generic modules leave empty: the worn earth paths the yards are walked
across (village lane in front of the houses, spur down to the workshop street,
path to the west sheds), a substation hut with its little wire fence in the open
yard, clotheslines in the village front gardens, and the bins, benches and
waste containers the yards collect round.  No new buildings.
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

def _lay(m, mat, g, sf, lod, dz_land, dz_road=.03, dz_path=.05, color=None):
    """Drape a worn path over the ground: land pieces 3 cm above the grass/yard,
    dirt-road pieces 3 cm above the asphalt, worn-path pieces 3 cm above theirs;
    paved pieces are left alone."""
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
    p = sf.get("path_unpaved")
    if p is not None:
        q = g.intersection(p)
        if q is not None and not q.is_empty:
            m.drape(mat, q, dz=dz_path, step=step, color=color)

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
#  worn earth paths: village lane, spur to the workshop street, west sheds, yard track
TRAILS = (
    ([(-3031.0, 2142.0), (-3033.0, 2152.0), (-3037.0, 2155.5), (-3046.0, 2156.0),
      (-3062.0, 2152.0), (-3080.0, 2152.0), (-3085.0, 2155.5)], 0.7),
    ([(-3031.0, 2142.0), (-3029.0, 2130.0), (-3028.0, 2118.0)], 0.6),
    ([(-3163.0, 2086.0), (-3160.0, 2068.0), (-3158.0, 2052.0), (-3157.0, 2042.0)], 0.6),
    ([(-3030.0, 2100.0), (-3026.0, 2088.0), (-3020.0, 2082.0), (-3012.0, 2076.0)], 0.55),
)

def build(cell, m, lod):
    sf, lane = _site(cell)
    # ---- worn trails
    for line, w in TRAILS:
        _lay(m, "soil", LineString(line).buffer(w, 6), sf, lod, .09, color="#bfb8ad")
    # ---- clotheslines in the village front gardens, parallel to the lane
    _clothesline(m, -3061.0, 2154.0, 5.5, 14, lod)
    _clothesline(m, -3084.5, 2156.5, 4.5, -35, lod)
    # ---- substation hut in the open yard, with its wire fence
    _box(m, "concrete", -3140.0, 2095.0, float(ground(-3140.0, 2095.0)), 2.4, 1.8, 2.3, 0.0, "#9a968c")
    _box(m, "metal_dark", -3140.0, 2095.0, float(ground(-3140.0, 2095.0)) + 2.3, 2.5, 1.9, .12, 0.0, "#6d7073")
    _fence(m, [(-3142.2, 2093.2), (-3137.8, 2093.2), (-3137.8, 2096.8), (-3142.2, 2096.8),
               (-3142.2, 2093.2)], lod, h=1.1)

def place(cell):
    sf, lane = _site(cell)
    # village: a bench at the lane head, bins and a bike rack where the street turns
    yield "furniture/bench", -3060.0, 2152.0, zof(sf, -3060.0, 2152.0), 270, 1.0
    yield "furniture/bin_steel", -3034.0, 2146.0, zof(sf, -3034.0, 2146.0), 0, 1.0
    yield "furniture/bike_rack", -3040.0, 2155.0, zof(sf, -3040.0, 2155.0), 0, 1.0
    # west sheds: bench and bin on the service-road path
    yield "furniture/bench_iron", -3160.0, 2072.0, zof(sf, -3160.0, 2072.0), 0, 1.0
    yield "furniture/bin_steel", -3156.5, 2052.0, zof(sf, -3156.5, 2052.0), 0, 1.0
    # waste containers at the workshops' street, out of the lane
    yield "furniture/container", -3023.0, 2092.0, zof(sf, -3023.0, 2092.0), 170, 1.0
    yield "furniture/container_green", -3022.0, 2135.0, zof(sf, -3022.0, 2135.0), 170, 1.0
    # a wagon and a hatchback in the yard, off the street
    yield "vehicles/wagon", -3020.0, 2085.0, float(ground(-3020.0, 2085.0)) + .02, 90, 1.0
    yield "vehicles/hatch", -3150.0, 2062.0, float(ground(-3150.0, 2062.0)) + .02, 90, 1.0
