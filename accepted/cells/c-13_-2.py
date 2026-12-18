"""Cell c-13_-2 (Knyazhevo north-east, the wooded pocket by Поточе): a worn dirt
track from the residential street into the clearing of houses, its spur up from
the old rail crossing, gravel aprons at the two sheds and the 1925 house, and the
crossbuck the level crossing of the private track is missing.  Surfaces are cut
away from asphalt and building footprints."""
import math
import shapely
from shapely.geometry import LineString, Polygon
from ks import D, ground, rng, surfaces

GRAVEL_Z = 0.10       # worn dirt on top of the 0.06 grass / wood floor
STEP0, STEP1 = 4, 16

# the track into the clearing: from Поточе past the houses, round the west side
TRACK = [(-4221.0, -1930.0), (-4228.0, -1929.0), (-4236.0, -1926.0), (-4246.0, -1925.0),
         (-4256.0, -1927.0), (-4262.0, -1932.0), (-4266.0, -1940.0), (-4269.0, -1948.0),
         (-4272.0, -1956.0), (-4276.0, -1962.0), (-4278.0, -1968.0), (-4274.0, -1975.0),
         (-4268.0, -1980.0)]
# spur from the old crossing track up to the clearing
SPUR = [(-4262.0, -1884.0), (-4262.0, -1895.0), (-4260.0, -1905.0), (-4259.0, -1915.0), (-4259.0, -1926.0)]

# gravel aprons at the sheds and the old house
APRONS = [
    [(-4211.2, -1937.6), (-4215.9, -1938.7), (-4216.6, -1935.8), (-4211.8, -1934.7)],   # m1579118061
    [(-4207.2, -1875.0), (-4204.2, -1875.0), (-4204.2, -1873.6), (-4207.2, -1873.6)],   # w442491594
    [(-4269.5, -1949.5), (-4273.5, -1948.5), (-4272.5, -1945.5), (-4268.5, -1946.5)],   # w442491674, 1925
]

# level crossing at (-4256,-1834): the track crosses the rail, nothing marks it
CROSSBUCK = (-4254.3, -1832.6)
CB_ROT = 16.7          # angle of the track, the board faces along it

# houses on the slope: tall blank concrete plinths, so a worn gravel band hugs
# each base - a maintenance path the plinth rises out of
PLINTH = ["w442491604", "w442491636", "w442491674"]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _cut(g, lane, hs):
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


def _ribbon(m, pts, w, step, r, fine, lane, hs, cols):
    g = _cut(LineString(pts).buffer(w / 2, cap_style=1, join_style=1), lane, hs)
    _drop(m, g, "gravel", GRAVEL_Z, step, "#c3b9a3")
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
        m.drape("gravel", poly, GRAVEL_Z + 0.02, 2, r.choice(cols))


def _crossbuck(m, x, y, rot):
    """White X of two boards on a post at the side of the crossing,
    the plane of the X across the track so drivers see it face on."""
    gz = ground(x, y)
    m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 2.1)], 0.06, 6, "#8d7d64")
    a = math.radians(rot)
    ex, ey = -math.sin(a), math.cos(a)          # horizontal across the track
    nx, ny = math.cos(a), math.sin(a)           # along the track = viewing direction
    k = 0.7071
    u1 = (ex * k, ey * k, k)                    # X arm 1: up across / up
    u2 = (ex * k, ey * k, -k)                   # X arm 2: up across / down
    cz = gz + 1.78
    for arm, wid in ((u1, u2), (u2, u1)):       # board along arm, width across it in-plane
        for sgn in (1, -1):                     # two faces 4 cm apart, no flicker
            ox, oy = nx * 0.02 * sgn, ny * 0.02 * sgn
            cs = []
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                cs.append((x + arm[0] * 0.34 * s + wid[0] * 0.055 * t + ox,
                           y + arm[1] * 0.34 * s + wid[1] * 0.055 * t + oy,
                           cz + arm[2] * 0.34 * s + wid[2] * 0.055 * t))
            m.quad("plastic", cs[0], cs[1], cs[2], cs[3], "#e6e3da")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "track")
    step = STEP0 if lod == 0 else STEP1
    fine = lod == 0
    sf = surfaces(cell)
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = sf.get("carriageway")
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    _ribbon(m, TRACK, 2.4, step, r, fine, lane, hs, DIRT_DARK + DIRT_LIGHT)
    _ribbon(m, SPUR, 2.0, step, r, fine, lane, hs, DIRT_DARK + DIRT_LIGHT)
    for q in APRONS:
        _drop(m, _cut(Polygon(q), lane, hs), "gravel", GRAVEL_Z, step, "#c6bca6")
    for bid in PLINTH:
        b = next(x for x in D.buildings if x.id == bid)
        g = _cut(b.poly().buffer(1.0, join_style=1).difference(b.poly().buffer(-.05)), lane, hs)
        _drop(m, g, "gravel", GRAVEL_Z, step, "#c6bca6")
    if fine:
        _crossbuck(m, CROSSBUCK[0], CROSSBUCK[1], CB_ROT)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -4261.0, -1928.0, 260),    # head of the track in the clearing
        ("furniture/bin_steel", -4206.0, -1936.0, 90),     # by the shed apron
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 1.0