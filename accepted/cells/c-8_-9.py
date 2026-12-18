"""c-8_-9: the hillside above Boyana - old Belovodski village street and new villas.

Стара Беловодска keeps its old character: dry-stone garden walls along a few plots,
clothes lines and tilled beds behind the houses. The new villas on Планинарска песен
get worn dirt paths, wood piles, tyres and low fences; one plot has a swimming pool
with a paved deck. The Акация track stays rough - tyres and a clothes line only.
Nothing stands in a traffic lane; all heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#d8d3c8"]
_FENCE = ["#d8d4c8", "#8fa08e", "#b9b4a6", "#8a6a48"]
_STONE = ["#a29b91", "#aaa398", "#989187", "#aea79b", "#9b948a"]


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
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _near_road(x, y, roads):
    """(name, kind, distance) of the nearest road centre line"""
    best = None
    for rd in roads:
        for a, b in zip(rd["pts"][:-1], rd["pts"][1:]):
            ls = LineString([a, b])
            d = ls.distance(Point(x, y))
            if best is None or d < best[2]: best = ((rd.get("tags") or {}).get("name"), rd["kind"], d)
    return best


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _seg(free, x0, y0, x1, y1):
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground, else a shorter centred piece, else None"""
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    if r.random() < .5:
        for k in range(r.randint(1, 3)):
            tx, ty = x + r.uniform(-1, 1), y + r.uniform(-1, 1)
            m.revolve("rubber", [(.05, 0), (.3, .02), (.32, .1), (.05, .12)], (tx, ty, ground(tx, ty)), 10, "#3a3a38")


def _tyres(m, x, y, r):
    """a border of half-buried tyres, painted or black"""
    n = r.randint(3, 6)
    a = r.uniform(0, math.pi)
    for k in range(n):
        tx, ty = x + math.cos(a) * k * .62, y + math.sin(a) * k * .62
        col = r.choice(["#3a3a38", "#7c3f34", "#31465e", "#4a4a46"])
        m.revolve("rubber", [(.05, 0), (.31, .02), (.33, .1), (.05, .12)], (tx, ty, ground(tx, ty) - .02), 10, col)


def _garden(m, poly, r):
    """tilled beds with a low border: soil, ridges, a couple of shrubs"""
    m.drape("soil", poly, .09, 2.0)
    p = poly.representative_point()
    q = poly.intersection(sbox(p.x - 1.8, p.y - 1.3, p.x + 1.8, p.y + 1.3))
    if q.is_empty: return
    pt = q.representative_point()
    kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .5))
    if r.random() < .5:
        m.box("soil", (pt.x, pt.y + .8, ground(pt.x, pt.y) + .16), (2.4, .3, .14), rot=r.uniform(0, 180), color="#6b5138")


def _fence(m, x0, y0, x1, y1, kind, color):
    """low garden edge: kind 0 wood posts+rails, 1 concrete garden wall, 2 wire on steel posts"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if kind == 1:
        z = ground(mx, my)
        m.box("plaster", (mx, my, z + .28), (L, .16, .56), rot=a, color=color)
        m.box("concrete", (mx, my, z + .58), (L, .22, .06), rot=a, color="#b0aca2")
        return
    h = 1.05 if kind == 0 else 1.25
    n = max(2, round(L / (2.4 if kind == 0 else 3.0)))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood" if kind == 0 else "metal_dark", .09 if kind == 0 else .06, color if kind == 0 else None)
    zm = ground(mx, my)
    if kind == 0:
        for vv in (h - .12, h * .52):
            m.box("wood", (mx, my, zm + vv), (L, .05, .1), rot=a, color=color)
    else:
        for vv in (h - .1, h * .55):
            m.tube("metal_dark", [(x0, y0, zm + vv), (mx, my, zm + vv - .06), (x1, y1, zm + vv)], .012, 4, "#6a6d66")


def _stone_wall(m, x0, y0, x1, y1, r):
    """dry-stone garden wall of the old village: rough blocks, uneven top, no mortar"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.2: return
    a = math.atan2(y1 - y0, x1 - x0)
    n = max(2, round(L / .9))
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        px, py = x0 + (x1 - x0) * (t0 + t1) / 2, y0 + (y1 - y0) * (t0 + t1) / 2
        h = r.uniform(.62, .95)
        m.box("stone", (px, py, ground(px, py) + h / 2 - .05), ((t1 - t0) * L + .04, r.uniform(.24, .34), h),
              rot=math.degrees(a) + r.uniform(-2, 2), color=r.choice(_STONE))
    if r.random() < .5:                                                       # a plastered patch
        px, py = x0 + (x1 - x0) * r.uniform(.2, .8), y0 + (y1 - y0) * r.uniform(.2, .8)
        m.box("plaster", (px, py, ground(px, py) + .3), (r.uniform(.8, 1.4), .3, .5), rot=math.degrees(a), color="#d8d2c2")


def _worn_path(m, free, x0, y0, x1, y1):
    """the dirt track people actually walk: door to gate, worn into the grass"""
    s = _seg(free, x0, y0, x1, y1)
    if not s: return
    x0, y0, x1, y1 = s
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2: return
    a = math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(a) * .55, math.cos(a) * .55
    ring = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
    poly = shapely.Polygon(ring).intersection(free.buffer(.4))
    if poly.is_empty or poly.area < 3: return
    m.drape("leaves_ground", poly, .085, 1.5, color="#9d927c")


def _front(b):
    """(midpoint, outward normal, wall length, road_dist) of the main (door) edge"""
    me = b.main_edge()
    if me is None: return None
    i = me["i"]; ring = b.ring
    p, q = ring[i], ring[(i + 1) % len(ring)]
    Lw = math.hypot(q[0] - p[0], q[1] - p[1])
    nx, ny = (q[1] - p[1]) / Lw, -(q[0] - p[0]) / Lw
    cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
    if nx * ((p[0] + q[0]) / 2 - cx) + ny * ((p[1] + q[1]) / 2 - cy) < 0: nx, ny = -nx, -ny
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (nx, ny), Lw, me.get("road_dist") or 12, (p, q)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    roads = D.in_cell("roads", cell)

    # ---- the swimming pool: paved deck around the water, nothing in the water
    w = sf.get("water")
    if w is not None and not w.is_empty:
        deck = w.buffer(1.6).difference(w.buffer(.15)).intersection(free)
        if not deck.is_empty and deck.area > 8:
            m.drape("paving_slab", deck, .13, 2.0)

    for b in D.in_cell("buildings", cell):
        kind = b.get("kind") or ""
        r = rng(b.id, "yard")
        if kind in ("garage", "garages"):
            apron = b.poly().buffer(3.2).difference(b.poly().buffer(.2)).intersection(free)
            if not apron.is_empty and apron.area > 12:
                m.drape("gravel", apron, .08, 2.5)
            continue
        if (b.get("levels") or 9) > 3 or kind in ("shed",): continue
        fr = _front(b)
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 30]
        if not parts:
            continue
        yard = max(parts, key=lambda p: p.area)
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        near = _near_road(c.x, c.y, roads)
        street = (near or (None, None, 99))[0]

        # ---- worn path from the door side towards the street
        if fr is not None and r.random() < .6:
            (wx, wy), (nx, ny), Lw, d, _ = fr
            _worn_path(m, free, wx + nx * 1.2, wy + ny * 1.2, wx + nx * (min(d, 16) + 1.5), wy + ny * (min(d, 16) + 1.5))

        # ---- clothes line along the long axis of the yard
        if r.random() < .45 and L > 7:
            hx, hy = math.cos(ang) * min(L * .28, 3.2), math.sin(ang) * min(L * .28, 3.2)
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)

        # ---- tilled bed in the far corner
        if r.random() < .42:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 2.8, c.y - 2.2, c.x + 2.8, c.y + 2.2))
            if not bed.is_empty and bed.area > 9:
                _garden(m, bed, r)

        # ---- wood pile / tyres near the side of the house
        if r.random() < .35:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.7, .7) for v in (-.5, .5)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break

        # ---- one low garden edge along the yard boundary facing away from the house
        if r.random() < .4 and L > 8:
            kind_f = r.choices([0, 1, 2], [.4, .35, .25])[0]
            col = r.choice(_FENCE) if kind_f != 1 else r.choice(["#d8d2c2", "#cfc9b8", "#dcd6c6"])
            s = _seg(free, mx - math.cos(ang) * L * .38, my - math.sin(ang) * L * .38,
                     mx + math.cos(ang) * L * .38, my + math.sin(ang) * L * .38)
            if s: _fence(m, *s, kind_f, col)

        # ---- old village street: dry-stone wall along the front plot line
        if fr is not None and street == "Стар Беловодски път" and r.random() < .55:
            (wx, wy), (nx, ny), Lw, d, (p, q) = fr
            off = min(d * .55, 3.2)
            t0, t1 = .1 + r.uniform(0, .12), .68 + r.uniform(0, .18)
            a = (p[0] + (q[0] - p[0]) * t0 + nx * off, p[1] + (q[1] - p[1]) * t0 + ny * off)
            bq = (p[0] + (q[0] - p[0]) * t1 + nx * off, p[1] + (q[1] - p[1]) * t1 + ny * off)
            s = _seg(free, a[0], a[1], bq[0], bq[1])
            if s and math.hypot(s[2] - s[0], s[3] - s[1]) > 3:
                _stone_wall(m, s[0], s[1], s[2], s[3], r)

        # ---- the rough track: tyre borders instead of fences
        if fr is not None and street == "Акация" and r.random() < .6:
            (wx, wy), (nx, ny), Lw, d, _ = fr
            px, py = wx + nx * min(d * .5, 2.5), wy + ny * min(d * .5, 2.5)
            if free.contains(Point(px, py)):
                _tyres(m, px - 1.2, py - .6, r)

        # ---- hedge along the front garden for a few new villas
        if fr is not None and street != "Стар Беловодски път" and r.random() < .28 and fr[3] < 16:
            (wx, wy), (nx, ny), Lw, d, (p, q) = fr
            if Lw > 5:
                off = min(d * .5, 3.0)
                t0, t1 = .12 + r.uniform(0, .1), .62 + r.uniform(0, .2)
                P = [(p[0] + (q[0] - p[0]) * t + nx * off, p[1] + (q[1] - p[1]) * t + ny * off) for t in (t0, (t0 + t1) / 2, t1)]
                if all(free.contains(Point(*xy)) for xy in P):
                    zs = [float(ground(*xy)) + .06 for xy in P]
                    kit.hedge(m, P, zs, r.uniform(.9, 1.3), 0, r, half=.3)


def place(cell):
    sf, free = _site(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not R.in_lane(x, y) and (want is None or c in want)
    out = []
    for b in D.in_cell("buildings", cell):
        kind = b.get("kind") or ""
        r = rng(b.id, "car")
        if kind in ("garage", "garages"):
            x, y = b.centre
            px, py = x + r.uniform(-3, 3), y - 4.5
            if ok(px, py, ("yard", "bare", "grass")):
                out.append(("vehicles/" + r.choice(["logan", "hatch", "saloon"]), px, py, z(px, py), r.uniform(0, 360), 1.0))
            continue
        if (b.get("levels") or 9) > 2 or r.random() < .55: continue
        fr = _front(b)
        if fr is None: continue
        (wx, wy), (nx, ny), Lw, d, (p, q) = fr
        if Lw < 4: continue
        dd = min(d, 15) * r.uniform(.45, .7)
        px, py = wx + nx * dd + (q[0] - p[0]) / Lw * r.uniform(-2, 2), wy + ny * dd + (q[1] - p[1]) / Lw * r.uniform(-2, 2)
        if not ok(px, py, ("yard", "bare", "grass", "path_unpaved")): continue
        out.append(("vehicles/" + r.choice(["logan", "hatch", "saloon", "compact", "wagon", "suzuki", "punto"]),
                    px, py, z(px, py), math.degrees(math.atan2(ny, nx)) + r.choice([0, 180]) + r.uniform(-8, 8), 1.0))
    # a bench by the pool deck
    w = sf.get("water")
    if w is not None and not w.is_empty:
        c = w.representative_point()
        bx, by = c.x + 3.5, c.y + 2.0
        if ok(bx, by, ("yard", "grass", "bare")):
            out.append(("furniture/bench", bx, by, z(bx, by), 250, 1.0))
    return out