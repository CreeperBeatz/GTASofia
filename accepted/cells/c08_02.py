"""c08_02: courtyards of the Борово panel blocks (бл. 8-14).
Worn dirt paths between entrances, playground and the benches; small flower beds
with concrete edges by the stairwell doors; a sandbox by the big playground."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "playground": .06, "flowerbed": .06, "pitch": .06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k in _BLOCK or g is None: continue
        if shapely.covers(g, pt): return k
    return None


def _free(sf, x, y):
    if R.in_lane(x, y, .25): return False
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK


def _z(sf, x, y): return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)


def _path(m, sf, pts, width=1.4, mat="gravel"):
    """A worn path: keep the stretches that are really walkable, drape on the ground."""
    line = LineString(pts)
    runs, cur = [], []
    n = max(2, int(line.length))
    for i in range(n + 1):
        x, y = line.interpolate(min(i * 1.0, line.length)).coords[0]
        if _free(sf, x, y) and _cls(sf, x, y) not in ("path_paved", "pavement"):
            cur.append((x, y))
        else:
            if len(cur) > 1: runs.append(cur)
            cur = []
    if len(cur) > 1: runs.append(cur)
    import numpy as np
    def zf(xs, ys, sf=sf):
        return np.array([float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0) + .045
                         for x, y in zip(np.atleast_1d(xs), np.atleast_1d(ys))])
    for run in runs:
        if LineString(run).length < 2.5: continue
        m.ribbon(mat, run, width, zf)


def _bed(m, sf, cx, cy, sx, sy, rot=0.0):
    """Small flower bed: concrete edge, soil inside, low green cover on top."""
    c = _cls(sf, cx, cy)
    if c is None or c in _BLOCK or c in ("path_paved", "pavement", "parking"): return
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in
            ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
    inner = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in
             ((-sx / 2 + .12, -sy / 2 + .12), (sx / 2 - .12, -sy / 2 + .12), (sx / 2 - .12, sy / 2 - .12), (-sx / 2 + .12, sy / 2 - .12))]
    z = float(ground(cx, cy))
    m.prism("soil", inner, z - .05, z + .12)
    m.prism("kerb", ring, z - .05, z + .24, holes=[inner], top=False)


def _sandbox(m, sf, cx, cy):
    c = _cls(sf, cx, cy)
    if c is None or c in _BLOCK: return
    z = float(ground(cx, cy))
    s = 2.6
    ring = [(cx - s / 2, cy - s / 2), (cx + s / 2, cy - s / 2), (cx + s / 2, cy + s / 2), (cx - s / 2, cy + s / 2)]
    inner = [(cx - s / 2 + .12, cy - s / 2 + .12), (cx + s / 2 - .12, cy - s / 2 + .12), (cx + s / 2 - .12, cy + s / 2 - .12), (cx - s / 2 + .12, cy + s / 2 - .12)]
    m.prism("wood", inner, z - .05, z + .18, top_mat="sand")
    m.prism("wood", ring, z - .05, z + .34, holes=[inner], top=False)


PATHS = [
    # playground (big, west) towards the benches by бл. 13
    [(-144, -1150), (-130, -1146), (-112, -1138), (-97, -1123), (-88, -1104), (-85, -1097)],
    # playground west gate out to the parking
    [(-160, -1156), (-150, -1153), (-142, -1152)],
    # бл. 11 entrance north to the paved path
    [(-57, -1164), (-61, -1148), (-62, -1122), (-63, -1094), (-65, -1083)],
    # бл. 13/14 courtyard towards Солун
    [(-30, -1094), (-38, -1088), (-46, -1082)],
    # small playground by m115 towards the benches
    [(-20, -1152), (-17, -1149), (-14, -1150)],
]
BEDS = [(-86, -1096, 5.0, 1.4, 90), (-12, -1149, 4.0, 1.3, 0), (-90, -1146, 3.5, 1.3, 20)]


def build(cell, m, lod):
    sf = surfaces(cell)
    for p in PATHS: _path(m, sf, p)
    for b in BEDS: _bed(m, sf, *b)
    if lod == 0:
        _sandbox(m, sf, -140, -1162)


def place(cell):
    sf = surfaces(cell)
    r = rng("c08_02", "furn")
    spots = [(-137, -1148, 105), (-120, -1140, 100), (-103, -1129, 95), (-90, -1110, 90),
             (-62, -1130, 0), (-63, -1100, 0), (-44, -1085, 60), (-16, -1148, 0)]
    for x, y, rot in spots:
        if not _free(sf, x, y): continue
        nm = "furniture/bench_iron_flat" if r.random() < .5 else "furniture/bench_flat"
        yield nm, x, y, _z(sf, x, y), rot + r.uniform(-12, 12), 1.0
    for x, y in [(-141, -1154), (-147, -1157)]:        # picnic tables by the big playground
        if _free(sf, x, y): yield "furniture/picnic_table", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0
    for x, y in [(-84, -1099), (-15, -1147)]:          # bins at the beds
        if _free(sf, x, y): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0
    if _free(sf, -60, -1121): yield "furniture/bike_rack", -60, -1121, _z(sf, -60, -1121), 90, 1.0