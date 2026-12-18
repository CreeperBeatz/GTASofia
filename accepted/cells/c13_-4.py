"""Cell c13_-4 (Manastirski livadi north): the worn court between бл.97 and the
Чешмеджиев row, aprons at the block entrances, the hoarding of the bare construction
plot east of Чешмеджиев with two material piles, and clothes lines in the house
yards.  The hoarding opens wherever a road runs through it."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

PAVE_Z = 0.13      # worn slab ribbon, same height as the mapped pavements
APRON_Z = 0.13
FENCE_H = 2.05     # hoarding panels
FENCE_W = 3.0      # one panel along the line

MOUNDS = [         # x, y, radius, height, material, tint
    (955.0, -2315.0, 2.2, 1.1, "gravel", "#c2b8a2"),
    (944.0, -2330.0, 1.5, 0.8, "sand", "#cfc0a0"),
]

PATHS = [
    # court between бл.97 and бл.Ч48Б, then on to the Ч48Б door
    ([(866.0, -2332.0), (880.0, -2336.0), (895.0, -2340.0), (908.0, -2345.0), (916.0, -2344.0)],
     2.0, "paving_slab", "#c6c2b8"),
    # link from the court to the mapped path by бл.136А
    ([(975.0, -2290.0), (985.0, -2292.0), (994.0, -2289.0)], 1.8, "paving_slab", "#c9c5bb"),
]

APRONS = [
    (830, -2336, 862, -2332),    # бл.97 south door
    (908, -2346, 928, -2342),    # Ч48Б north door, between building and road
    (960, -2392, 982, -2388),    # Ч50 south
    (974, -2347, 978.5, -2337),  # Т42 west door
    (984.5, -2332, 988, -2322),  # Ч29 east side
]

CLOTHESLINES = [
    ((862.0, -2281.0), (855.7, -2279.3)),   # yard of Айер / Чешмеджиев 36
    ((892.0, -2246.0), (887.8, -2241.8)),   # yard by Чешмеджиев 28
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
HOARD = ("#66787f", "#7b8a7e", "#8b8f93", "#9a9288")     # faded site hoarding blues/greens

SFDZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "yard": .06, "grass": .06,
        "wood": .06, "bare": .05, "soil": .05, "gravel": .04, "parking": .0, "carriageway": .0}


def _sur(cell):
    s = getattr(_sur, "c", None)
    if s is None or s[0] != cell:
        _sur.c = (cell, surfaces(cell))
    return _sur.c[1]


def _z(cell, x, y, dflt=.06):
    for k, dz in SFDZ.items():
        g = _sur(cell).get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + dflt


def _foot(cell):
    f = getattr(_foot, "c", None)
    bx = D.cells[cell]["bounds"]
    near = shapely.box(bx[0] - 5, bx[1] - 5, bx[2] + 5, bx[3] + 5)
    if f is None or f[0] != cell:
        _foot.c = (cell, [Polygon(b.ring) for b in D.buildings
                          if Polygon(b.ring).intersects(near)])
    return _foot.c[1]


def _free(cell, x, y):
    if RO.in_lane(x, y, .4):
        return False
    p = Point(x, y)
    return not any(g.covers(p) for g in _foot(cell))


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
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
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                    g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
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


def _site_fence(m, ring, bx, r, fine):
    """Hoarding panels around a construction plot; gaps where a lane runs through."""
    line = LineString(list(ring) + [ring[0]])
    inside = sbox(bx[0] + 1.0, bx[1] + 1.0, bx[2] - 1.0, bx[3] - 1.0)
    n = max(4, int(line.length / FENCE_W))
    for i in range(n):
        a = line.interpolate(i / n * line.length)
        b = line.interpolate((i + 1) / n * line.length)
        cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
        if not inside.covers(Point(cx, cy)):
            continue
        if any(RO.in_lane(px, py, 0.8) for px, py in ((a.x, a.y), (cx, cy), (b.x, b.y))):
            continue          # a gate where a road runs through or past the panel
        seg = math.hypot(b.x - a.x, b.y - a.y)
        if seg < 0.4:
            continue
        rot = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        gz = ground(cx, cy)
        col = HOARD[(i + r.randrange(4)) % 4]
        if fine:
            m.box("metal", (cx, cy, gz + FENCE_H / 2), (seg - 0.06, 0.06, FENCE_H), rot, col)
            m.box("metal_dark", (cx, cy, gz + FENCE_H + 0.03), (seg - 0.06, 0.10, 0.06), rot, "#6d7276")
        else:
            m.quad("flat", (a.x, a.y, gz), (b.x, b.y, gz),
                   (b.x, b.y, gz + FENCE_H), (a.x, a.y, gz + FENCE_H), col)


def _mound(m, x, y, rad, h, mat, col):
    m.revolve(mat, [(0.0, 0.0), (rad, 0.0), (rad * 0.5, h * 0.8), (0.0, h)],
              (x, y, ground(x, y) - 0.05), 10, col, False)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "site")
    bx = D.cells[cell]["bounds"]
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=construction":
            continue
        g = Polygon(a["ring"]).intersection(sbox(*bx))
        if g.is_empty or g.area < 60:
            continue
        ring = list(g.exterior.coords)
        _site_fence(m, ring, bx, r, fine)
    if fine:
        for (x0, y0, x1, y1) in APRONS:
            m.drape("concrete", shapely.box(x0, y0, x1, y1), APRON_Z, 8, "#a9a59d")
        for (x, y, rad, h, mat, col) in MOUNDS:
            _mound(m, x, y, rad, h, mat, col)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 862.0, -2389.0, 0),     # willow row by the culverted stream
        ("furniture/bin_steel", 868.0, -2331.0, 0),      # бл.97 court side
        ("furniture/bin_stone", 902.0, -2350.0, 0),      # Ч48Б court
        ("furniture/bollard", 866.5, -2333.5, 0),        # head of the court path
        ("furniture/bollard", 916.0, -2344.5, 0),        # foot of the court path
        ("furniture/bench", 988.0, -2289.0, 260),        # by the бл.136А link
    ):
        if not _free(cell, x, y):
            continue
        yield n, x, y, _z(cell, x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()