"""Cell c20_24 (Centre, Vazrazhdane East) — hand-made ground details.

The data maps no benches, footways or yard furniture in this cell, so the
courtyards get: worn dirt paths (central court + museum spur + blk 69 spur,
the SW wood, the strip west of the Kozloduy 76 parking), three backyard
clothes lines, the underground-garage entrance in front of blk 69 (area
w1413077231, layer -1) with ramp walls, barrier and guard booth, and nine
benches under the mapped trees.

Every spot was verified against surfaces(): nothing stands in a building
footprint, a traffic lane or outside the cell box. Sizes in metres, z-up.
Stands alone: no imports from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads

# ---- palette: muted, sun-faded ---------------------------------------------
SOILS = ["#8a7d68", "#94866f", "#847a66", "#9a8d76"]   # worn dirt paths
GRAVEL = "#8d8578"
APRON = "#75766f"          # garage apron: worn asphalt
CONC = "#94948c"           # ramp walls
DARK = "#17181e"           # the garage mouth
POST = "#6e7a82"           # barrier post
WIRE = "#b9bcbe"           # clothes wire
POLES = ["#6b5a44", "#8a8d90", "#7a6a52"]              # clothes poles: wood or steel
CLOTH = ["#9db2c0", "#c9b8a0", "#a8b0a0", "#c0a8a8", "#8fa0b0",
         "#d0c8b8", "#7a8898", "#b0a088", "#b8c4cc", "#a4b0bc"]
BOOTH = "#c9c4b2"
GLASS = "#46525a"

# ---- worn paths: verified polylines (nothing inside a building) -------------
ROUTES = {
    "court":  [(2295, 3341), (2295, 3353), (2297, 3358), (2299, 3363)],
    "museum": [(2295, 3350), (2298, 3349.6), (2300.6, 3349.4)],
    "blk69":  [(2295, 3344), (2290, 3346), (2285, 3349), (2282.6, 3352.6)],
    "wood":   [(2206, 3203), (2208, 3215), (2210, 3240), (2212, 3252)],
    "park":   [(2242.5, 3262.5), (2244, 3272), (2246, 3284), (2247.5, 3291.5)],
}
PATH_W = 1.15              # half-width of the worn strip
PATH_DZ = 0.10             # above terrain: 4 cm over grass/yard/wood

# ---- clothes lines: (pole A, pole B, n pieces) -------------------------------
LINES = [
    ((2259.0, 3204.5), (2265.5, 3204.3), 3),   # south grass strip, Exarh Antim I
    ((2259.5, 3246.8), (2267.5, 3245.9), 3),   # front yard, Kozloduy 111/113
    ((2287.0, 3204.0), (2292.0, 3204.5), 2),   # front yard, Sofronii 109 block
]

# ---- underground garage entrance (area w1413077231, east edge) ---------------
ENT_O = (2230.66, 3345.51)                     # middle of the east edge
_ANG = math.radians(72.76)                     # edge direction (NNE)
UX, UY = math.cos(_ANG), math.sin(_ANG)        # along the edge
VX, VY = UY, -UX                               # outward normal (ESE)
ENT_ROT = math.degrees(math.atan2(VY, VX))     # box rotation so x lies along v

# ---- benches: x, y, facing (deg, prop +x), name ------------------------------
_BENCH = [
    (2297.6, 3352.9, 180, "bench_iron"),       # central court, by the tree
    (2292.6, 3344.2,   0, "bench"),            # court entrance, faces the path
    (2295.2, 3367.0, 270, "bench_iron"),       # north court, under the tree
    (2305.2, 3361.6, 225, "bench"),            # court, by the tree east
    (2323.5, 3352.5,   0, "bench_iron_flat"),  # tower corner, faces the parking
    (2246.8, 3345.6, 270, "bench"),            # blk 69 side, by the tree
    (2282.6, 3352.6, 250, "bench_iron"),       # blk 69A corner, end of spur
    (2306.5, 3344.6,  90, "bench"),            # museum forecourt, faces the house
    (2207.6, 3230.0,   0, "bench_iron"),       # wood path
]

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "yard": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06,
       "parking": 0.0, "carriageway": 0.0, "tram_bed": 0.0, "soil": 0.045,
       "gravel": 0.035}


def _w(u, v):
    """world point in the entrance frame: u along the garage edge, v outward"""
    return (ENT_O[0] + u * UX + v * VX, ENT_O[1] + u * UY + v * VY)


def _q(m, mat, a, b, c, d, color, n=(0, 0, 1)):
    """quad seen counter-clockwise from outside; flips the winding if needed"""
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * n[0] + ny * n[1] + nz * n[2] < 0:
        a, b, c, d = a, d, c, b
    m.quad(mat, a, b, c, d, color)


def _cls(sf, x, y):
    """surface class at an exact point (same rules as props/furniture)"""
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


# ===============================================================================
#  build
# ===============================================================================
def build(cell, m, lod):
    if lod > 0:
        return                                        # nothing at lod 1
    sf = surfaces(cell)
    hard = unary_union([sf[k] for k in ("pavement", "path_paved", "carriageway",
                                        "tram_bed", "parking", "building", "water")
                        if sf.get(k) is not None])
    for name, pts in ROUTES.items():
        r = rng("path", cell, name)
        line = LineString(pts)
        g = line.buffer(PATH_W, cap_style=1, join_style=2)
        n = max(2, int(line.length / 2.2))            # lumpy worn edge
        blobs = []
        for i in range(n + 1):
            t = min(max((i + r.uniform(-.3, .3)) / n, 0.0), 1.0)
            p = line.interpolate(t, normalized=True)
            blobs.append(p.buffer(r.uniform(.55, 1.35)))
        g = unary_union([g, *blobs]).difference(hard)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("soil", g, PATH_DZ, 4, color=r.choice(SOILS))
    for (p, q, nc) in LINES:
        _clothes(m, p, q, nc, rng("line", cell, *p))
    _garage(m)


def _clothes(m, p, q, nc, r):
    """two poles, one sagging wire, hanging cloth (two-sided quads)"""
    (x0, y0), (x1, y1) = p, q
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("metal", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.035, 5,
               color=r.choice(POLES))
    zt0, zt1 = g0 + 1.84, g1 + 1.84
    pts = [(x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * i / 6,
            zt0 + (zt1 - zt0) * i / 6 - 0.30 * math.sin(math.pi * i / 6))
           for i in range(7)]
    m.tube("metal", pts, 0.012, 4, color=WIRE, caps=False)
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    for j in range(nc):
        t = min(max((j + 0.5) / nc + r.uniform(-.08, .08), .12), .88)
        wdt, hgt = r.uniform(.8, 1.35), r.uniform(.95, 1.45)
        cx, cy = x0 + dx * t, y0 + dy * t
        zt = zt0 + (zt1 - zt0) * t - 0.30 * math.sin(math.pi * t) - 0.03
        a = (cx - ux * wdt / 2, cy - uy * wdt / 2, zt)
        b = (cx + ux * wdt / 2, cy + uy * wdt / 2, zt)
        c, d = (b[0], b[1], b[2] - hgt), (a[0], a[1], a[2] - hgt)
        col = r.choice(CLOTH)
        off = 0.03
        for s, nn in ((off, (nx, ny, 0)), (-off, (-nx, -ny, 0))):
            _q(m, "fabric", (a[0] + nx * s, a[1] + ny * s, a[2]),
               (b[0] + nx * s, b[1] + ny * s, b[2]),
               (c[0] + nx * s, c[1] + ny * s, c[2]),
               (d[0] + nx * s, d[1] + ny * s, d[2]), col, n=nn)


def _garage(m):
    """underground parking entrance: apron, dark mouth, ramp walls,
    barrier arm, guard booth — on the east edge of area w1413077231"""
    g0 = ground(*_w(0, 0))
    m.drape("asphalt_old", Polygon([_w(-3.6, .05), _w(3.6, .05),
                                    _w(3.6, 3.4), _w(-3.6, 3.4)]),
            0.09, 4, color=APRON)
    m.drape("gravel", Polygon([_w(3.8, .4), _w(6.6, .4), _w(6.6, 3.0), _w(3.8, 3.0)]),
            0.09, 4, color=GRAVEL)
    za = g0 + 0.065                                   # above the yard surface
    o = [_w(-2.75, -2.6), _w(2.75, -2.6), _w(2.75, .15), _w(-2.75, .15)]
    _q(m, "asphalt", (*o[0], za), (*o[1], za), (*o[2], za), (*o[3], za), DARK)
    for su in (-3.1, 3.1):                            # ramp walls flanking the mouth
        cx, cy = _w(su, -1.05)
        m.box("concrete", (cx, cy, ground(cx, cy) + 0.45), (3.1, 0.7, 1.0),
              rot=ENT_ROT, color=CONC)
    px, py = _w(3.05, .75)                            # barrier
    gz = ground(px, py)
    m.box("metal", (px, py, gz + 0.6), (0.18, 0.18, 1.2), color=POST)
    a1 = (*_w(3.05, .75), gz + 1.12)
    a2 = (*_w(0.2, .75), gz + 1.10)
    a3 = (*_w(-2.9, .75), gz + 1.04)
    m.tube("metal", [a1, a2], 0.045, 5, color="#d8d6d0")
    m.tube("metal", [a2, a3], 0.045, 5, color="#b03a30")
    bx, by = _w(5.2, 1.6)                             # guard booth
    gz = ground(bx, by)
    m.box("plaster", (bx, by, gz + 1.3), (1.6, 1.6, 2.6), rot=ENT_ROT, color=BOOTH)
    c0 = (bx - UX * 0.83, by - UY * 0.83)             # window faces the entrance
    p1 = (c0[0] + VX * .55, c0[1] + VY * .55, gz + 1.15)
    p2 = (c0[0] - VX * .55, c0[1] - VY * .55, gz + 1.15)
    p3 = (c0[0] - VX * .55, c0[1] - VY * .55, gz + 2.05)
    p4 = (c0[0] + VX * .55, c0[1] + VY * .55, gz + 2.05)
    _q(m, "glass", p1, p2, p3, p4, GLASS, n=(-UX, -UY, 0))
    m.box("concrete", (bx, by, gz + 2.68), (1.9, 1.9, 0.12), rot=ENT_ROT,
          color="#7e8083")


# ===============================================================================
#  place: the benches the data does not have
# ===============================================================================
def place(cell):
    sf = surfaces(cell)
    for x, y, rot, name in _BENCH:
        if roads.in_lane(x, y, .25):
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                continue
            x, y = q
        c = _cls(sf, x, y)
        if c in _BLOCK:
            continue
        sc = 0.95 + 0.10 * rng(x, y, "benchsc").random()
        if roads.prop_blocks_lane("furniture/" + name, x, y, rot, sc):
            continue
        yield "furniture/" + name, x, y, ground(x, y) + _DZ.get(c, 0.06), \
            rot + rng(x, y, "benchrot").uniform(-4, 4), sc