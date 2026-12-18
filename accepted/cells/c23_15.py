"""c23_15 — Centre / Triaditsa: life in the courtyards behind the street frontages.

Worn gravel paths through the south, west, north and east yards, clothes lines
strung between wooden posts, little fenced garden plots with soil rows and a
tool shed, cafe terraces (round tables, chairs, parasols) by the Izbata 2
corner and by the Kratunite pavilion, wooden flower planters along the paved
plaza by the tram stop, a transformer hut by the service road, and benches,
bins and a picnic table under the mapped trees (place()).

Stands alone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import LineString, box
from ks import ground, rng, surfaces

CELL = "c23_15"

# ---- palette: muted, sun-faded --------------------------------------------------
WOOD = "#8a6a42"          # weathered brown slats
WOOD_G = "#6e5a3e"        # darker painted timber (fence posts, shed)
METAL = "#71777b"
METAL_D = "#3e4448"
CONC = "#a19d92"
ROOF_M = "#6a7076"        # grey sheet metal
CANVAS = "#b0a488"        # sun-bleached parasol canvas
CANVAS_R = "#a8695c"      # faded red canvas
CLOTH = ("#a8695c", "#5b7a94", "#d8d2c4", "#7a8a6a", "#b0a488", "#93a08c", "#c2b8a0")
GREENS = ("#5f7d4e", "#6d8a52", "#77874a", "#55704a")
FLOWERS = ("#9a5a48", "#b09a58", "#b8a8b0")
CHAIR = ("#7d8a92", "#8a6a42", "#5f7d4e", "#9a938a")

# ---- worn paths: centre lines, width --------------------------------------------
PATHS = (
    ("S", ((2898, 1402), (2902, 1420), (2905, 1438), (2912, 1455), (2922, 1463)), 2.4),
    ("W", ((2803, 1462), (2815, 1468), (2828, 1462), (2840, 1470), (2850, 1488)), 2.2),
    ("N", ((2874, 1554), (2881, 1538), (2888, 1524), (2894, 1510), (2899, 1498)), 2.0),
    ("E", ((2958, 1448), (2968, 1462), (2976, 1478), (2983, 1494)), 2.0),
)

# ---- fenced garden plots: centre x, centre y, w, h, tool shed --------------------
PLOTS = (
    (2890.0, 1412.0, 6.0, 5.0, False),
    (2812.0, 1486.0, 6.0, 5.0, False),
    (2834.0, 1454.0, 6.0, 5.0, True),
)

# ---- clothes lines: end a, end b --------------------------------------------------
LINES = (
    ((2893.5, 1423.0), (2899.5, 1426.5)),     # south yard, by the tree at 2898.9,1423
    ((2811.5, 1477.0), (2819.5, 1480.5)),     # west yard, by the tree at 2812.4,1478.5
)

# ---- cafe terraces ------------------------------------------------------------------
# (tables: (x, y, parasol?), outward direction in deg the terrace faces)
TERRACES = (
    (((2855.2, 1518.6, True), (2856.6, 1516.2, False)), 34.0),   # Izbata 2, quiet court side
    (((2991.5, 1465.0, True), (2993.6, 1463.4, False)), 227.0),   # Kratunite pavilion
)

# ---- plaza planters along the paved band, and the transformer hut --------------------
PLANTERS = ((2957.4, 1564.0), (2950.2, 1572.0), (2943.0, 1580.0))
TP = (2968.0, 1450.0, 148.0)                 # x, y, door direction (toward the street)


# ---- small helpers -------------------------------------------------------------------
def _open_ground(sf):
    """yard + grass: the soft ground my worn paths and plots may cover"""
    parts = [sf[k] for k in ("yard", "grass") if sf.get(k) is not None]
    return shapely.union_all(parts) if parts else None


def _clump(m, x, y, z, w, h, color):
    """two crossed double-sided quads: a leafy clump (copied style from ground/areas)"""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _lp(x, y, rot, u, v):
    """local (u, v) rotated by rot deg around (x, y) -> world (x, y)"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return (x + u * ca - v * sa, y + u * sa + v * ca)


# ---- worn gravel paths ----------------------------------------------------------------
def _path(m, open_g, pts, w, r):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=2).intersection(open_g)
    if g.is_empty:
        return
    m.drape("gravel", g, .08, 2)
    for _ in range(5):                                    # worn bare spots on the path
        p = line.interpolate(r.uniform(.05, .95) * line.length)
        patch = p.buffer(r.uniform(.7, 1.5)).intersection(g)
        if not patch.is_empty and patch.area > 1.5:
            m.drape("soil", patch, .10, 2)


# ---- clothes line ----------------------------------------------------------------------
def _clothesline(m, a, b, r):
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    posts = (a, mid, b)
    for x, y in posts:
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + 1.80)], .035, 6, WOOD)
    # wire: two sagging spans through the post tops
    wire = []
    for p0, p1 in ((a, mid), (mid, b)):
        z0, z1 = ground(*p0) + 1.76, ground(*p1) + 1.76
        for i in range(7):
            t = i / 6
            wire.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                         z0 + (z1 - z0) * t - .12 * math.sin(math.pi * t)))
    m.tube("metal_dark", wire, .006, 4, "#4a4f52")
    # fabric hanging from the wire, aligned with it
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    n = 5
    for k in range(n):
        t = (k + .5) / n + r.uniform(-.05, .05)
        if not (0.08 < t < 0.92):
            continue
        cw = r.uniform(.65, .95)                          # width along the wire
        cl = r.uniform(.95, 1.30)                         # hanging length
        # find the wire point at t (piecewise over the two spans)
        s = t * 2 * L
        if s <= L:
            p0, p1, z0, z1 = a, mid, ground(*a) + 1.76, ground(*mid) + 1.76
            u = s / L
        else:
            p0, p1, z0, z1 = mid, b, ground(*mid) + 1.76, ground(*b) + 1.76
            u = (s - L) / L
        x0, y0 = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
        zt = z0 + (z1 - z0) * u - .12 * math.sin(math.pi * u)
        x1, y1 = x0 + ux * cw, y0 + uy * cw
        sw = r.uniform(.05, .16) * (1 if k % 2 else -1)   # a breath of wind
        nx, ny = -uy, ux
        xb0, yb0 = x0 + nx * sw * .6, y0 + ny * sw * .6
        xb1, yb1 = x1 + nx * sw, y1 + ny * sw
        m.quad("fabric", (x0, y0, zt - .03), (x1, y1, zt - .03),
               (xb1, yb1, zt - .03 - cl), (xb0, yb0, zt - .03 - cl), r.choice(CLOTH))


# ---- fenced garden plot ----------------------------------------------------------------
def _plot(m, open_g, cx, cy, w, h, shed, r):
    rect = box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    g = rect.intersection(open_g)
    if g.is_empty:
        return
    # fence: square posts every <= 1.9 m, two rails through their tops
    corners = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
               (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    posts = []
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        n = max(1, round(math.dist(p, q) / 1.9))
        for k in range(n):
            t = k / n
            posts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    zs = [ground(x, y) for x, y in posts]
    for (x, y), z in zip(posts, zs):
        m.box("wood", (x, y, z + .62), (.07, .07, 1.24), 0, WOOD_G)
    for hz in (.50, .95):
        pts = [(x, y, z + hz) for (x, y), z in zip(posts, zs)]
        m.tube("wood", pts + [pts[0]], .022, 5, WOOD_G)
    # soil bed and rows of vegetables: low raised ridges with clumps on top
    m.drape("soil", g, .10, 4)
    sx, sy = (cx + w / 2 - 1.15, cy + h / 2 - .95) if shed else (0, 0)
    for row in (-1, 0, 1):
        ry = cy + row * h / 3.4
        x = cx - w / 2 + .75
        while x <= cx + w / 2 - 2.25:
            seg_x = x + .75
            x += 1.62
            if shed and abs(seg_x - sx) < 1.3 and abs(ry - sy) < 1.1:
                continue                                    # keep clear of the shed
            za, zb = ground(seg_x - .75, ry), ground(seg_x + .75, ry)
            zlo, zhi = min(za, zb), max(za, zb)
            m.box("grass", (seg_x, ry, (zlo + zhi) / 2 + .06),
                  (1.5, .52, zhi - zlo + .22), 0, r.choice(GREENS))
            for _ in range(3):                              # clumps sitting on the ridge
                jx, jy = seg_x + r.uniform(-.65, .65), ry + r.uniform(-.18, .18)
                jz = ground(jx, jy) + .17
                if r.random() < .2:
                    _clump(m, jx, jy, jz, r.uniform(.16, .26), r.uniform(.16, .26), r.choice(FLOWERS))
                else:
                    _clump(m, jx, jy, jz, r.uniform(.18, .30), r.uniform(.18, .30), r.choice(GREENS))
    if shed:
        _shed(m, cx + w / 2 - 1.15, cy + h / 2 - .95, ground(cx + w / 2 - 1.15, cy + h / 2 - .95) + .10, 12.0, r)


def _shed(m, x, y, z, rot, r):
    m.box("wood", (x, y, z + .92), (1.7, 1.3, 1.85), rot, WOOD_G)
    m.box("metal", (x, y, z + 1.89), (1.95, 1.55, .09), rot, ROOF_M)
    # door on the front (+u local)
    p0 = _lp(x, y, rot, .86, -.35); p1 = _lp(x, y, rot, .86, .35)
    m.quad("wood", (*p0, z + .02), (*p1, z + .02), (*p1, z + 1.62), (*p0, z + 1.62), "#5c4a34")


# ---- cafe terrace ------------------------------------------------------------------------
def _chair(m, x, y, z, rot, color):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def lp(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    m.box("plastic", (*lp(0, 0), z + .43), (.40, .40, .05), rot, color)
    m.box("plastic", (*lp(-.175, 0), z + .63), (.05, .40, .36), rot, color)
    for u in (-.16, .16):
        for v in (-.16, .16):
            px, py = lp(u, v)
            m.tube("metal", [(px, py, z), (px, py, z + .42)], .014, 5, METAL)


def _cafe_table(m, x, y, z):
    m.revolve("metal_dark", [(0, 0), (.23, 0), (.17, .03), (.05, .05), (0, .05)], (x, y, z), 10, METAL_D)
    m.tube("metal_dark", [(x, y, z + .02), (x, y, z + .73)], .028, 6, METAL_D)
    m.revolve("plastic", [(0, .72), (.42, .72), (.42, .755), (0, .755)], (x, y, z), 12, "#cfc8b8")


def _parasol(m, x, y, z, color):
    m.tube("wood", [(x, y, z), (x, y, z + 2.35)], .025, 6, WOOD)
    m.revolve("fabric", [(0, 2.34), (.12, 2.30), (.62, 2.14), (1.30, 1.90)], (x, y, z), 10, color)
    m.tube("metal_dark", [(x, y, z + 2.34), (x, y, z + 2.44)], .012, 5, METAL_D)


def _terrace(m, tables, outward, r):
    for x, y, has_par in tables:
        z = ground(x, y) + .06
        _cafe_table(m, x, y, z)
        for k, da in enumerate((-55.0, 0.0, 55.0)):
            a = math.radians(outward + da)
            cx, cy = x + .78 * math.cos(a), y + .78 * math.sin(a)
            if ground(cx, cy) < ground(x, y) - 1.0:      # never on a steep lip
                continue
            _chair(m, cx, cy, ground(cx, cy) + .06, math.degrees(a) + 180.0, r.choice(CHAIR))
        if has_par:
            _parasol(m, x, y, z, r.choice((CANVAS, CANVAS_R)))


# ---- plaza planter -------------------------------------------------------------------------
def _planter(m, x, y, rot, r):
    z = ground(x, y) + .13
    m.box("wood", (x, y, z + .25), (1.6, .7, .50), rot, WOOD)
    ring = [_lp(x, y, rot, u, v) for u, v in ((-.72, -.27), (.72, -.27), (.72, .27), (-.72, .27))]
    m.polygon("soil", ring, z + .52)
    for _ in range(8):
        jx, jy = _lp(x, y, rot, r.uniform(-.62, .62), r.uniform(-.2, .2))
        if r.random() < .16:
            _clump(m, jx, jy, z + .52, r.uniform(.2, .3), r.uniform(.14, .24), r.choice(FLOWERS))
        else:
            _clump(m, jx, jy, z + .52, r.uniform(.22, .36), r.uniform(.15, .26), r.choice(GREENS))


# ---- transformer hut (ТП) --------------------------------------------------------------------
def _tp(m, x, y, rot):
    z = ground(x, y) + .06                   # it stands on the yard edge
    m.box("concrete", (x, y, z + 1.05), (2.4, 1.7, 2.10), rot, CONC)
    m.box("metal", (x, y, z + 2.16), (2.62, 1.92, .12), rot, ROOF_M)
    # door on the front, two vent grilles on the sides near the top
    p0, p1 = _lp(x, y, rot, 1.21, -.42), _lp(x, y, rot, 1.21, .42)
    m.quad("metal_dark", (*p0, z + .02), (*p1, z + .02), (*p1, z + 1.92), (*p0, z + 1.92), "#565e60")
    for s in (-1, 1):
        q0, q1 = _lp(x, y, rot, -.6, s * .86), _lp(x, y, rot, .6, s * .86)
        m.quad("metal_dark", (*q0, z + 1.55), (*q1, z + 1.55), (*q1, z + 1.90), (*q0, z + 1.90), "#4a5052")


# =================================================================================================
def build(cell, m, lod):
    if lod:                                  # far levels: nothing but the buildings
        return
    r = rng(CELL, "court")
    sf = surfaces(cell)
    open_g = _open_ground(sf)
    for name, pts, w in PATHS:
        _path(m, open_g, pts, w, r)
    for a, b in LINES:
        _clothesline(m, a, b, r)
    for cx, cy, w, h, shed in PLOTS:
        _plot(m, open_g, cx, cy, w, h, shed, r)
    for tables, outward in TERRACES:
        _terrace(m, tables, outward, r)
    for x, y in PLANTERS:
        _planter(m, x, y, 42.0 + r.uniform(-4, 4), r)
    _tp(m, *TP)


def place(cell):
    """benches under the mapped trees, bins by the plaza benches, a picnic table on the grass"""
    g = ground
    yield "furniture/bench_iron", 2874.3, 1554.5, g(2874.3, 1554.5) + .13, -68.0, 1.0
    yield "furniture/bench", 2891.5, 1517.2, g(2891.5, 1517.2) + .06, 117.0, 1.0
    yield "furniture/bench", 2901.2, 1444.8, g(2901.2, 1444.8) + .06, 42.0, 1.0
    yield "furniture/bench", 2946.0, 1576.0, g(2946.0, 1576.0) + .13, 40.0, 1.0
    yield "furniture/bench_iron", 2938.5, 1584.5, g(2938.5, 1584.5) + .13, 40.0, 1.0
    yield "furniture/bench", 2972.0, 1498.0, g(2972.0, 1498.0) + .06, 37.0, 1.0
    yield "furniture/bench", 2821.5, 1474.5, g(2821.5, 1474.5) + .06, -56.0, 1.0
    yield "furniture/bench_iron", 2895.5, 1432.0, g(2895.5, 1432.0) + .06, -72.0, 1.0
    yield "furniture/bench", 2988.0, 1468.0, g(2988.0, 1468.0) + .06, -40.0, 1.0
    yield "furniture/bin_steel", 2944.0, 1577.5, g(2944.0, 1577.5) + .13, 0.0, 1.0
    yield "furniture/bin_steel", 2936.5, 1586.0, g(2936.5, 1586.0) + .13, 0.0, 1.0
    yield "furniture/picnic_table", 2917.0, 1463.0, g(2917.0, 1463.0) + .06, 20.0, 1.0