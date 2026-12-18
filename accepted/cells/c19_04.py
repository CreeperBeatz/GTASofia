"""c19_04 - Lozenets southwest 2 (Южен парк), hillside courtyards.

A quiet residential quarter on the Vitosha slope: 7-9 storey blocks of the 1990s-2000s
with socialist-era brick blocks and two garage rows between them. The blocks leave big
worn courtyards between them; what the generic modules leave empty is filled here:
desire lines worn into the yard, a sand box and clothes lines in the pockets, a wire
fence round the old house garden, benches by the football pitch and under the trees,
flower boxes by the shop front, and the barrier of the underground car park.
Heights all from ground(x, y); nothing in a traffic lane, nothing inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c19_04"

# ---- the surfaces of the cell, once -------------------------------------------------
_SF = {}


def _sf(cell=CELL):
    if not _SF:
        _SF.update(surfaces(cell))
    return _SF


_CLS = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "pavement",
        "path_paved", "path_unpaved", "parking", "pitch", "playground", "flowerbed",
        "wood", "grass", "bare", "industrial", "yard")


def _cls(x, y):
    p = Point(x, y)
    sf = _sf()
    for k in _CLS:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    return None


def _free(x, y, margin=.35):
    """standing spot: a surface of the cell, out of the traffic lane"""
    c = _cls(x, y)
    return c in ("yard", "grass", "wood", "path_unpaved", "path_paved", "pavement") and not R.in_lane(x, y, margin)


# ---- worn paths: a line buffer draped on the terrain, trimmed at buildings/roads ----
def _path(m, pts, w=1.1, dz=.10):
    ls = LineString(pts)
    keep = []
    for q in ls.interpolate(np.linspace(0, ls.length, int(ls.length * 2) + 2)):
        if _cls(q.x, q.y) in ("building", "cut", "carriageway", "water", "tram_bed") or R.in_lane(q.x, q.y, .3):
            break
        keep.append((q.x, q.y))
    if len(keep) < 2:
        return
    g = LineString(keep).buffer(w, cap_style=1).difference(R._lane_area(0.0))
    if g.is_empty:
        return
    m.drape("gravel", g, dz, step=2, color="#a3988a")


# ---- clothes line: two steel posts, three sagging wires, a bit of laundry -----------
def _line(m, x, y, rot, span=6.0):
    z = float(ground(x, y)) + .06
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    p0 = (x - dx * span / 2, y - dy * span / 2)
    p1 = (x + dx * span / 2, y + dy * span / 2)
    for (px, py) in (p0, p1):
        gz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, gz - .05), (px, py, gz + 2.15)], .03, sides=5, color="#6d7276")
    r = rng(x, y, "line")
    for h, sag in ((2.05, .10), (1.75, .12), (1.45, .10)):
        pts = []
        for f in np.linspace(0, 1, 5):
            px = p0[0] + (p1[0] - p0[0]) * f
            py = p0[1] + (p1[1] - p0[1]) * f
            gz = float(ground(px, py))
            pts.append((px, py, gz + h - sag * (1 - (2 * f - 1) ** 2)))
        m.tube("metal", pts, .011, sides=3, color="#8a8f8c", caps=False)
    CLOTH = ("#e8e6e0", "#aebfd4", "#d8b9b0", "#b8c4ae")
    for i in range(r.randint(2, 4)):
        f = .18 + .62 * r.random()
        px = p0[0] + (p1[0] - p0[0]) * f
        py = p0[1] + (p1[1] - p0[1]) * f
        gz = float(ground(px, py))
        w, h = .55 + .3 * r.random(), .7 + .35 * r.random()
        n = (-dy, dx)
        m.quad("fabric", (px - dx * w / 2, py - dy * w / 2, gz + 1.72),
               (px + dx * w / 2, py + dy * w / 2, gz + 1.72),
               (px + dx * w / 2 + n[0] * .05, py + dy * w / 2 + n[1] * .05, gz + 1.72 - h),
               (px - dx * w / 2 + n[0] * .05, py - dy * w / 2 + n[1] * .05, gz + 1.72 - h),
               color=CLOTH[r.randint(0, len(CLOTH) - 1)])


# ---- low wire fence on posts --------------------------------------------------------
def _fence(m, pts, h=1.05):
    ls = LineString(pts)
    n = max(1, int(ls.length / 2.2))
    posts = [ls.interpolate(ls.length * i / n) for i in range(n + 1)]
    for q in posts:
        gz = float(ground(q.x, q.y))
        m.tube("metal_dark", [(q.x, q.y, gz - .05), (q.x, q.y, gz + h)], .024, sides=5, color="#7c8286")
    for hh in (.45, .85):
        m.tube("metal", [(q.x, q.y, float(ground(q.x, q.y)) + hh) for q in posts], .012, sides=3, color="#8a8f8c", caps=False)


# ---- sand box: timber frame, sand inside --------------------------------------------
def _sandbox(m, x, y, rot=0.0, w=2.6, d=2.0):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    z = max(float(ground(px, py)) for px, py in ring) - .02
    m.prism("wood", ring, z - .05, z + .40, top=False, color="#9a7c5f")
    inner = [(x + u * .92 * ca - v * .92 * sa, y + u * .92 * sa + v * .92 * ca) for u, v in
             ((-w / 2 + .09, -d / 2 + .09), (w / 2 - .09, -d / 2 + .09), (w / 2 - .09, d / 2 - .09), (-w / 2 + .09, d / 2 - .09))]
    m.polygon("sand", inner, z + .34, color="#cfc0a0")


# ---- flower bed: low concrete kerb, soil inside --------------------------------------
def _bed(m, x, y, rot, w=3.0, d=1.1):
    z = float(ground(x, y))
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.prism("kerb", ring, z - .02, z + .14, top=False, color="#a9a49a")
    inner = [(x + u * .9 * ca - v * .9 * sa, y + u * .9 * sa + v * .9 * ca) for u, v in
             ((-w / 2 + .1, -d / 2 + .1), (w / 2 - .1, -d / 2 + .1), (w / 2 - .1, d / 2 - .1), (-w / 2 + .1, d / 2 - .1))]
    m.polygon("soil", inner, lambda xs, ys: ground(xs, ys) + .11)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "cell")

    # desire lines worn through the courtyards, from the gates to the shops
    _path(m, [(2020, -770), (2028, -750), (2034, -730), (2040, -712), (2044, -700)], 1.2)
    _path(m, [(2054, -777), (2044, -780), (2036, -776), (2031, -768)], 1.0)
    _path(m, [(2044, -780), (2040, -787)], .9)
    _path(m, [(2024, -688), (2032, -672), (2040, -660), (2048, -650)], 1.1)
    _path(m, [(2040, -684), (2045, -676), (2049, -666), (2051, -657)], 1.3)      # garage row front
    _path(m, [(2146, -766), (2136, -752), (2124, -740), (2114, -730)], 1.2)
    _path(m, [(2010, -760), (2018, -748), (2024, -736), (2028, -726)], .9)       # through the wood
    _path(m, [(2083, -617), (2090, -621), (2094, -624)], .8)
    _path(m, [(2100, -620), (2112, -614), (2120, -611.5)], 1.0)
    _path(m, [(2129.5, -776.5), (2129, -770), (2128, -763.5)], .9)               # garden gate to the door

    # the pockets between blocks: clothes lines, sand box
    _line(m, 2083, -617, 15, 6.0)
    _line(m, 2120, -770, 80, 5.5)
    _line(m, 2113, -612, 10, 6.0)
    _sandbox(m, 2113, -630, 20)

    # wire fence round the old house garden on James Bourchier, gate to the south
    _fence(m, [(2138, -763), (2138, -777), (2131.5, -777)])
    _fence(m, [(2127.5, -777), (2120.5, -777)])

    # flower boxes where the shops and the stairwells meet the yard
    _bed(m, 2042, -686, 90, 3.0, 1.1)
    _bed(m, 2096, -626, -35, 3.0, 1.1)

    # underground car park: booth and raised barrier at the mapped entrance
    bx, by = 2015.8, -762.2
    gz = float(ground(bx, by))
    m.box("plaster", (bx, by, gz + 1.1), (1.1, 1.1, 2.2), rot=8, color="#c9c2b2")
    m.box("concrete", (bx, by, gz + 2.28), (1.3, 1.3, .16), rot=8, color="#8f8c86")
    m.box("glass", (bx, by + .56, gz + 1.4), (.8, .05, .65), rot=8, color="#2e3a40")   # window to the street
    m.box("metal_dark", (bx, by - .56, gz + .55), (.5, .05, 1.1), rot=8, color="#5a5e62")  # door leaf south
    px, pz = bx - .58, gz + 1.05                      # pivot on the west face
    d = (-math.cos(math.radians(75)) * .8, 0.0, math.sin(math.radians(75)) * .8)
    for i, c in enumerate(("#b04a3a", "#e8e6e0", "#b04a3a", "#e8e6e0")):
        m.tube("metal", [(px + d[0] * i, by, pz + d[2] * i), (px + d[0] * (i + 1), by, pz + d[2] * (i + 1))], .05, sides=5, color=c)
    m.box("metal_dark", (px + .12, by, pz - .12), (.34, .22, .34), rot=8, color="#4a4e52")
    m.cover("c19_04")


def place(cell):
    r = rng(cell, "props")
    out = []

    def put(name, x, y, rot, dz=.06, sc=1.0):
        if not _free(x, y, .4):
            return
        out.append((name, x, y, float(ground(x, y)) + dz, rot, sc))

    # benches: by the pitch for the parents, under the trees in the courts
    put("furniture/bench", 2050, -760.5, 90)
    put("furniture/bench", 2058, -760.5, 90)
    put("furniture/bench_iron", 2021.5, -742, -75)
    put("furniture/bench_iron", 2081.5, -614.5, -15)
    put("furniture/bench", 2124, -766, 180)
    put("furniture/bench_iron", 2107.5, -627.5, -30)
    put("furniture/picnic_table", 2020, -745.5, 20)

    # a few bins at the court nodes, next to the mapped containers
    put("furniture/bin_steel", 2038.6, -684.5, 0)
    put("furniture/bin_steel", 2104, -620, 0)

    # shrubs in the flower boxes
    for (bx, by, rot) in ((2042, -686, 90), (2096, -626, -35)):
        a = math.radians(rot)
        for t in (-.9, 0, .9):
            put("trees/shrub", bx + math.cos(a) * t, by + math.sin(a) * t, r.uniform(0, 360), .06, .8 + .3 * r.random())

    # small trees: two in the old house garden, thuja as wind breaks in the courts
    put("trees/fruit", 2128, -768, 0, .06, .8)
    put("trees/fruit", 2135, -770.5, 0, .06, .7)
    put("trees/thuja", 2016, -742, 0, .06, .9)
    put("trees/thuja", 2122, -626.5, 0, .06, .8)
    put("trees/thuja", 2106, -610, 0, .06, .9)
    return out