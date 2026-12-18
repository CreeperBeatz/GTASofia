"""Cell c29_-3 (the south-east corner: Lukoil station on the primary road,
the orphaned playground point in the park edge, the carport strips and the
old village house rows west of them): concrete pump-island kerbs under the
canopy, a green price totem at the entrance, a sand playground with
swings and a slide, clotheslines in two house yards, and bins by the kerbs."""
import math
import shapely
from shapely.geometry import Polygon, Point
from ks import ground, rng
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, self-contained)
def _blob(cx, cy, r, rr, n=11, wob=.15):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rad = r * (1 + rr.uniform(-wob, wob))
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return Polygon(pts)


# ------------------------------------------------------------------ Lukoil: pump islands under the canopy
# the canopy ring w166204703, its long axis 16.3 deg; the drive-through lane
# w432951166 passes south of the islands, the shop stands north of them
ST_ANG = math.degrees(math.atan2(8.2, 28.0))          # 16.34
ISLANDS = ((4157.5, -2185.0), (4166.0, -2182.0))      # island centres, 9.5 m apart
ISL_L, ISL_W, ISL_H = 6.0, 1.4, .15                   # concrete curb


def _pumps(m, lod, r):
    # the canopy building's own footprint covers the whole forecourt, so a pump
    # body (taller than the 0.2 m detail band) would count as "inside a
    # building"; the islands keep only their low concrete kerb with a faded
    # safety-yellow stripe along the top instead
    for cx, cy in ISLANDS:
        z = float(ground(cx, cy))
        m.box("concrete", (cx, cy, z + ISL_H / 2), (ISL_L, ISL_W, ISL_H), ST_ANG, "#a5a196")
        m.box("flat", (cx, cy, z + ISL_H + .02), (ISL_L - .4, .22, .02), ST_ANG, "#bfae52")
    m.cover("lukoil-pumps")


# ------------------------------------------------------------------ Lukoil: price totem at the entrance
TOTEM = (4180.5, -2191.0)


def _totem(m, lod, r):
    x, y = TOTEM
    z = float(ground(x, y))
    m.tube("metal_dark", [(x, y, z - .15), (x, y, z + 1.7)], .08, 6, "#5d6064")
    m.box("plastic", (x, y, z + 3.15), (1.5, .14, 2.9), 90, "#2f5d43")
    if not lod:
        m.box("flat", (x + .09, y, z + 3.55), (.02, 1.3, .5), 0, "#d8d4c6")   # faded white band
        m.box("flat", (x - .09, y, z + 3.55), (.02, 1.3, .5), 0, "#d8d4c6")
        m.box("plastic", (x, y, z + 4.62), (1.54, .18, .12), 90, "#27503a")   # top cap
    m.cover("lukoil-totem")


# ------------------------------------------------------------------ playground (D.points playground 4154.83,-2143.82)
PG = (4154.5, -2143.8)
PG_R = 6.2


def _playground(m, lod, r):
    x, y = PG
    z = float(ground(x, y))
    if lod:
        m.drape("sand", _blob(x, y, PG_R * .92, r), .04, 3.0, "#c9ba90")
        return
    g = _blob(x, y, PG_R, r)
    m.drape("sand", g, .05, 2.5, "#c9ba90")
    # low timber edging around the sand
    ring = list(g.exterior.coords)
    for i in range(len(ring) - 1):
        (x1, y1), (x2, y2) = ring[i], ring[i + 1]
        m.tube("wood", [(x1, y1, float(ground(x1, y1)) + .02), (x2, y2, float(ground(x2, y2)) + .02)],
               .08, 5, "#7a6248")
    # a worn darker patch where the sand is tracked round
    m.drape("soil", _blob(x + .8, y - .5, 2.2, r, n=9, wob=.3), .08, 2.0, "#a89468")
    m.cover("playground-pt")


# ------------------------------------------------------------------ clotheslines in two house yards
LINES = ((4046.0, -2170.0, 100.0), (4052.0, -2136.0, 30.0))


def _clothesline(m, lod, r, cx, cy, rot):
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    z = float(ground(cx, cy))
    ends = []
    for s in (-3.0, 3.0):
        px, py = cx + s * ux, cy + s * uy
        pz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, pz - .1), (px, py, pz + 2.2)], .045, 5, "#6d7073")
        ends.append((px, py, pz))
    if lod: return
    for h, sag in ((2.05, .16), (1.78, .12)):
        (x1, y1, z1), (x2, y2, z2) = ends
        m.tube("metal", [(x1, y1, z1 + h), ((x1 + x2) / 2, (y1 + y2) / 2, z1 + h - sag), (x2, y2, z2 + h)], .012, 4, "#8a8d8f")
    # a couple of cloths, muted
    for t, col in ((.35, "#8a9aa8"), (.62, "#b0a890")):
        (x1, y1, z1), (x2, y2, z2) = ends
        wx = x1 + (x2 - x1) * t; wy = y1 + (y2 - y1) * t; wz = z1 + 1.78 - .1
        m.box("fabric", (wx, wy, wz - .35), (.55, .03, .7), rot, col)
    m.cover("clothesline-%.0f" % cx)


# ------------------------------------------------------------------ cell entry points
def build(cell, m, lod):
    r = rng(cell, "corner")
    _pumps(m, lod, r)
    _totem(m, lod, r)
    _playground(m, lod, r)
    for cx, cy, rot in LINES:
        _clothesline(m, lod, r, cx, cy, rot)


def place(cell):
    r = rng(cell, "place")
    # playground equipment on the sand
    for name, x, y, rot in (("swing", 4152.3, -2142.6, 15), ("slide", 4157.0, -2142.2, 200),
                            ("climbing_frame", 4156.9, -2145.8, 250), ("spring_rider", 4152.8, -2146.0, 60),
                            ("bench", 4151.4, -2144.3, 75), ("bench", 4158.0, -2143.6, 255)):
        yield "furniture/" + name, x, y, float(ground(x, y)) + .05, rot, 1.0
    # bins by the station shop and by the house-row kerb (the two house-row
    # spots are checked clear of lanes, buildings and trees by hand)
    for x, y in ((4166.5, -2176.0), (4152.0, -2175.5), (4071.5, -2184.5), (4074.0, -2188.0)):
        q = R.push_out(x, y, .7)
        if q: yield "furniture/bin_steel", q[0], q[1], float(ground(*q)), r.uniform(0, 180), 1.0