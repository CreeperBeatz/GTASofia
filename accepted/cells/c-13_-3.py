"""Cell c-13_-3 (Knyazhevo north-east, the slope under the boulevard): the village
lane of the southern row of houses, gravel driveways from Полк. Стойно Бачийски and
the service track to the front doors, two clothes lines in the courts and small
washed-out garden patches.  Everything is cut away from asphalt and building
footprints so nothing stands in a traffic lane or inside a house."""
import math
import shapely
from shapely.geometry import LineString, Polygon
from ks import D, ground, rng, surfaces

GRAVEL_Z = 0.10       # worn gravel on top of the 0.06 grass
CONC_Z = 0.12         # concrete pour at a door, a touch above the gravel
STEP0, STEP1 = 4, 16

# gravel driveways: (quadrilateral from the house edge to the road edge)
APRONS = [
    [(-4381.8, -2141.1), (-4385.6, -2139.2), (-4384.3, -2136.5), (-4380.4, -2138.4)],   # w177092036, Bachiyiski 75
    [(-4365.9, -2134.4), (-4371.9, -2130.3), (-4370.2, -2127.8), (-4364.2, -2131.9)],   # w177092034, 73
    [(-4347.6, -2122.2), (-4354.3, -2118.7), (-4352.9, -2116.1), (-4346.2, -2119.6)],   # w177092038, 71
    [(-4370.2, -2192.9), (-4367.5, -2193.2), (-4367.8, -2196.2), (-4370.5, -2195.9)],   # w444664408, Voyvoda Mogila 88
    [(-4221.0, -2183.6), (-4215.4, -2184.4), (-4215.9, -2187.4), (-4221.4, -2186.5)],   # w444664458, by the service track
]

# the village lane of the southern row: west stub, spur round the hostel, east pair
LANES = [
    ([(-4363.5, -2193.0), (-4352.0, -2192.0), (-4340.0, -2192.0), (-4330.0, -2195.0), (-4325.0, -2197.0)], 2.2),
    ([(-4325.0, -2197.0), (-4314.0, -2188.0), (-4302.0, -2183.0), (-4290.0, -2172.0), (-4276.0, -2170.0),
      (-4262.0, -2173.0), (-4253.0, -2176.0)], 2.2),
    ([(-4253.0, -2176.0), (-4247.0, -2186.0), (-4243.0, -2189.0), (-4233.0, -2190.0), (-4226.0, -2189.0)], 2.0),
]

# clothes lines: (p0, p1) in open ground between the houses
CLOTHESLINES = [
    ((-4372.5, -2186.5), (-4366.5, -2183.5)),
    ((-4233.0, -2186.0), (-4227.0, -2183.0)),
]

# small kitchen gardens by the lane, washed rectangles of bare soil
GARDENS = [
    [(-4356.0, -2196.5), (-4351.0, -2196.5), (-4351.0, -2193.5), (-4356.0, -2193.5)],
    [(-4344.0, -2196.5), (-4339.0, -2196.5), (-4339.0, -2193.5), (-4344.0, -2193.5)],
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _cut(g, lane, hs):
    """Nothing on the asphalt, nothing inside a wall."""
    if lane is not None and not lane.is_empty:
        g = g.difference(lane)
    return g.difference(hs)


def _drop(m, g, mat, dz, step, tint):
    if g.is_empty:
        return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area < 0.3:
            continue
        m.drape(mat, p, dz, step, tint)


def _ribbon(m, pts, w, mat, dz, step, r, fine, lane, hs, cols):
    g = _cut(LineString(pts).buffer(w / 2, cap_style=1, join_style=1), lane, hs)
    _drop(m, g, mat, dz, step, "#c3b9a3")
    if not fine:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(cols))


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
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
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
            m.quad("fabric", (top0[0] + ox, top0[1] + oy, top0[2]), (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]), (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "lane")
    step = STEP0 if lod == 0 else STEP1
    fine = lod == 0
    sf = surfaces(cell)
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = sf.get("carriageway")
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    for q in APRONS:
        g = _cut(Polygon(q), lane, hs)
        _drop(m, g, "gravel", GRAVEL_Z, step, "#c6bca6")
        if fine:
            for _ in range(2):
                cx = r.uniform(min(p[0] for p in q), max(p[0] for p in q))
                cy = r.uniform(min(p[1] for p in q), max(p[1] for p in q))
                s = r.uniform(0.3, 0.7)
                poly = shapely.Polygon([(cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7),
                                        (cx + s, cy + s * 0.7), (cx - s, cy + s * 0.7)]).intersection(g)
                if not poly.is_empty and poly.area > 0.3:
                    m.drape("concrete", poly, GRAVEL_Z + 0.02, 2, r.choice(("#9b968c", "#b4afa5")))
    for pts, w in LANES:
        _ribbon(m, pts, w, "gravel", GRAVEL_Z, step, r, fine, lane, hs, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for q in GARDENS:
            _drop(m, _cut(Polygon(q), lane, hs), "soil", 0.08, step, "#a3906f")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -4358.0, -2188.0, 15),     # head of the village lane
        ("furniture/bin_steel", -4296.0, -2176.0, 200),    # by the hostel door, north side
        ("furniture/postbox", -4360.5, -2137.0, 250),      # Bachiyiski 73-75
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 1.0