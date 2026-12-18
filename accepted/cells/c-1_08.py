"""Park details of c-1_08 (the west half of Парк Овча купел).

A gravel footpath from the pavement at the Бързарица side across the lawn, two
flowerbeds with kerbs at its west end, iron benches and bins along the path,
park lanterns, and a small picnic-table terrace in front of the cafe (w312687561).
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06}
PATH_DZ = .09                      # gravel path above the grass drape (.06)
SOIL_DZ = .085
KERB_H = .18
# weighted palette: mostly dark reds and greens (bushy fill), few accent colours
FLOWERS = ["#843737"] * 5 + ["#7e2b43"] * 4 + ["#3f5c33"] * 4 + \
          ["#97502c"] * 2 + ["#96792c"] * 2 + ["#5c4378"] + ["#a29f96"]
PATH = [(-1936, 98), (-1918, 97), (-1898, 98), (-1876, 99), (-1852, 100),
        (-1828, 101), (-1803, 102)]
BEDS = [(-1940.5, 94.0, 2.6), (-1942.5, 101.0, 1.8)]   # west end of the path, clear of trees


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _dbl(m, mat, a, b, c, d, color):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _blob(cx, cy, rad, r, n=11, wob=.35):
    a0 = r.uniform(0, 2 * math.pi); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rr = rad * (1 + wob * (r.random() * 2 - 1))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)


def _flowerbed(m, cell, sf, cx, cy, rad, r):
    g = _blob(cx, cy, rad, r).intersection(cell_box(cell))
    if g.is_empty or g.area < 1: return
    m.drape("soil", g, SOIL_DZ, 4)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)],
            list(g.exterior.coords), closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.25)
    if inner.is_empty: return
    x0, y0, x1, y1 = inner.bounds
    # 3 colour seeds -> patchy beds like real planted geranium/lobelia mixtures
    seeds = [(r.uniform(x0, x1), r.uniform(y0, y1), r.choice(FLOWERS))
             for _ in range(3)]
    for _ in range(max(24, min(150, int(g.area * 4.5)))):
        for _ in range(6):
            px, py = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(px, py)): break
        else: continue
        w, h = r.uniform(.22, .4), r.uniform(.1, .22)
        z = float(ground(px, py)) + SOIL_DZ
        if r.random() < .8:
            col = min(seeds, key=lambda s: (px - s[0]) ** 2 + (py - s[1]) ** 2)[2]
        else:
            col = r.choice(FLOWERS)
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
            _dbl(m, "plastic", (px - ca, py - sa, z), (px + ca, py + sa, z),
                 (px + ca, py + sa, z + h), (px - ca, py - sa, z + h), col)


def build(cell, m, lod):
    sf = surfaces(cell)
    cb = cell_box(cell)
    r = rng("c-1_08", "park")

    # ---- gravel footpath across the lawn
    pts = [(x, y) for x, y in PATH if cb.contains(Point(x, y))]
    if len(pts) >= 2:
        m.ribbon("gravel", pts, 2.0, lambda xs, ys: ground(xs, ys) + PATH_DZ)

    # ---- flowerbeds at the west end
    for cx, cy, rad in BEDS:
        _flowerbed(m, cell, sf, cx, cy, rad, r)


def place(cell):
    sf = surfaces(cell)
    r = rng("c-1_08", "props")
    free = lambda x, y, mg=.5: (not R.in_lane(x, y, mg)) and \
        _cls(sf, x, y) in ("grass", "yard", "wood", "path_paved")

    # ---- benches north of the path, facing it
    for bx, by in ((-1916, 99.2), (-1881, 100.9), (-1846, 102.0)):
        if not free(bx, by): continue
        yield "furniture/bench_iron", bx, by, _z(sf, bx, by), \
            270 + r.uniform(-6, 6), 1.0

    # ---- bins at the path ends and in the middle
    for bx, by, nm in ((-1941.5, 97.0, "furniture/bin_stone"),
                       (-1866.0, 100.0, "furniture/bin_steel")):
        if not free(bx, by): continue
        yield nm, bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0

    # ---- park lanterns along the path
    for lx, ly in ((-1930.0, 96.3), (-1872.0, 98.6), (-1830.0, 100.6)):
        if not free(lx, ly): continue
        yield "lights/lamp_park", lx, ly, _z(sf, lx, ly), r.uniform(0, 360), 1.0

    # ---- picnic tables on the cafe terrace (w312687561, facing Буземска)
    b = next((b for b in D.buildings if b.id == "w312687561"), None)
    if b is None: return
    cb = cell_box(cell)
    for e in (b.edges or []):
        if not (e.get("road_dist") and e["road_dist"] < 12): continue
        ring = b.ring; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        nx, ny = e["normal"]; tx, ty = -ny, nx
        for t in (.1, .25, .4):
            x = p[0] + (q[0] - p[0]) * t + nx * 3.6
            y = p[1] + (q[1] - p[1]) * t + ny * 3.6
            if not cb.contains(Point(x, y)) or not free(x, y, 1.0): continue
            for k in (-1, 1):
                px, py = x + tx * k * 1.8, y + ty * k * 1.8
                if not free(px, py, 1.0): continue
                yield "furniture/picnic_table", px, py, _z(sf, px, py), \
                    r.uniform(0, 180), 1.0
            return