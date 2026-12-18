"""c25_09 (Lozenets north, Миджур / Света гора / Криволак): the details the map data does not carry.

Worn earth paths through the courtyards (the yard is mottled already, but people cut corners
in straight lines), the playground sand under the mapped playground point, community-garden
beds inside the leisure=garden triangle, two clotheslines, concrete pads under the waste
containers, and the benches / play equipment that no point in the data claims.

Everything stands on ground(x, y); nothing is placed inside a traffic lane.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces

CELL = "c25_09"

# ------------------------------------------------------------------ helpers (copied, standalone)
def _resample(pts, step):
    """Polyline with every edge cut into <= step-metre pieces (original vertices kept)."""
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        n = max(1, int(math.ceil(L / step)))
        for i in range(1, n + 1):
            P.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    return P


def _circle(cx, cy, r, n=18):
    return Polygon([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _rect(cx, cy, w, h, rot=0.0):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    return Polygon([(cx + u * C - v * S, cy + u * S + v * C) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])


_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "bare": 0.05, "parking": 0.0}


def _z(x, y):
    """Standing height: terrain + the dz of the surface class it stands on (same map as furniture)."""
    sf = surfaces(CELL)
    pt = Point(x, y)
    c = None
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and g.covers(pt): c = k
    if c is None:
        for k, g in sf.items():
            if g is not None and g.covers(pt): c = k
    return float(ground(x, y)) + _DZ.get(c, 0.06)


def _path(m, pts, width, seed, lod, dz=0.15):
    """A worn earth path: resampled, lightly jittered ribbon following the terrain."""
    r = rng(CELL, seed)
    pp = _resample(pts, 2.2 if lod == 0 else 4.0)
    pp = [(x + (r.uniform(-.22, .22) if 0 < i < len(pp) - 1 else 0),
           y + (r.uniform(-.22, .22) if 0 < i < len(pp) - 1 else 0)) for i, (x, y) in enumerate(pp)]
    m.ribbon("soil", pp, width, lambda xs, ys: ground(xs, ys) + dz, color="#a4b8cc")


def _bed(m, cx, cy, rx, ry, rot, seed, lod, tufts=True):
    """A raised garden bed: soil drape inside a low concrete curb, a few leaf tufts."""
    g = _circle(0, 0, 1.0, 16)
    from shapely import affinity
    g = affinity.rotate(affinity.scale(g, rx, ry), rot, origin=(0, 0))
    g = affinity.translate(g, cx, cy)
    m.drape("soil", g, 0.10, 2.5 if lod == 0 else 6.0, color="#a0b8cc")
    if lod == 0:
        ring = list(g.exterior.coords)[:-1]
        prof = [(-0.08, 0.0), (-0.08, 0.17), (0.08, 0.17), (0.08, 0.0)]
        m.sweep("concrete", prof, ring + [ring[0]], z=lambda xs, ys: ground(xs, ys) + 0.05,
                closed=True, color="#a5a199")
        if tufts:
            r = rng(CELL, seed, "tuft")
            for _ in range(4):
                a, rr = r.uniform(0, 2 * math.pi), math.sqrt(r.random()) * .62
                tx, ty = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a)
                tz = float(ground(tx, ty)) + 0.10
                for k in range(3):
                    ang = r.uniform(0, math.pi)
                    dx, dy = .30 * math.cos(ang), .30 * math.sin(ang)
                    m.quad("leaf", (tx - dx, ty - dy, tz), (tx + dx, ty + dy, tz),
                           (tx + dx * .7, ty + dy * .7, tz + .42), (tx - dx * .7, ty - dy * .7, tz + .42),
                           uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _clothesline(m, p, q, lod):
    """Two steel poles with one sagging wire between them."""
    pz = float(ground(*p)); qz = float(ground(*q))
    for (x, y), z in ((p, pz), (q, qz)):
        m.tube("metal", [(x, y, z - .10), (x, y, z + 1.85)], .030, 4 if lod else 6, color="#7d8388")
    n = 5
    wire = []
    for i in range(n):
        t = i / (n - 1)
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        z = pz + (qz - pz) * t + 1.78 - .16 * math.sin(math.pi * t)
        wire.append((x, y, z))
    m.tube("metal_dark", wire, .008, 3 if lod else 4, color="#565c61", caps=False)


def _pad(m, cx, cy, w, h, rot, lod):
    """Concrete pad the waste containers stand on."""
    m.drape("concrete", _rect(cx, cy, w, h, rot), 0.09, 3.0 if lod == 0 else 8.0, color="#96938b")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    r = rng(CELL, "layout")

    # ---- worn paths (people's shortcuts, not map paths)
    # Миджур pavement -> playground courtyard
    _path(m, [(3321.0, 252.5), (3324.0, 250.0), (3327.0, 247.0), (3329.5, 244.0), (3330.5, 242.0)], 1.7, "p1", lod)
    # north side of Миджур, through the gap between the two blocks into the back yard
    _path(m, [(3326.0, 263.5), (3328.5, 266.5), (3330.5, 270.0), (3332.0, 275.0), (3332.2, 278.0), (3330.8, 282.0), (3329.0, 284.5)], 1.6, "p2", lod)
    # short cut between the two low blocks west of Света гора 8
    _path(m, [(3277.0, 269.0), (3280.0, 271.5), (3283.0, 273.5), (3286.0, 275.0)], 1.5, "p3", lod)
    # Криволак: from the pavement between road and the two 2-storey houses
    _path(m, [(3343.0, 343.5), (3345.0, 347.0), (3347.0, 351.0), (3349.0, 354.0), (3351.0, 358.0), (3352.5, 360.5)], 1.6, "p4", lod)
    # community garden: gravel stub from the footway into the triangle
    _path(m, [(3231.5, 349.5), (3234.0, 352.0), (3236.0, 355.0), (3237.5, 358.0)], 1.4, "p5", lod, dz=0.15)

    # ---- playground: sand under the mapped playground point (3329.1, 240.1)
    m.drape("sand", _circle(3332.0, 242.0, 4.6, 20), 0.09, 2.5 if lod == 0 else 6.0)
    if lod == 0:                                   # a worn plank-like edge where kids run off
        m.drape("soil", _rect(3328.6, 243.6, 2.6, 1.1, 35), 0.085, 3.0, color="#a4b8cc")

    # ---- community garden beds inside w1268220016 (3232.5,349.5)-(3243.3,348.1)-(3235.7,368.5)
    for i, (cx, cy, rx, ry, rot) in enumerate(((3234.6, 353.6, 1.15, .75, 15), (3237.2, 356.2, 1.3, .8, 8),
                                               (3239.4, 353.2, 1.0, .7, -12), (3236.2, 360.0, 1.1, .7, 25))):
        _bed(m, cx, cy, rx, ry, rot, f"bed{i}", lod)

    # ---- clotheslines: one in the Миджур back yard, one visible from the street south of the road
    _clothesline(m, (3328.5, 285.0), (3331.5, 286.3), lod)
    _clothesline(m, (3335.3, 255.8), (3338.0, 256.8), lod)

    # ---- concrete pads under the waste-container groups (containers themselves are auto-placed)
    _pad(m, 3354.2, 335.0, 5.4, 3.0, 12.0, lod)      # Криволак
    _pad(m, 3386.1, 272.4, 5.4, 3.0, 17.9, lod)      # Миджур east
    _pad(m, 3259.7, 343.7, 5.4, 3.0, 78.5, lod)      # Милин камък south
    _pad(m, 3241.0, 380.4, 5.4, 3.0, 78.5, lod)      # Милин камък north


# ------------------------------------------------------------------ place
def place(cell):
    # benches: two face the playground from its west edge, one by the back-yard path,
    # one in the community garden, one on the Криволак lane
    yield "furniture/bench", 3326.5, 244.2, _z(3326.5, 244.2), -22.0, 1.0
    yield "furniture/bench", 3323.5, 248.0, _z(3323.5, 248.0), -35.0, 1.0
    yield "furniture/bench", 3329.8, 281.8, _z(3329.8, 281.8), 168.0, 0.95
    yield "furniture/bench", 3234.5, 353.0, _z(3234.5, 353.0), 55.0, 1.0
    yield "furniture/bench", 3349.0, 353.2, _z(3349.0, 353.2), -68.0, 1.0
    # playground: the set for the mapped playground point + a picnic table + a bin
    yield "furniture/swing", 3330.8, 241.6, float(ground(3330.8, 241.6)) + .06, 20.0, 1.0
    yield "furniture/slide", 3333.6, 242.6, float(ground(3333.6, 242.6)) + .06, 200.0, 1.0
    yield "furniture/picnic_table", 3335.0, 245.5, _z(3335.0, 245.5), 15.0, 1.0
    yield "furniture/bin_steel", 3328.8, 245.6, _z(3328.8, 245.6), 0.0, 1.0
    # bike racks by the two corner shops (Милин камък 39 / Миджур 1)
    yield "furniture/bike_rack", 3226.0, 360.0, _z(3226.0, 360.0), 78.0, 1.0
    yield "furniture/bike_rack", 3212.5, 214.5, _z(3212.5, 214.5), 24.0, 1.0