"""c21_20 - Centre / Vazrazhdane East: old low-rise quarter around Пиротска.

Cell details: courtyard life in the three big perimeter-block yards (worn dirt
paths, clothes lines, small fenced garden plots, benches under the limes),
a modest memorial plaza for the Сергей Румянцев plaque on pedestrian Пиротска,
planters and a bench by it, churchyard flowerbeds and shrubs, vending machines
by the Женски пазар tram stop. Nothing in traffic lanes (R.in_lane / push_out),
all heights from ground(). Deterministic: rng("c21_20", ...).
"""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point, LineString
from ks import ground, rng, surfaces, D
from ks import roads as R

CELL = "c21_20"
_S = {}


def _sf():
    if "sf" not in _S:
        _S["sf"] = surfaces(CELL)
    return _S["sf"]


def _houses():
    if "hs" not in _S:
        _S["hs"] = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == CELL])
    return _S["hs"]


def _free(x, y, kinds=("yard", "grass", "path_paved", "pavement"), lane=.5):
    """A spot for small details: not in a lane, not in a building, on open ground."""
    if R.in_lane(x, y, lane):
        return False
    if _houses().buffer(-.4).contains(Point(x, y)):
        return False
    sf = _sf()
    return any(sf.get(k) and sf[k].contains(Point(x, y)) for k in kinds)


def _free_pts(pts, kinds=("yard", "grass", "path_paved", "pavement"), lane=.5):
    """Every one of these points must be free (for long features: lines, plots, paths)."""
    return all(_free(x, y, kinds, lane) for x, y in pts)


def _seg(x, y, ang, L, step=.7):
    a = math.radians(ang)
    n = max(2, int(L / step) + 1)
    return [(x + math.cos(a) * L * i / (n - 1), y + math.sin(a) * L * i / (n - 1)) for i in range(n)]


def _z(x, y):
    """Detail base height: +.13 where there is pavement, else terrain."""
    sf = _sf()
    z = float(ground(x, y))
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g and g.contains(Point(x, y)):
            return z + .13
    return z


def _path(m, pts, w=.9, dz=.085):
    """A worn footpath draped on the terrain; skips only the pieces that are blocked."""
    for a, b in zip(pts, pts[1:]):
        seg = _seg(a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
                   math.hypot(b[0] - a[0], b[1] - a[1]))
        if not _free_pts(seg, kinds=("yard", "grass", "path_paved", "pavement", "parking"), lane=.5):
            continue
        g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2)
        m.drape("soil", g, dz, 2.5)


def _clothes_line(m, x, y, ang, L, r, full=True):
    """Two poles and two wires with a few pieces of washing."""
    z = float(ground(x, y))
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    for s in (0.0, L):
        px, py = x + dx * s, y + dy * s
        m.tube("wood", [(px, py, z), (px, py, z + 2.3)], .045, 5)
    cols = ["#c9c2b2", "#a9b2ba", "#b3a48f", "#c4b7a0", "#9aa5a0", "#bfb4a6"]
    for hgt in (1.7, 2.05):
        m.tube("metal_dark", [(x, y, z + hgt), (x + dx * L, y + dy * L, z + hgt)], .013, 4)
        if not full:
            continue
        n = r.randint(2, 4)
        for i in range(n):
            s = L * (i + 1) / (n + 1) + r.uniform(-.35, .35)
            px, py = x + dx * s, y + dy * s
            wd, hg = r.uniform(.65, 1.05), r.uniform(.55, .8)
            m.box("fabric", (px, py, z + hgt - hg / 2 - .03), (wd, .03, hg), ang, color=r.choice(cols))


def _plot(m, x, y, w, d, ang, r, full=True):
    """A small fenced garden plot: soil, low board fence, corner posts, a few bushes."""
    z = float(ground(x, y))
    g = affinity.rotate(affinity.translate(shapely.box(-w / 2, -d / 2, w / 2, d / 2), x, y), ang, origin=(x, y))
    m.drape("soil", g, .045, 2.0)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    fence = r.choice(["#8a7355", "#7d6a50", "#93805f"])
    for sx, sy, L in ((0, -d / 2, w), (0, d / 2, w), (-w / 2, 0, d), (w / 2, 0, d)):
        px, py = x + sx * ca - sy * sa, y + sx * sa + sy * ca
        rot = (ang + (0 if sy else 90)) % 180
        m.box("wood", (px, py, z + .45), (L, .05, .82), rot, color=fence)
    for cx, cy in ((-w / 2, -d / 2), (w / 2, -d / 2), (-w / 2, d / 2), (w / 2, d / 2)):
        px, py = x + cx * ca - cy * sa, y + cx * sa + cy * ca
        m.box("wood", (px, py, z + .5), (.09, .09, 1.0), ang, color="#6e5c44")
    if not full:
        return
    for _ in range(r.randint(2, 4)):
        u, v = r.uniform(-w / 2 + .6, w / 2 - .6), r.uniform(-d / 2 + .6, d / 2 - .6)
        px, py = x + u * ca - v * sa, y + u * sa + v * ca
        s = r.uniform(.35, .6)
        m.box("flat", (px, py, z + .12 + s / 2), (s, s * r.uniform(.8, 1.2), s), r.uniform(0, 90),
              color=r.choice(["#5c6e48", "#66784e", "#54644a"]))


def _planter(m, x, y, rot, r):
    """Concrete planter with a clipped bush, for the pedestrian street."""
    z = _z(x, y)
    m.box("concrete", (x, y, z + .22), (1.5, .55, .44), rot, color="#b6b0a2")
    m.box("flat", (x, y, z + .62), (1.25, .45, .42), rot, color=r.choice(["#5c6e48", "#54644a", "#66784e"]))


def build(cell, m, lod):
    r = rng("c21_20", "details")
    full = lod == 0

    # ---- worn footpaths through the three big yards -------------------------
    for pts, w in (([(2506, 2510), (2510, 2518), (2518, 2526), (2526, 2534), (2534, 2542), (2542, 2550)], .9),
                   ([(2530, 2506), (2538, 2506), (2546, 2506)], .9),
                   ([(2414, 2506), (2418, 2514), (2426, 2526), (2438, 2538), (2446, 2546)], .9),
                   ([(2482, 2434), (2490, 2434), (2498, 2434), (2506, 2438)], .9),
                   ([(2486, 2462), (2500, 2464), (2514, 2468)], 1.4)):
        _path(m, pts, w=w, dz=.155 if w > 1 else .085)

    # ---- memorial plaza on pedestrian Пиротска (Сергей Румянцев) ------------
    g = Point(2489, 2463).buffer(3.4, resolution=12)
    m.drape("paving_slab", g, .155, 2.0)
    if full:
        m.drape("kerb", Point(2489, 2463).buffer(3.6, resolution=12).difference(g), .17, 2.0)

    # ---- clothes lines and garden plots in the yards -------------------------
    for x, y, ang, L in ((2510, 2546, 0, 8), (2520, 2538, 0, 7), (2414, 2518, 0, 8), (2490, 2434, 0, 8),
                         (2526, 2546, 90, 6), (2534, 2558, 0, 6)):
        if _free_pts(_seg(x, y, ang, L)):
            _clothes_line(m, x, y, ang, L, r, full)
    for x, y, w, d, ang in ((2510, 2514, 4, 3, 0), (2538, 2530, 3.5, 3, 90),
                            (2442, 2542, 4, 3, 0), (2470, 2418, 4, 3.5, 0), (2518, 2422, 3, 3, 90)):
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        corners = [(x + u * ca - v * sa, y + u * sa + v * ca)
                   for u in (-w / 2, 0, w / 2) for v in (-d / 2, 0, d / 2)]
        if _free_pts(corners):
            _plot(m, x, y, w, d, ang, r, full)

    # ---- planters and a low kerb seat by the memorial -------------------------
    for x, y, rot in ((2486, 2466, 15), (2482, 2466, 165)):
        if _free(x, y, kinds=("pavement", "path_paved")):
            _planter(m, x, y, rot, r)

    # ---- churchyard: flowerbeds by the west face of the cathedral -------------
    if full:
        for cx, cy, rx in ((2578, 2476, 1.9), (2580, 2496, 1.6)):
            if _free(cx, cy):
                m.drape("soil", Point(cx, cy).buffer(rx, resolution=10), .085, 1.5)
                for _ in range(10):
                    a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, rx - .4)
                    px, py = cx + rr * math.cos(a), cy + rr * math.sin(a)
                    if not _free(px, py):
                        continue
                    m.box("flat", (px, py, _z(px, py) + .16), (.3, .3, .18), r.uniform(0, 90),
                          color=r.choice(["#7a6a4a", "#5c6e48", "#8a7a52"]))


def place(cell):
    r = rng("c21_20", "props")

    # vending machines by the Женски пазар tram stop
    for x, y in ((2431.9, 2544.5), (2432.8, 2545.4), (2431.4, 2543.9)):
        p = (x, y) if not R.in_lane(x, y, .3) else R.push_out(x, y, 1.0)
        if p and not _houses().buffer(-.3).contains(Point(*p)):
            yield "furniture/cabinet", p[0], p[1], _z(*p), 225, 1.0

    # benches under the trees in the yards and on Пиротска
    for x, y, rot in ((2517, 2558, 180), (2540, 2531, 0), (2421, 2512, 90),
                      (2483, 2468, 0), (2575, 2490, 180), (2494, 2443, 200), (2526, 2546, 90)):
        if _free(x, y):
            yield "furniture/bench", x, y, _z(x, y), rot, 1.0

    # picnic table in the south yard
    if _free(2490, 2437):
        yield "furniture/picnic_table", 2490, 2437, _z(2490, 2437), 25, 1.0

    # scattered shrubs: yard edges, corners, churchyard
    for x, y in ((2523, 2510), (2508, 2556), (2560, 2498), (2588, 2502),
                 (2532, 2420), (2444, 2478), (2456, 2586), (2518, 2534),
                 (2534, 2522), (2546, 2546), (2558, 2546), (2570, 2482),
                 (2450, 2554), (2426, 2546), (2434, 2510), (2546, 2570),
                 (2594, 2518), (2410, 2490), (2478, 2474), (2554, 2534)):
        if _free(x, y):
            nm = "trees/shrub_b" if r.random() < .3 else "trees/shrub"
            yield nm, x, y, _z(x, y), r.uniform(0, 360), r.uniform(.8, 1.25)