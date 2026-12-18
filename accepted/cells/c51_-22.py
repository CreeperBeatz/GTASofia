"""Cell c51_-22 (Gorublyane south-west slopes): the lone farmhouse on the
wooded hillside.  The house archetype gives it no door (its walls are too short
for three bays), so the cell adds the entrance: frame, leaf, porch canopy and
steps on the south wall.  Around it: a worn gravel spur to the dusty ground SE
of the house, a yard of wire fence on steel T-posts, a clothes line, raised
vegetable beds, a roofed wood pile and a carport with an old VAZ under it.
Nothing tall near a carriageway; the only mapped road is far SW of the cell."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng
from ks.mesh import Wall

PAVE_Z = 0.13        # concrete stoop / slabs above terrain
UNPAVE_Z = 0.02      # worn gravel over the 0.06-ish grass colouring

# worn gravel: house stoop -> the trampled ground south-east of the house
PATH = [(8483.5, -5853.6), (8486.0, -5856.2), (8490.0, -5858.8), (8495.0, -5860.8), (8500.5, -5862.3)]
# spur from the carport yard joining the same track
SPUR = [(8477.8, -5855.4), (8481.0, -5857.2), (8485.0, -5858.2), (8489.0, -5858.9)]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# yard wire fence: south then east of the house, gate gap where the path leaves
FENCE = [
    ((8477.0, -5855.6), (8484.6, -5856.9)),
    ((8487.4, -5857.2), (8490.2, -5857.0)),
    ((8490.6, -5856.6), (8492.0, -5846.0)),
]

CLOTHESLINE = ((8479.9, -5849.3), (8476.6, -5850.9))
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0")

# vegetable beds east of the fence: (x0, y0) of each 4.2 x 1.15 bed
BEDS = [(8493.0, -5855.4), (8493.0, -5853.6), (8493.0, -5851.8)]

CARPORT = (8477.5, -5853.5)          # centre; 4.4 x 3.2 m, ridge along x
WOODPILE = (8477.0, -5847.0)         # centre of the log stack


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _wirefence(m, a, b, r):
    """Steel T-posts with three strands of barbed wire, slight sag between them."""
    L = math.dist(a, b)
    if L < 2.0:
        return
    n = max(2, int(round(L / 2.6)))
    tops = []
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        gz = ground(x, y)
        m.tube("metal_dark", [(x, y, gz - 0.05), (x, y, gz + 1.42)], 0.045, 6, "#6e675e")
        m.tube("metal_dark", [(x - 0.16, y, gz + 1.36), (x + 0.16, y, gz + 1.36)], 0.02, 4, "#6e675e")
        tops.append((x, y, gz))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = tops[i], tops[i + 1]
        for h in (0.45, 0.85, 1.25):
            pts = []
            for k in range(5):
                t = k / 4
                pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                            z0 + (z1 - z0) * t + h - 0.07 * math.sin(math.pi * t)))
            m.tube("metal_dark", pts, 0.012, 4, "#7a736a")


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _entrance(m, r):
    """Door, frame, porch canopy and steps on the south wall of m2848414151.
    The house archetype skips the door when the wall fits fewer than 3 bays."""
    p, q = (8480.1, -5851.5), (8487.2, -5853.2)          # south wall, CCW
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    gz = ground(mx, my)
    w = Wall(p, q, gz - 0.7, gz + 2.6)
    du = w.L / 2
    # concrete surround covering the plinth band at the door
    m.block("concrete", w, du - 0.62, 0.02, 1.24, 2.42, 0.0, 0.07, "#b3afa5")
    # door leaf, 3 cm out from the wall face
    m.panel("door", w, du - 0.45, 0.18, 0.9, 2.06, 0.03, r.choice(["#4a3a2c", "#5c4433", "#3f4a52"]))
    m.block("metal_dark", w, du + 0.3, 1.05, 0.16, 0.05, 0.03, 0.06, "#5d564d")     # handle plate
    # porch canopy on two wooden posts
    m.block("concrete", w, du - 0.78, 2.44, 1.56, 0.12, 0.0, 0.95, "#b5b1a8")
    for a in (du - 0.66, du + 0.66):
        x, y, z = w.at(a, 0, 0.82)                        # z = w.z0, below the grade
        gzp = ground(x, y)
        m.box("wood", (x, y, (gzp + z + 2.44) / 2), (0.09, 0.09, z + 2.44 - gzp), w.angle, "#8d7d64")
    # two concrete steps down to the yard
    for k, (nn, wd) in enumerate(((0.5, 1.5), (0.95, 1.7))):
        x, y, z = w.at(du, 0, nn)
        gzs = ground(x, y)
        m.box("concrete", (x, y, gzs + 0.10 - 0.17 * k), (wd, 0.42, 0.16), w.angle, "#aaa69d")


def _carport(m, r):
    cx, cy = CARPORT
    gz = ground(cx, cy)
    hw, hh = 2.2, 1.6                      # half size
    ze, zr = gz + 2.42, gz + 2.72          # eaves / ridge
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * (hw - 0.15), cy + sy * (hh - 0.15)
            g = ground(x, y)
            m.box("wood", (x, y, (g + ze) / 2), (0.12, 0.12, ze - g), 0, "#8d7d64")
    m.tube("wood", [(cx - hw, cy, zr), (cx + hw, cy, zr)], 0.07, 6, "#7d6e56")
    col = r.choice(("#8f9a9d", "#9a938a"))
    for sy in (-1, 1):                     # two roof slopes, each with an underside
        ye, yi = cy + sy * hh, cy
        m.quad("roof_metal", (cx - hw - 0.25, ye, ze), (cx + hw + 0.25, ye, ze),
               (cx + hw + 0.25, yi, zr), (cx - hw - 0.25, yi, zr), col)
        m.quad("roof_metal", (cx - hw - 0.25, yi, zr - 0.05), (cx + hw + 0.25, yi, zr - 0.05),
               (cx + hw + 0.25, ye, ze - 0.05), (cx - hw - 0.25, ye, ze - 0.05), col)


def _woodpile(m, r):
    cx, cy = WOODPILE
    gz = ground(cx, cy)
    for k, n in enumerate((5, 4, 3)):                     # stacked layers, logs along x
        for i in range(n):
            y = cy + (i - (n - 1) / 2) * 0.245
            z = gz + 0.12 + 0.21 * k
            m.tube("wood", [(cx - 1.1, y, z), (cx + 1.1, y, z)], 0.115, 7, r.choice(["#8d7d64", "#7d6e56", "#9a8a6e"]))
    for sx in (-1, 1):                                    # roof on two posts
        x = cx + sx * 1.0
        g = ground(x, cy)
        m.box("wood", (x, cy, (g + gz + 1.62) / 2), (0.1, 0.1, gz + 1.62 - g), 0, "#7d6e56")
    m.quad("roof_metal", (cx - 1.25, cy - 0.75, gz + 1.5), (cx + 1.25, cy - 0.75, gz + 1.5),
           (cx + 1.25, cy + 0.75, gz + 1.78), (cx - 1.25, cy + 0.75, gz + 1.78), "#8f9a9d")
    m.quad("roof_metal", (cx - 1.25, cy + 0.75, gz + 1.73), (cx + 1.25, cy + 0.75, gz + 1.73),
           (cx + 1.25, cy - 0.75, gz + 1.45), (cx - 1.25, cy - 0.75, gz + 1.45), "#869093")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, PATH, 2.0, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    _ribbon(m, SPUR, 1.6, "gravel", "#c6bca6", UNPAVE_Z, step, r, fine, DIRT_DARK)
    if not fine:
        return
    _entrance(m, r)
    for a, b in FENCE:
        _wirefence(m, a, b, r)
    _clothesline(m, *CLOTHESLINE, r)
    for x0, y0 in BEDS:                                   # raised soil beds with boards
        g = shapely.box(x0, y0, x0 + 4.2, y0 + 1.15)
        m.drape("soil", g, 0.05, 2, "#6f5d4a")
        for yy in (y0 - 0.06, y0 + 1.15):
            m.box("wood", (x0 + 2.1, yy, ground(x0 + 2.1, yy) + 0.1), (4.32, 0.09, 0.22), 0, "#8d7d64")
    _carport(m, r)
    _woodpile(m, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    cx, cy = CARPORT
    yield "vehicles/vaz", cx + 0.1, cy - 0.1, ground(cx, cy), 4 + r.uniform(-4, 4), 1.0