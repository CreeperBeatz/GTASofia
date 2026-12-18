"""c-1_30: the east end of Lyulin 6 — the 6-8 storey blocks along Николай Масалитинов and
Ген. Никола Генев, the 40. СУ „Луи Пастьор" school with its sports grounds, and the monument
to Louis Pasteur in the school yard.

The school ground has no mapped fence, so this file builds one: a metal rail fence along the
mapped school ring, clipped to the cell, with openings left at the mapped gates and wherever
the ring crosses a road. Plus the usual worn dirt paths from the open block faces, and a few
benches, bins and courtyard trees. Nothing enters a lane or a building.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_TREES = {"ash": 15.8, "maple": 12.7, "lime": 16.2, "spruce": 18.2, "poplar": 24.3}
_FENCE_COLORS = ["#54655a", "#5d6b52", "#6b6255", "#4f5d63"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    net = U(("path_paved", "pavement", "path_unpaved"))
    return sf, free, net


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _seg(free, x0, y0, x1, y1):
    """the segment if every sampled point stands on free ground, else a shorter centred piece"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1: return None
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1): return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _strip(m, free, x0, y0, x1, y1, w=1.5, dz=.09, mat="soil"):
    s = _seg(free, x0, y0, x1, y1)
    if not s: return False
    g = LineString([s[:2], s[2:]]).buffer(w / 2, cap_style=2).intersection(free)
    if g.is_empty or g.area < 4: return False
    m.drape(mat, g, dz, 1.5)
    return True


def _worn_paths(cell, m, sf, free, net):
    """dirt strips from every open face of a panel block toward the footpath network"""
    nb = shapely.union_all([shapely.buffer(net, 6)]) if not net.is_empty else None
    n_strips = 0
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 5: continue
        ring = b.ring
        cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
        r = rng(b.id, "worn")
        cands = []
        for e in b.edges:
            i = e["i"]
            if (e.get("party") or 0) > .5 or e["len"] < 7: continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 7: continue
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny
            reach = 0
            for k in (5, 9, 13, 17, 21, 25, 30):
                if free.contains(Point(mx + nx * k, my + ny * k)): reach = k
            if reach < 9: continue
            cands.append((reach, mx, my, nx, ny))
        cands.sort(reverse=True)
        for reach, mx, my, nx, ny in cands[:3]:
            ex, ey = mx + nx * reach, my + ny * reach
            if _strip(m, free, mx + nx * .9, my + ny * .9, ex, ey, w=1.6):
                n_strips += 1
                if nb is not None:
                    best, bd = None, 1e9
                    for g in _polys(net):
                        d = g.distance(Point(ex, ey))
                        if d < bd:
                            bd = d
                            best = g.exterior.interpolate(g.exterior.project(Point(ex, ey)))
                    if best is not None and bd < 26:
                        _strip(m, free, ex, ey, best.x, best.y, w=1.3)
            if n_strips > 13: return


def _school_fence(cell, m):
    """metal rail fence along the mapped school ring, clipped to the cell, open at gates and roads"""
    box = cell_box(cell).buffer(.05)
    gates = [(p["x"], p["y"]) for p in D.points.get("gate", []) if p.get("cell") == cell]
    for a in D.areas:
        if a.get("cell") != cell or a.get("kind") != "amenity=school": continue
        ring = a["ring"]
        pts = list(ring) + [ring[0]]
        color = _FENCE_COLORS[0]
        h = 2.0
        for ei in range(len(pts) - 1):
            p, q = pts[ei], pts[ei + 1]
            L = math.dist(p, q)
            if L < 1: continue
            n = max(2, math.ceil(L / .7))
            run = []
            for k in range(n + 1):
                t = k / n
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                good = box.contains(Point(x, y))
                if good and any(math.hypot(x - gx, y - gy) < 2.4 for gx, gy in gates): good = False
                if good and R.in_lane(x, y, .4): good = False
                if good:
                    run.append((x, y))
                elif run:
                    _fence_run(m, run, h, color, rng(a["id"], ei))
                    run = []
            if run: _fence_run(m, run, h, color, rng(a["id"], ei))


def _fence_run(m, run, h, color, r):
    """one continuous piece of fence: posts every ~3 m, three horizontal rails, per-chunk ground z"""
    color = r.choice(_FENCE_COLORS)
    s = 0.0
    chunk = [run[0]]
    for i in range(1, len(run)):
        s += math.dist(run[i - 1], run[i])
        chunk.append(run[i])
        if s >= 3.0 or i == len(run) - 1:
            (x0, y0), (x1, y1) = chunk[0], chunk[-1]
            L = math.hypot(x1 - x0, y1 - y0)
            if L >= 1.2:
                a = math.degrees(math.atan2(y1 - y0, x1 - x0))
                zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
                for xx, yy in ((x0, y0), (x1, y1)):
                    _pole(m, xx, yy, h, "metal_dark", .09, color)
                for vv in (h - .18, h * .55, .32):
                    m.box("metal", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .07), rot=a, color=color)
            chunk = [run[i]]
            s = 0.0


def build(cell, m, lod):
    if lod > 0: return
    sf, free, net = _site(cell)

    _worn_paths(cell, m, sf, free, net)
    _school_fence(cell, m)

    # gravel apron in front of the service building by the retail kiosk
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("industrial", "manufacture"): continue
        apron = b.poly().buffer(3.0).difference(b.poly().buffer(.2)).intersection(free)
        for p in _polys(apron):
            if p.area > 12: m.drape("gravel", p, .08, 2.5)


def place(cell):
    sf, free, net = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not R.in_lane(x, y, .4) and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches flanking the Pasteur monument and one by the retail kiosk
    for x, y, rot in [(-1843, 4533, 250), (-1851, 4537, 70), (-1950, 4556, 180)]:
        if ok(x, y, ("grass", "yard", "bare", "path_paved", "pavement")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    # bins at the two school gates inside this cell
    for x, y in [(-1906, 4505), (-1893, 4489)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # courtyard trees between the blocks
    r = rng(cell, "ctree")
    for x, y, h, sp in [(-1938, 4545, 13, "ash"), (-1912, 4470, 12, "maple"), (-1965, 4500, 14, "lime"),
                        (-1880, 4430, 12, "maple"), (-1945, 4585, 15, "ash"), (-1905, 4590, 13, "lime")]:
        if ok(x, y, ("grass", "yard", "bare")):
            out.append(("trees/" + sp, x, y, float(ground(x, y)) + .02, r.uniform(0, 360), h / _TREES[sp]))
    # transformer cabinet by the 26665788 stair core
    if ok(-1930, 4465, ("grass", "yard", "bare")):
        out.append(("furniture/cabinet", -1930, 4465, z(-1930, 4465), 90, 1.0))
    return out