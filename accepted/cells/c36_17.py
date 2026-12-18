# c36_17 -Poduyaane: the panel estate of kv. Podуane (bl. 1-4) with its courtyard
# gardens, the school block with the courts, and the old house street Kutlovitsa.
#
#   build(cell, m, lod) -> None   (lod 0 details only)
#   place(cell) -> props          (benches, play equipment, bike racks, bins)
# Self-contained: no imports from other gen/cells files.
import math

from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c36_17"

# ---- sizes (m)
PATH_W = 1.8          # worn path through the courtyard grass
SPUR_W = 1.4          # spur to a staircase entrance
SCHOOL_W = 2.4        # schoolyard paved path
PATH_DZ = 0.125      # worn soil path stands a little above the grass drape (jitter)
PAV_DZ = 0.15         # paving above the terrain
STEP = 2.5            # drape step along the paths
SOIL = "#e5ddcd"      # worn dirt path, near-natural soil colour (tints only darken)
POLE_H = 2.4          # clothes-line posts
WIRE_R = 0.008
FENCE_H = 0.95        # low wire fence of the community plots


def _clip(g):
    return g.intersection(cell_box(CELL)) if g is not None and not g.is_empty else None


def _ribbon(m, mat, pts, width, dz, color=None):
    """A worn path: quads draped on the terrain along a polyline."""
    line = LineString(pts)
    n = max(1, int(line.length / STEP))
    ps = [line.interpolate(line.length * t / n) for t in range(n + 1)]
    for a, b in zip(ps, ps[1:]):
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy) or 1e-9
        nx, ny = -dy / L * width / 2, dx / L * width / 2
        za = ground(a.x, a.y) + dz
        zb = ground(b.x, b.y) + dz
        m.quad(mat, (a.x - nx, a.y - ny, za), (b.x - nx, b.y - ny, zb),
               (b.x + nx, b.y + ny, zb), (a.x + nx, a.y + ny, za), color)


def _path(m, pts, width=PATH_W, dz=PATH_DZ, color=SOIL):
    g = _clip(unary_union([LineString(pts).buffer(width / 2, cap_style=2)]))
    # cheap: just drape ribbons, they are thin enough to not need a clip of their own
    if g is None:
        return
    line = LineString(pts)
    if line.length < 1:
        return
    _ribbon(m, "soil", pts, width, dz, color)


def _clothesline(m, x, y, ang, L=8.0, n_wash=4):
    """Two steel posts, two wires, a few pieces of washing: every Sofia panel yard."""
    r = rng(x, y, "clothesline")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(x, y)
    def P(u, v):
        return (x + ca * u - sa * 0, y + sa * u, z + v)
    for u in (-L / 2, L / 2):
        px, py = x + ca * u, y + sa * u
        gz = ground(px, py)
        m.tube("metal", [(px, py, gz), (px, py, gz + POLE_H)], 0.035, 5, "#8f9294")
    for v in (POLE_H - 0.15, POLE_H - 0.75):
        a = (x - ca * L / 2, y - sa * L / 2, z + v)
        b = (x + ca * L / 2, y + sa * L / 2, z + v)
        m.tube("metal", [a, b], WIRE_R, 4, "#6f7274")
    COLS = ["#e8e6e0", "#7d94ad", "#b0524a", "#c9c3a8", "#5f6e5a", "#d9d2c0"]
    for k in range(n_wash):
        u = -L / 2 + (k + 0.7) * L / (n_wash + 0.4) + r.uniform(-0.3, 0.3)
        w = r.uniform(0.55, 0.95)
        h = r.uniform(0.7, 1.15)
        v = POLE_H - 0.15
        px, py = x + ca * u, y + sa * u
        m.quad("fabric", (px - ca * w / 2, py - sa * w / 2, z + v),
               (px + ca * w / 2, py + sa * w / 2, z + v),
               (px + ca * w / 2 - sa * 0.04, py + sa * w / 2 + ca * 0.04, z + v - h),
               (px - ca * w / 2 - sa * 0.04, py - sa * w / 2 + ca * 0.04, z + v - h),
               r.choice(COLS))


def _plot(m, x, y, w, h, ang=0.0):
    """One small community garden plot: soil bed, low wire fence on posts."""
    r = rng(x, y, "plot")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(x, y)
    def P(u, v):
        return (x + ca * u - sa * v, y + sa * u + ca * v, z)
    ring = [P(-w / 2, -h / 2)[:2], P(w / 2, -h / 2)[:2], P(w / 2, h / 2)[:2], P(-w / 2, h / 2)[:2]]
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + 0.13)
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    for u, v in corners:
        px, py, _ = P(u, v)
        gz = ground(px, py)
        m.tube("wood", [(px, py, gz), (px, py, gz + FENCE_H)], 0.03, 5, "#8a7a5e")
    for a in range(4):
        u0, v0 = corners[a]
        u1, v1 = corners[(a + 1) % 4]
        for v in (0.32, 0.62, FENCE_H - 0.05):
            p0, p1 = P(u0, v0), P(u1, v1)
            m.tube("metal", [(p0[0], p0[1], z + v), (p1[0], p1[1], z + v)], 0.010, 4, "#77797b")
    # a few dry-grass / flower patches inside some plots (no boxy shrubs up close)
    if r.random() < 0.7:
        for _ in range(3):
            u, v = r.uniform(-w / 2 + 0.5, w / 2 - 0.5), r.uniform(-h / 2 + 0.5, h / 2 - 0.5)
            px, py, pz = P(u, v)
            m.quad("flat", (px - 0.25, py - 0.25, pz + 0.11), (px + 0.25, py - 0.25, pz + 0.11),
                   (px + 0.25, py + 0.25, pz + 0.11), (px - 0.25, py + 0.25, pz + 0.11),
                   r.choice(["#7a8a52", "#9a9a62", "#6e7f4e"]))


def _transformer(m, x, y):
    """Grey-green concrete substation hut with a lid and louvre vents."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.1), (2.2, 1.5, 2.2), 12, "#9aa08c")
    m.box("concrete", (x, y, z + 2.28), (2.45, 1.75, 0.16), 12, "#8b9180")
    for k in (-0.5, 0.5):
        m.quad("metal_dark", (x - 0.5 + k * 0.2, y - 0.755, z + 0.55), (x + 0.5 + k * 0.2, y - 0.755, z + 0.55),
               (x + 0.5 + k * 0.2, y - 0.755, z + 1.35), (x - 0.5 + k * 0.2, y - 0.755, z + 1.35), "#3f423f")


def build(cell, m, lod):
    if lod:
        return
    # ---- worn paths in the two courtyard gardens between bl.4-3 and bl.3-2
    _path(m, [(5401, 1854), (5420, 1855), (5449, 1853.5)])          # garden 2, east-west
    for x0, x1 in ((5404, 5404), (5416, 5416), (5433, 5433), (5443, 5443)):
        _path(m, [(x0, 1854), (x1, 1832.5)], SPUR_W)                # north spurs to bl.4
    for x0 in (5408, 5424, 5438):
        _path(m, [(x0, 1855), (x0, 1867.5)], SPUR_W)                # south spurs to bl.3
    _path(m, [(5401, 1906), (5422, 1906.5), (5448, 1905)])          # garden 1, east-west
    for x0 in (5406, 5420, 5436):
        _path(m, [(x0, 1906.3), (x0, 1879)], SPUR_W)                # north to bl.3
    for x0 in (5409, 5428, 5441):
        _path(m, [(x0, 1906.5), (x0, 1926.5)], SPUR_W)              # south to bl.2
    _path(m, [(5422, 1906.5), (5424, 1930), (5427, 1951)], 1.6)     # on to the playground
    # from the playground to the Dragovitsa 15 shop
    _path(m, [(5420, 1952), (5412, 1956), (5409, 1960)], 1.4)

    # ---- school yard: paved path from the steps landing, past the south wing
    _ribbon(m, "paving_slab", [(5492, 1914), (5510, 1914.5), (5532, 1915), (5556, 1915.5)],
            SCHOOL_W, PAV_DZ + 0.02, "#c9c5bb")
    # spur north between the south wing and the basketball courts, 2 cm lower than
    # the main path so the two never fight in the same plane
    _ribbon(m, "paving_slab", [(5530, 1915), (5530, 1930), (5528, 1946)], 1.6, PAV_DZ, "#c4c0b6")

    # ---- clothes lines in the garden by the playground, one behind the garages
    _clothesline(m, 5404.5, 1917, 8, 7.0)
    _clothesline(m, 5414, 1919.5, -5, 6.0, 3)
    _clothesline(m, 5409, 1845.5, 3, 5.0, 4)
    if not R.in_lane(5588, 1943):                      # Kutlovitsa front yard
        _clothesline(m, 5588, 1943, 75, 6.0, 3)

    # ---- community garden plots between the courtyard paths
    _plot(m, 5416, 1861.5, 5.5, 5.5, 0)
    _plot(m, 5431, 1861.5, 5.5, 5.5, 0)
    _plot(m, 5425, 1846, 6.0, 4.5, 0)

    # ---- substation hut at the north end of the estate
    _transformer(m, 5444, 1977)


# ===============================================================================
#  props
# ===============================================================================
_DZ = {"yard": 0.06, "grass": 0.06, "playground": 0.06, "pitch": 0.02, "parking": 0.0,
       "pavement": 0.13, "path_paved": 0.13, "steps": 0.13, "bare": 0.02, "industrial": 0.02}


def _site(cell):
    S = surfaces(cell)
    blds = [b.poly() for b in D.buildings if b["cell"] == cell]
    cb = cell_box(cell)

    def ok(x, y):
        if not cb.contains(Point(x, y)) or R.in_lane(x, y, 0.2):
            return None
        p = Point(x, y)
        if any(b.contains(p) for b in blds):
            return None
        dz = 0.02
        for k, v in _DZ.items():
            g = S.get(k)
            if g is not None and g.contains(p):
                dz = v
                break
        return ground(x, y) + dz
    return ok


def place(cell):
    ok = _site(cell)
    items = [
        # play equipment inside the mapped playground east of bl. 1
        ("furniture/swing", 5421.5, 1956.0, 25, 1.0),
        ("furniture/slide", 5429.5, 1957.5, 200, 1.0),
        ("furniture/climbing_frame", 5433.0, 1966.5, 90, 1.0),
        ("furniture/seesaw", 5423.5, 1965.0, 10, 1.0),
        # benches under the trees of the estate courtyards, facing the entrances
        ("furniture/bench", 5406.5, 1852.8, 90, 1.0),
        ("furniture/bench_iron", 5431.5, 1857.5, 270, 1.0),
        ("furniture/bench", 5411.0, 1903.8, 90, 1.0),
        ("furniture/bench_iron", 5440.0, 1908.5, 270, 1.0),
        ("furniture/bench_flat", 5417.5, 1949.5, 180, 1.0),
        # school yard: along the paved path
        ("furniture/bench", 5514.0, 1917.5, 270, 1.0),
        ("furniture/bench_iron", 5536.0, 1918.0, 270, 1.0),
        ("furniture/bike_rack", 5540.5, 1917.0, 0, 1.0),
        ("furniture/bike_rack", 5537.5, 1917.0, 0, 1.0),
        ("furniture/bike_rack", 5524.5, 1948.0, 15, 1.0),
        # bins where people actually drop things
        ("furniture/bin_steel", 5543.5, 1916.5, 0, 1.0),
        ("furniture/bin_stone", 5415.8, 1952.8, 0, 1.0),
        ("furniture/bin_steel", 5445.5, 1905.5, 0, 1.0),
        # a table by the Dragovitsa 15 shop
        ("furniture/picnic_table", 5412.0, 1962.5, 30, 1.0),
    ]
    for name, x, y, rot, sc in items:
        z = ok(x, y)
        if z is None:
            continue
        yield name, x, y, round(z, 2), rot, sc