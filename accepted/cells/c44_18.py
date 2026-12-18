"""c44_18 - streets and courtyards around the low block rows on ul. Besarabia and its
service lanes: worn dirt paths between the rows and the lanes, clothes lines, benches
and bins by the entrances, a railed fence round the transformer substation by the
street. Heights from ground(), nothing in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, Mesh, ground, rng, surfaces
from ks import roads as R

BX0, BY0, BX1, BY1 = 7000, 2000, 7200, 2200
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06}
# the substation at (7095-7100, 2076-2087), fenced a little outside its walls
SUB = [(7094.6, 2075.6), (7100.4, 2075.6), (7100.4, 2087.4), (7094.6, 2087.4)]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _free(sf, x, y):
    return _cls(sf, x, y) not in _BLOCK and not R.in_lane(x, y)


def _path(m, sf, pts, w=1.6):
    """A worn dirt path: ribbon on the ground, checked metre by metre."""
    pts = [(x, y) for x, y in pts if BX0 - 1 <= x <= BX1 + 1 and BY0 - 1 <= y <= BY1 + 1]
    if len(pts) < 2:
        return
    run = [pts[0]]
    for q in pts[1:]:
        n = max(2, int(math.dist(run[-1], q) / 0.8))
        bad = False
        for i in range(1, n + 1):
            x = run[-1][0] + (q[0] - run[-1][0]) * i / n
            y = run[-1][1] + (q[1] - run[-1][1]) * i / n
            if not _free(sf, x, y):
                bad = True
                break
        if bad:
            if len(run) > 1:
                m.ribbon("soil", run, w, lambda xs, ys: ground(xs, ys) + 0.12)
            run = [q]
        else:
            run.append(q)
    if len(run) > 1:
        m.ribbon("soil", run, w, lambda xs, ys: ground(xs, ys) + 0.12)


def _clothes_line(m, sf, a, b, r):
    if not (_free(sf, *a) and _free(sf, *b)):
        return
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.box("wood", (x, y, z + 1.05), (0.09, 0.09, 2.1), color=r.choice(["#8a7458", "#7c6a50", "#94805f"]))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ln = math.dist(a, b)
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    zc = (za + zb) / 2
    for h in (1.75, 2.05):
        m.box("metal_dark", (cx, cy, zc + h), (ln, 0.014, 0.014), rot=ang, color="#4a4a48")


def _substation_fence(m, sf, lod):
    """Metal rail fence on a low concrete curb: posts every ~2.4 m, two rails, a gate
    on the street side (east). The transformer hut itself is a building of the data."""
    if lod > 0:
        return
    ring = SUB
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        L = math.dist(a, b)
        n = max(1, round(L / 2.4))
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        z = float(ground(cx, cy))
        # concrete curb
        m.box("concrete", (cx, cy, z + 0.09), (L, 0.18, 0.18), rot=ang, color="#a9a49a")
        if i == 1:                                        # east side: gate opening in the middle
            for (u0, u1) in ((0.0, 0.36), (0.64, 1.0)):
                m.box("metal_dark", (a[0] + (b[0] - a[0]) * (u0 + u1) / 2, a[1] + (b[1] - a[1]) * (u0 + u1) / 2, z + 1.05), ((u1 - u0) * L, 0.05, 0.06), rot=ang, color="#5d666c")
                m.box("metal_dark", (a[0] + (b[0] - a[0]) * (u0 + u1) / 2, a[1] + (b[1] - a[1]) * (u0 + u1) / 2, z + 0.65), ((u1 - u0) * L, 0.05, 0.06), rot=ang, color="#5d666c")
        else:
            for h in (1.05, 0.65):
                m.box("metal_dark", (cx, cy, z + h), (L, 0.05, 0.06), rot=ang, color="#5d666c")
        for j in range(n + 1):
            if i == 1 and 0.36 < j / n < 0.64:
                continue
            x, y = a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n
            m.box("metal_dark", (x, y, z + 0.62), (0.07, 0.07, 1.24), color="#565f65")


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "courtyards")
    # --- worn paths: lanes and footway -> between the rows -> into the courts ---
    P = [
        [(7062, 2142), (7062, 2156), (7062, 2170)],                      # between bl.7 and bl.8
        [(7042, 2143), (7070, 2144), (7096, 2143)],                      # court north of bl.7/8
        [(7062, 2170), (7062, 2180)],                                    # on to the court of bl.21
        [(7045, 2178), (7070, 2179), (7092, 2178)],                      # front of bl.21
        [(7046, 2100), (7046, 2116), (7047, 2130)],                      # west of bl.20
        [(7086, 2100), (7086, 2116), (7086, 2130)],                      # east of bl.20
        [(7132, 2102), (7156, 2103), (7184, 2102)],                      # court of bl.9 / bl.16
        [(7153, 2102), (7153, 2116)],                                    # ... down to the lane
        [(7135, 2166), (7160, 2167), (7176, 2166)],                      # south of bl.10
        [(7138, 2139), (7138, 2152)],                                    # west of bl.10
        [(7106, 2036), (7126, 2037), (7148, 2036)],                      # house lane south
        [(7114, 2062), (7114, 2044)],                                    # house lane north-south
    ]
    for pts in P:
        _path(m, sf, pts, 1.9)
    # --- clothes lines in the courts ---
    _clothes_line(m, sf, (7058, 2160), (7067, 2161), r)
    _clothes_line(m, sf, (7150, 2105), (7159, 2106), r)
    # --- the fenced substation by Besarabia ---
    _substation_fence(m, sf, lod)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")

    def ok(x, y):
        return _free(sf, x, y)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "grass", 0.06)

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    # benches: in the courts
    for (x, y, tx, ty) in ((7062, 2163, 7060, 2158), (7160, 2105, 7155, 2102), (7158, 2168, 7154, 2166)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z(x, y), face(x, y, tx, ty), 1.0
    # bins by the entrances of the rows
    for (x, y) in ((7062, 2172), (7046, 2132), (7132, 2134), (7156, 2160), (7116, 2062)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # a table in the court between bl.7 and bl.8
    if ok(7060, 2166):
        yield "furniture/picnic_table", 7060, 2166, z(7060, 2166), 65, 1.0
    # containers by the warehouse at the west
    for (x, y, rot) in ((7052, 2094, 0), (7052, 2098, 0)):
        if ok(x, y):
            yield "furniture/container", x, y, z(x, y), rot, 1.0
    # waste containers (the grey groups of Sofia) near the bus stop
    for (x, y) in ((7108, 2152), (7109, 2150)):
        if ok(x, y):
            yield "furniture/container_green", x, y, z(x, y), 90, 1.0
    # two fruit trees in the courts
    for (x, y) in ((7065, 2163), (7163, 2108)):
        if ok(x, y):
            yield "trees/fruit", x, y, z(x, y), r.uniform(0, 360), 0.85