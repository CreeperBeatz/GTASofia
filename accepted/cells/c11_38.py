"""Cell c11_38 (the low Vrachil / Yavor quarters west of Hristo Silyanov):
dirt shortcuts the kids and grandmas cut through the grass courts between the
1960s house rows, two clothes lines in the court by the garages, a paved
fragment in the yard in front of the north shop strip, and the tables of the
restaurant terrace by the path at the SE corner.
Nothing stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.13        # paved fragment above terrain, like ground/paths
UNPAVE_Z = 0.13      # dirt shortcut: the court lawns here are dry grass draped
                     # at .09-.115, so the worn track has to sit above that
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# paved fragment in the yard in front of the north shop strip (w1049708229 ... m2047426161)
SHOPWALK = ([(450, 6172), (462, 6168), (472, 6166)], 2.0, "paving_slab", "#c8c4ba")

# worn dirt shortcuts through the grass courts between the house rows
DIRT = [
    ([(545, 6043), (537, 6049), (531, 6054)], 1.6),   # court SE of Vrachil, between the house rows
    ([(424, 6080), (432, 6092), (436, 6100)], 1.6),   # court W of the garage row
]

# clothes lines strung in the free court by the garages
CLOTHESLINES = [((424, 6084), (432, 6082)), ((434, 6096), (440, 6094))]



FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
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
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    H = 1.9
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
        m.quad("fabric", d, c, b, a, col)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "paths")
    pts, w, mat, tint = SHOPWALK
    _ribbon(m, pts, w, mat, tint, PAVE_Z, 2, r, True, PATCH_DARK + PATCH_LIGHT)
    for pts, w in DIRT:
        _ribbon(m, pts, w, "soil", "#c8bda6", UNPAVE_Z, 2, r, True, DIRT_DARK + DIRT_LIGHT)
    for (p0, p1) in CLOTHESLINES:
        _clothesline(m, p0, p1, ground(*p0) + 0.06, rng(cell, "cl", p0))


def place(cell):
    sf = surfaces(cell)

    def z_at(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return None
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return float(ground(x, y)) + DZ.get(k, 0.06)
        return float(ground(x, y)) + 0.06

    for name, x, y, rot in (
            ("furniture/bench", 428, 6096, 60),         # court by the garages, along the dirt path
            ("furniture/bench_iron", 536, 6121, 135),   # court NE of the garages, under the trees
            ("furniture/bench", 468, 6163, 250),        # beside the paved fragment of the shop strip
            ("furniture/picnic_table", 589, 6014, 40),  # restaurant terrace by the path
            ("furniture/picnic_table", 586, 6011, 40),
            ("furniture/bench", 590, 6013, 287),        # facing the restaurant door
    ):
        z = z_at(x, y)
        if z is not None and not R.in_lane(x, y, 0.5):
            yield name, x, y, z, rot, 1.0