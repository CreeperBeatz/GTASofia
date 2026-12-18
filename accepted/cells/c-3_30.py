"""c-3_30: the west end of Lyulin 8 — blocks 807 / 807П / 808, the 9-storey point block on
Ген. Казимир Ернрот, and the old workshop / low-house strip along бул. Царица Йоанна and
ул. Ген. Асен Николов (fuel station, car repair, substations, a construction site).

Yard life the generic modules leave empty: worn dirt paths from every open block face toward
the footpath network, clothes lines, tilled beds, wood piles and low fences behind the small
houses, a gravel apron at the workshops, and the roadside billboard by the metro entrance.
Everything is clipped to real free ground and never enters a lane or a building.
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
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_TREES = {"ash": 15.8, "maple": 12.7, "lime": 16.2, "spruce": 18.2, "poplar": 24.3}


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
                # carry the walk on to the nearest mapped footpath, if one is close
                if nb is not None:
                    q = net.exterior if net.geom_type == "Polygon" else None
                    best, bd = None, 1e9
                    geoms = _polys(net)
                    for g in geoms:
                        d = g.distance(Point(ex, ey))
                        if d < bd:
                            bd = d
                            best = g.exterior.interpolate(g.exterior.project(Point(ex, ey)))
                    if best is not None and bd < 26:
                        _strip(m, free, ex, ey, best.x, best.y, w=1.3)
            if n_strips > 13: return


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


def _garden(m, poly, r):
    m.drape("soil", poly, .10, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .5))


def _billboard(m, x, y, ang):
    """roadside billboard: two posts, frame, one blank faded panel facing the road"""
    z = ground(x, y)
    w, h = 6.0, 3.0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (-1, 1):
        px, py = x + ca * s * (w / 2 - .6), y + sa * s * (w / 2 - .6)
        m.box("metal_dark", (px, py, z + 1.6), (.22, .22, 3.2))
    m.box("metal", (x, y, z + 3.2 + h / 2), (w, .18, h), rot=ang, color="#8f8c85")
    m.box("flat", (x - sa * .11, y + ca * .11, z + 3.2 + h / 2), (w - .5, .04, h - .4), rot=ang, color="#b8b0a0")


def build(cell, m, lod):
    if lod > 0: return
    sf, free, net = _site(cell)
    box = cell_box(cell)

    _worn_paths(cell, m, sf, free, net)

    # ---- yard life behind the small houses of the old strip (south-west corner)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 30]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        if r.random() < .6:
            x0, y0 = c.x + r.uniform(-3, 3), c.y + r.uniform(-3, 3)
            a = r.uniform(0, math.pi)
            s = _seg(free, x0 - math.cos(a) * 3, y0 - math.sin(a) * 3, x0 + math.cos(a) * 3, y0 + math.sin(a) * 3)
            if s: _clothesline(m, *s, r)
        if r.random() < .5:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 2.6, c.y - 2, c.x + 2.6, c.y + 2))
            if not bed.is_empty and bed.area > 8: _garden(m, bed, r)
        if r.random() < .45:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = math.atan2(c.y - ext[1], c.x - ext[0]) + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            wx, wy = ext[0] + (c.x - ext[0]) * .25, ext[1] + (c.y - ext[1]) * .25
            corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
            if all(free.contains(Point(*q)) for q in corners):
                m.box("wood", (wx, wy, ground(wx, wy) + .3), (1.15, .7, .6), rot=math.degrees(fa), color="#7d6046")

    # ---- gravel apron in front of the workshops along the strip
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("industrial", "manufacture"): continue
        apron = b.poly().buffer(3.0).difference(b.poly().buffer(.2)).intersection(free)
        for p in _polys(apron):
            if p.area > 12: m.drape("gravel", p, .08, 2.5)

    # ---- the billboard by the metro entrance on bul. Царица Йоанна
    bx, by = -2392.0, 4476.0
    if free.contains(Point(bx, by)) and not R.in_lane(bx, by, 1.0):
        _billboard(m, bx, by, 145.0)




def place(cell):
    sf, free, net = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not R.in_lane(x, y, .4) and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches where the worn walks meet the footpaths, by the 808 shops and the tower entrance
    for x, y, rot in [(-2258, 4536, 200), (-2246, 4541, 160), (-2296, 4516, 90), (-2216, 4552, 250)]:
        if ok(x, y, ("grass", "yard", "bare", "path_paved", "pavement")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    # a bin by the shop entrance of 808 and one at the strip's crossroads
    for x, y in [(-2252, 4543), (-2262, 4428)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # courtyard trees where the blocks leave a bare gap
    r = rng(cell, "ctree")
    for x, y, h, sp in [(-2283, 4560, 14, "ash"), (-2240, 4560, 12, "maple"), (-2300, 4545, 15, "lime"),
                        (-2210, 4516, 11, "maple"), (-2260, 4505, 13, "ash"), (-2330, 4490, 16, "poplar")]:
        if ok(x, y, ("grass", "yard", "bare")):
            out.append(("trees/" + sp, x, y, float(ground(x, y)) + .02, r.uniform(0, 360), h / _TREES[sp]))
    # transformer cabinet near the 807 stair core, as on every Lyulin yard
    if ok(-2212, 4556, ("grass", "yard", "bare")):
        out.append(("furniture/cabinet", -2212, 4556, z(-2212, 4556), 90, 1.0))
    return out