"""Cell c10_38 (Надежда, бл. 323 / 324 / 325 and the 8-floor block by Kumanski boy):
the worn paved shortcuts the residents cut from the panel entrances across the
grass to the service road and the parking rows, a bench by the linden row and one
at the big playground, a dirt lane and a clothes line in the old house corner by
Dr Krastyo Krastev street.  Nothing stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.13        # paved path above terrain, like ground/paths
UNPAVE_Z = 0.09      # dirt lane: above the 0.06 grass it is draped on
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# courtyard shortcuts: entrance side of a block -> the service road / parking.
# (polyline, width, material, base tint)
PATHS = [
    # blk.323 (w146611331) NW face across the parking to the service road
    ([(358, 6028), (352, 6036), (350, 6041)], 2.2, "paving_slab", "#c7c3b9"),
    # blk.323 SE face across the lawn to the parking rows
    ([(352, 6002), (366, 6014), (378, 6026)], 2.0, "paving_slab", "#c4c0b6"),
    # blk.324 (w147855292) SE face across the lawn to Teodor Teodorov
    ([(316, 6058), (332, 6070), (346, 6080)], 2.2, "paving_slab", "#c9c5bb"),
    # blk.325 (w147855297) SE face across the lawn to Zhiten
    ([(286, 6118), (304, 6132), (320, 6144)], 2.2, "paving_slab", "#c6c2b8"),
]

# the old houses corner (Dr Krastyo Krastev): unmapped dirt lane,
# kept 2 m clear of the house at w385084634 and the house at w1244227662
VILLAGE = ([(282, 6005), (290, 6002), (293, 6001)], 1.8)

# clothes lines: (p0, p1) between poles in a free garden corner
CLOTHESLINES = [((283, 6008), (291, 6006))]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, z0, r):
    """Two steel poles, a sagging wire and a few hung pieces of laundry."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    H = 1.9                                   # pole height, wire at 1.75
    for (px, py) in (p0, p1):
        m.tube("metal_dark", [(px, py, z0), (px, py, z0 + H)], 0.03, 6)
    n = 7
    pts = []
    for i in range(n):
        t = i / (n - 1)
        sag = 0.18 * math.sin(math.pi * t)
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + H - 0.15 - sag))
    m.tube("metal_dark", pts, 0.008, 4)
    for k in range(r.randint(3, 5)):
        t = r.uniform(0.12, 0.88)
        i = min(n - 2, int(t * (n - 1)))
        ax, ay, az = pts[i]
        bx, by, bz = pts[i + 1]
        u = (t * (n - 1)) - i
        cx, cy = ax + (bx - ax) * u, ay + (by - ay) * u
        cz = az + (bz - az) * u
        w = r.uniform(0.5, 0.8)
        h = r.uniform(0.6, 0.9)
        col = r.choice(FABRIC)
        dx, dy = (bx - ax), (by - ay)
        l = math.hypot(dx, dy) or 1
        dx, dy = dx / l * w / 2, dy / l * w / 2
        a = (cx - dx, cy - dy, cz)
        b = (cx + dx, cy + dy, cz)
        c = (cx + dx, cy + dy, cz - h)
        d = (cx - dx, cy - dy, cz - h)
        m.quad("fabric", a, b, c, d, col)
        m.quad("fabric", d, c, b, a, col)    # both sides, the wind turns them


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "paths")
    step = 2
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, True, PATCH_DARK + PATCH_LIGHT)
    pts, w = VILLAGE
    _ribbon(m, pts, w, "soil", "#c8bda6", UNPAVE_Z, step, r, True, DIRT_DARK + DIRT_LIGHT)
    for (p0, p1) in CLOTHESLINES:
        z0 = ground(*p0) + 0.06
        _clothesline(m, p0, p1, z0, rng(cell, "cl", p0))


def place(cell):
    sf = surfaces(cell)

    def z_at(x, y, base=0.06):
        pt = Point(x, y)
        c = None
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return None
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                c = k
                break
        return float(ground(x, y)) + DZ.get(c, base)

    for name, x, y, rot in (
            ("furniture/bench", 348, 6052, 37),          # by the linden row, facing the service road
            ("furniture/bench_iron", 351, 6167, 130),    # edge of the big playground
    ):
        z = z_at(x, y)
        if z is not None and not R.in_lane(x, y, 0.5):
            yield name, x, y, z, rot, 1.0