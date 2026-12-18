"""c08_01: бл. 12 / 13 / 222Б and the Казбек / Тодор Каблешков row along Bulgaria Blvd.
Worn paths across the courtyard grass to the tram stop and the kindergarten playground,
benches, gravel yard in front of the old garages, small beds by the stair doors."""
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
    c = _cls(sf, cx, cy)
    if c is None or c in _BLOCK or c in ("path_paved", "pavement", "parking"): return
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in
            ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
    inner = [(cx + ca * u - sa * v, cy + sa * u + ca * v) for u, v in
             ((-sx / 2 + .12, -sy / 2 + .12), (sx / 2 - .12, -sy / 2 + .12), (sx / 2 - .12, sy / 2 - .12), (-sx / 2 + .12, sy / 2 - .12))]
    z = float(ground(cx, cy))
    m.prism("soil", inner, z - .05, z + .12)
    m.prism("kerb", ring, z - .05, z + .24, holes=[inner], top=False)


PATHS = [
    # from the tram stop (Тодор Каблешков) across the grass to бл. 13
    [(-16, -1303), (-30, -1297), (-45, -1292), (-60, -1290), (-75, -1293)],
    # бл. 12 courtyard towards Ладога
    [(-90, -1290), (-88, -1275), (-85, -1260)],
    # from бл. 222Б gate to the kindergarten playground in the west corner
    [(-186, -1240), (-187, -1225), (-188, -1212)],
    # garages in front of Bulgaria Blvd: worn yard strip between the sheds
    [(-112, -1376), (-111, -1382), (-111, -1388)],
    # along бл. 13 south face towards the parking
    [(-20, -1235), (-30, -1245), (-38, -1252)],
]
BEDS = [(-76, -1296, 4.0, 1.3, 0), (-88, -1288, 3.5, 1.3, 0), (-183, -1208, 3.5, 1.3, 90)]


def build(cell, m, lod):
    sf = surfaces(cell)
    for p in PATHS: _path(m, sf, p)
    for b in BEDS: _bed(m, sf, *b)
    # worn gravel pad in the yard between the two old sheds by Bulgaria Blvd
    m.drape("gravel", shapely.box(-114, -1386.3, -108.2, -1381.2), dz=.02, step=1.0)


def place(cell):
    sf = surfaces(cell)
    r = rng("c08_01", "furn")
    for x, y, rot in [(-40, -1294, 0), (-60, -1292, 0), (-80, -1295, 0), (-88, -1272, 0),
                      (-86, -1256, 0), (-186, -1216, 90), (-16, -1300, 0), (-10, -1304, 90)]:
        if not _free(sf, x, y): continue
        nm = "furniture/bench_iron_flat" if r.random() < .6 else "furniture/bench_flat"
        yield nm, x, y, _z(sf, x, y), rot + r.uniform(-12, 12), 1.0
    for x, y in [(-45, -1289), (-88, -1285), (-17, -1298)]:
        if _free(sf, x, y): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0
    if _free(sf, -110, -1385): yield "furniture/trashbag", -110, -1385, _z(sf, -110, -1385), r.uniform(0, 180), 1.0