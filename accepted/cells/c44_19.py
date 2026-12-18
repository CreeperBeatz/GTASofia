"""c44_19 - streets and courtyards of the low block row west of ul. Besarabia and the
house lanes east of it. What the generic modules leave empty: the worn dirt paths the
flats' owners cut between the block rows and the footway, clothes lines in the
courtyards, a bench and bins by the entrances, containers in the industrial yard,
a fruit tree or two. Heights from ground(), nothing in a traffic lane or in a building.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, Mesh, ground, rng, surfaces
from ks import roads as R

# ---- what stands where: cell box and the surfaces a prop or a path may not cross ----
BX0, BY0, BX1, BY1 = 7000, 2200, 7200, 2400
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.0}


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
    """True where a path may be laid or a prop may stand: no car lane, no building."""
    return _cls(sf, x, y) not in _BLOCK and not R.in_lane(x, y)


def _path(m, sf, pts, w=1.6):
    """A worn dirt path: ribbon on the ground. Each metre of it is checked, and only
    the stretches that stay off the asphalt and off the walls are drawn."""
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
    """Two wooden posts and two wires between them, as in the courtyards of the row."""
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


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "courtyards")
    # --- worn paths of the west row: footway -> between the blocks -> into the courts ---
    P = [
        [(7002, 2226), (7016, 2227), (7032, 2226)],                      # front of bl. 21B
        [(7010, 2266), (7010, 2280)],                                    # bl. 4 entrance
        [(7034, 2266), (7034, 2280)],                                    # bl. 5 entrance
        [(7036, 2258), (7052, 2258), (7066, 2259)],                      # court between bl.13 and bl.5/14
        [(7062, 2259), (7062, 2272), (7061, 2286)],                      # ... and on to bl.12
        [(7045, 2231), (7062, 2232), (7084, 2231)],                      # front of bl.13
        [(7045, 2288), (7062, 2289), (7078, 2288)],                      # court of bl.14 west
        [(7080, 2266), (7080, 2286)],                                    # bl.12 west side
        [(7112, 2240), (7112, 2262), (7113, 2280)],                      # east of Besarabia, house lane
        [(7150, 2312), (7150, 2330), (7152, 2352)],                      # house lane north
        [(7126, 2352), (7152, 2353), (7176, 2352)],                      # house lane west-east
        [(7186, 2316), (7186, 2340), (7185, 2362)],                      # along 541-va
    ]
    for pts in P:
        _path(m, sf, pts, 1.9)
    # --- clothes lines in the two big courts and one in the house lane ---
    _clothes_line(m, sf, (7048, 2256), (7057, 2257), r)
    _clothes_line(m, sf, (7050, 2287), (7058, 2288), r)
    _clothes_line(m, sf, (7146, 2330), (7155, 2331), r)
    # --- a low concrete apron by the two entrances on the footway ---
    for (x, y) in ((7010, 2265), (7034, 2265)):
        if _free(sf, x, y):
            m.drape("concrete", shapely.buffer(Point(x, y), 1.1, join_style=2), 0.15, step=2)


def place(cell):
    """Benches, bins, containers and trees of the courts and the industrial yard."""
    sf = surfaces(cell)
    r = rng(cell, "props")

    def ok(x, y):
        return _free(sf, x, y)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "grass", 0.06)

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    # benches under the trees of the courts
    for (x, y, tx, ty) in ((7056, 2261, 7062, 2258), (7063, 2285, 7060, 2290), (7016, 2263, 7010, 2270)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z(x, y), face(x, y, tx, ty), 1.0
    # bins by the entrances of the row
    for (x, y) in ((7035, 2277), (7061, 2279), (7009, 2277), (7081, 2265)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # a table in the court of bl.13
    if ok(7058, 2263):
        yield "furniture/picnic_table", 7058, 2263, z(7058, 2263), 20, 1.0
    # containers in the service yard south of the hall
    for (x, y, rot) in ((7046, 2315, 0), (7050, 2315, 0), (7055, 2315, 90)):
        if ok(x, y):
            yield "furniture/container_green" if rot == 90 else "furniture/container", x, y, z(x, y), rot, 1.0
    # two fruit trees where the courts want them
    for (x, y) in ((7047, 2260), (7066, 2287)):
        if ok(x, y):
            yield "trees/fruit", x, y, z(x, y), r.uniform(0, 360), 0.85