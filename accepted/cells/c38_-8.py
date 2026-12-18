"""c38_-8: ж.к. Дървеница, the north-west cells of the quarter along бул. Андрей Ляпчев.

Five-to-seven storey blocks of 1995-2010 with small detached houses behind them, the
garage row at Зелена поляна, and the shop frontage on the boulevard. Yard life: worn
paths through the grass courts, clothes lines and tilled beds behind the small houses,
gravel apron at the garages, planters and a brunch terrace on the boulevard side.
All details are clipped to the real surfaces and never enter roads or buildings.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "parking": .06, "flowerbed": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_FENCE = ["#d8d4c8", "#8fa08e", "#b9b4a6", "#8a6a48"]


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
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground,
    else a shorter centred piece, else None"""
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


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .5))


def _fence(m, x0, y0, x1, y1, color):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _ent_pt(b, edge, at, off=0.0):
    """a point "at" metres along edge "edge", pushed "off" metres out of the building"""
    ring = b["ring"] if isinstance(b, dict) else b.ring
    edges = b["edges"] if isinstance(b, dict) else b.edges
    e = next((e for e in edges if e["i"] == edge), None)
    if e is None or edge >= len(ring): return None
    p, q = ring[edge], ring[(edge + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 1e-6: return None
    t = min(max(at / L, 0.0), 1.0)
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = e["normal"]
    return x + nx * off, y + ny * off, math.degrees(math.atan2(ny, nx))


def _road_edge(b, min_len=20.0):
    """the road-nearest edge at least min_len long (else the road-nearest edge):
    (edge dict, midpoint, edge length, along-edge unit dir)"""
    ring = b["ring"] if isinstance(b, dict) else b.ring
    es = b["edges"] if isinstance(b, dict) else b.edges
    cands = [e for e in es if e.get("road_dist", 99) < 30 and e["len"] >= min_len] or \
            [e for e in es if e.get("road_dist", 99) < 30] or es
    e = min(cands, key=lambda e: e.get("road_dist", 99))
    i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    return e, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), L, ((q[0] - p[0]) / L, (q[1] - p[1]) / L)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- yard life behind the small houses (detached rows at the west)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "detached", "semidetached_house") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .28, 3.2), math.sin(ang) * min(L * .28, 3.2)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 2.6, c.y - 2, c.x + 2.6, c.y + 2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .4:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):                               # deep enough that all corners stay off the house
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .35 and L > 9:
            s = _seg(free, mx - math.cos(ang) * L * .4, my - math.sin(ang) * L * .4,
                     mx + math.cos(ang) * L * .4, my + math.sin(ang) * L * .4)
            if s: _fence(m, *s, r.choice(_FENCE))

    # ---- the big blocks: a worn path across the court + the odd tilled bed
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("apartment", "residential") or (b.get("levels") or 0) < 4: continue
        zone = b.poly().buffer(9).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 120]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "court")
        mx, my, ang, L = _long_edge(yard)
        if L > 10 and r.random() < .6:                              # worn path along the long axis
            w = 1.15
            ca, sa = math.cos(ang), math.sin(ang)
            strip = sbox(-L * .42, -w / 2, L * .42, w / 2)
            from shapely import affinity
            strip = affinity.translate(affinity.rotate(strip, math.degrees(ang), origin=(0, 0)), mx, my)
            strip = strip.intersection(free)
            if not strip.is_empty and strip.area > 12:
                m.drape("paving_slab", strip, .08, 2.0)
        if r.random() < .3:                                         # one small bed at a court corner
            bed = yard.buffer(-2.0).intersection(sbox(mx - 2.2, my - 1.6, mx + 2.2, my + 1.6))
            if not bed.is_empty and bed.area > 8:
                _garden(m, bed, r)

    # ---- garages at the west end: gravel apron in front
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garage", "garages"): continue
        apron = b.poly().buffer(3.5).difference(b.poly().buffer(.2)).intersection(free)
        if not apron.is_empty and apron.area > 15:
            m.drape("gravel", apron, .08, 2.5)

    # ---- boulevard frontage: planter boxes along the shop row
    for b in D.in_cell("buildings", cell):
        if b["id"] not in ("w166110202", "w1193322232"): continue
        re = _road_edge(b)
        if not re: continue
        e, (mx_, my_), eL, (dx, dy) = re
        nx, ny = e["normal"]
        a = math.degrees(math.atan2(ny, nx))
        ts = (-.36 * eL, -.12 * eL, .12 * eL, .36 * eL) if b["id"] == "w166110202" else (-.22 * eL, .22 * eL)
        for t in ts:
            px, py = mx_ + nx * 4.6 + dx * t, my_ + ny * 4.6 + dy * t
            if not box.contains(Point(px, py)): continue
            if _cls(sf, px, py) not in (None, "pavement", "yard", "grass", "bare", "parking"): continue
            z = ground(px, py)
            m.box("concrete", (px, py, z + .28), (1.5, .55, .56), rot=a, color="#b9b4a6")
            kit.add(m, "tree/shrub", 0, pos=(px, py, z + .5), rot=0, scale=.38)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        if R.in_lane(x, y, .3): return False
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)
    out = []
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- AsaP Brunch: two terrace tables on the pavement side (poi edge 0 at 12.56)
    b = bs.get("w1193322232")
    if b:
        for t in (10.6, 14.4):
            p = _ent_pt(b, 0, t, 3.8)
            if p and ok(p[0], p[1], ("pavement", "yard", "grass")):
                out.append(("furniture/picnic_table", p[0], p[1], z(p[0], p[1]), p[2], 1.0))

    # ---- benches by the entrances of the tall blocks along the boulevard
    for bid, edge, at in (("w226071702", 3, 22.0), ("w166110202", 3, 5.0), ("w1499708406", 6, 8.4)):
        b = bs.get(bid)
        if not b: continue
        p = _ent_pt(b, edge, at, 2.2)
        if p and ok(p[0], p[1], ("pavement", "yard", "grass", "bare")):
            out.append(("furniture/bench", p[0], p[1], z(p[0], p[1]), p[2] + 180, 1.0))

    # ---- bins: garages, and by the court of the 1968 block at the north-east
    for bid, edge, at in (("w1193299198", None, None), ("w226071649", None, None)):
        b = bs.get(bid)
        if not b: continue
        ring = b["ring"]
        cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
        e = min(b["edges"], key=lambda e: e.get("road_dist", 99))
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        if nx * (mx_ - cx) + ny * (my_ - cy) < 0: nx, ny = -nx, -ny
        px, py = mx_ + nx * 2.0, my_ + ny * 2.0
        if ok(px, py):
            out.append(("furniture/bin_steel", px, py, z(px, py), 0, 1.0))

    # ---- one bin and a bench at the bus crossing by the zebras (Зелена поляна corner)
    for x, y, name in ((5942.5, -3053.0, "bench"), (5938.0, -3067.5, "bin_steel")):
        if ok(x, y, ("pavement", "path_paved", "yard", "grass")):
            out.append(("furniture/" + name, x, y, z(x, y), 90 if name == "bench" else 0, 1.0))
    return out