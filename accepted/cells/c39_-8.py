"""c39_-8: the heart of ж.к. Дървеница - the 2005-2007 blocks around бул. Андрей Ляпчев /
Зелена поляна, the kindergarten at the north-west corner, бл. 49 on the east, two
vehicle-inspection yards on the lane at the east edge.

Yard life: worn paths through the courts, beds and clothes lines by the small houses,
a railed sandbox and a slide at the kindergarten, entrance paths with flower beds at
бл. 49, gravel aprons and trash bags at the inspection stations, a brunch terrace by
the restaurant. All details are clipped to the real surfaces; nothing enters roads.
"""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "parking": .06, "flowerbed": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_FENCE = ["#d8d4c8", "#8fa08e", "#b9b4a6", "#8a6a48"]
_INSP = ("w362863756", "w1185556235")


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


def _fence(m, x0, y0, x1, y1, color, h=1.05):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.0: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _fence_loop(m, poly, color, h=1.05):
    c = list(poly.exterior.coords)
    for i in range(len(c) - 1):
        _fence(m, c[i][0], c[i][1], c[i + 1][0], c[i + 1][1], color, h)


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


def _out_pt(b, off):
    """a point "off" metres out from the middle of the road-nearest edge"""
    ring = b["ring"] if isinstance(b, dict) else b.ring
    e = min(b["edges"] if isinstance(b, dict) else b.edges, key=lambda e: e.get("road_dist", 99))
    i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
    mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    if nx * (mx_ - cx) + ny * (my_ - cy) < 0: nx, ny = -nx, -ny
    return mx_ + nx * off, my_ + ny * off, math.degrees(math.atan2(ny, nx)), (q[0] - p[0], q[1] - p[1]), e


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)

    # ---- yard life behind the small houses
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
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .35 and L > 9:
            s = _seg(free, mx - math.cos(ang) * L * .4, my - math.sin(ang) * L * .4,
                     mx + math.cos(ang) * L * .4, my + math.sin(ang) * L * .4)
            if s: _fence(m, *s, r.choice(_FENCE))

    # ---- the big blocks: worn path across the court, one bed at a corner
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("apartment", "residential") or (b.get("levels") or 0) < 4: continue
        zone = b.poly().buffer(9).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 120]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "court")
        mx, my, ang, L = _long_edge(yard)
        if L > 10 and r.random() < .6:
            hx, hy = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - hx, my - hy, mx + hx, my + hy)
            if s:
                g = sbox(-math.hypot(s[2] - s[0], s[3] - s[1]) / 2 - .2, -.6,
                         math.hypot(s[2] - s[0], s[3] - s[1]) / 2 + .2, .6)
                g = affinity.translate(affinity.rotate(g,
                                    math.degrees(math.atan2(s[3] - s[1], s[2] - s[0])), origin=(0, 0)),
                                    (s[0] + s[2]) / 2, (s[1] + s[3]) / 2)
                g = g.intersection(free)
                if not g.is_empty and g.area > 12:
                    m.drape("paving_slab", g, .08, 2.0)
        if r.random() < .3:
            bed = yard.buffer(-2.0).intersection(sbox(mx - 2.2, my - 1.6, mx + 2.2, my + 1.6))
            if not bed.is_empty and bed.area > 8:
                _garden(m, bed, r)

    # ---- kindergarten (Alekids Academy): railed sandbox + rubber mat in its south yard
    b = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w439814916"), None)
    if b:
        r = rng(b["id"], "kg")
        p = _ent_pt(b, 3, 9.0, 5.0)                     # the yard side, away from the road
        if p:
            px, py, a = p
            if free.contains(Point(px, py)):
                sx, sy = math.cos(math.radians(a)), math.sin(math.radians(a))
                cx, cy = px + sx * 1.0, py + sy * 1.0
                sb = free.intersection(sbox(cx - 2.6, cy - 2.0, cx + 2.6, cy + 2.0))
                if not sb.is_empty and sb.area > 14:
                    m.drape("sand", sb, .08, 2.0)
                    _fence_loop(m, sb.buffer(-.25), "#b9b4a6", .85)
                rm = free.intersection(sbox(cx - 2.0, cy - 5.5, cx + 2.0, cy - 2.6))
                if not rm.is_empty and rm.area > 8:
                    m.drape("rubber", rm, .08, 2.0)

    # ---- бл. 49 on the east: entrance paths with flower beds (two staircases)
    b = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w226070252"), None)
    if b:
        for ent in (b.get("entrances") or [])[:2]:
            p = _ent_pt(b, ent["edge"], ent["at"], 0.0)
            if not p: continue
            px, py = p[0], p[1]
            nx, ny = math.cos(math.radians(p[2])), math.sin(math.radians(p[2]))
            s = _seg(free, px + nx * .3, py + ny * .3, px + nx * 7.0, py + ny * 7.0)
            if not s: continue
            Ls = math.hypot(s[2] - s[0], s[3] - s[1])
            g = sbox(-Ls / 2 - .2, -1.3, Ls / 2 + .2, 1.3)
            g = affinity.translate(affinity.rotate(g,
                                math.degrees(math.atan2(s[3] - s[1], s[2] - s[0])), origin=(0, 0)),
                                (s[0] + s[2]) / 2, (s[1] + s[3]) / 2)
            g = g.intersection(free)
            if not g.is_empty and g.area > 8:
                m.drape("paving_slab", g, .13, 2.0)
            for sgn in (-1, 1):                         # flower bed flanking the path
                bx, by = (s[0] + s[2]) / 2 - (s[3] - s[1]) / Ls * sgn * 2.3, (s[1] + s[3]) / 2 + (s[2] - s[0]) / Ls * sgn * 2.3
                bed = free.intersection(sbox(bx - 1.0, by - .7, bx + 1.0, by + .7))
                if not bed.is_empty and bed.area > 3:
                    m.drape("soil", bed, .09, 2.0)
                    pt = bed.representative_point()
                    kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=0, scale=.4)

    # ---- inspection stations: gravel apron in front
    for b in D.in_cell("buildings", cell):
        if b["id"] not in _INSP: continue
        apron = b.poly().buffer(4.0).difference(b.poly().buffer(.2)).intersection(free)
        if not apron.is_empty and apron.area > 15:
            m.drape("gravel", apron, .08, 2.5)

    # ---- restaurant: no terrace - the mapped pavement leaves <10 m2 on every
    # side, too tight for tables; the shopfront and awnings do the work.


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

    # ---- kindergarten: slide on the rubber mat, bench for the parents
    b = bs.get("w439814916")
    if b:
        p = _ent_pt(b, 3, 9.0, 5.0)
        if p:
            px, py = p[0] + math.cos(math.radians(p[2])) * 1.0, p[1] + math.sin(math.radians(p[2])) * 1.0
            for dx, dy in ((0, -3.6), (2.8, .5)):
                if ok(px + dx, py + dy, ("yard", "grass", "bare")):
                    out.append(("furniture/slide", px + dx, py + dy, z(px + dx, py + dy), p[2] + 90, 1.0))
                    break
        for t in (5.0, 13.0):
            p = _ent_pt(b, 3, t, 2.6)
            if p and ok(p[0], p[1], ("yard", "grass", "bare", "pavement")):
                out.append(("furniture/bench", p[0], p[1], z(p[0], p[1]), p[2], 1.0))

    # ---- restaurant terrace tables
    b = bs.get("m2600616954")
    # ---- (restaurant terrace removed: no room on any side)

    # ---- benches and bins by the entrances of the boulevard blocks
    for bid in ("w1184858128", "w166110126", "w166110298", "w226071775", "w1199408794"):
        b = bs.get(bid)
        if not b: continue
        r = rng(bid, "seat")
        px, py, a, dvec, e = _out_pt(b, 2.4)
        if ok(px, py, ("pavement", "yard", "grass", "bare", "parking")):
            out.append(("furniture/bench", px, py, z(px, py), a + 180, 1.0))
        if r.random() < .6:
            bx, by = px - dvec[0] * .25, py - dvec[1] * .25
            if ok(bx, by):
                out.append(("furniture/bin_steel", bx, by, z(bx, by), 0, 1.0))

    # ---- inspection yards: trash bags beside the apron
    for bid in _INSP:
        b = bs.get(bid)
        if not b: continue
        px, py, a, dvec, e = _out_pt(b, 2.6)
        if ok(px, py, ("yard", "bare", "grass", "parking")):
            out.append(("furniture/trashbag", px, py, z(px, py), rng(bid, "bag").uniform(0, 360), rng(bid, "bags").uniform(.9, 1.1)))

    # ---- bench by the sheltered bus stop (бл. 49, mapped at 6121.3,-3069.5)
    for dx, dy in ((2.6, 0), (-2.6, 0), (0, 2.6), (0, -2.6)):
        x, y = 6121.3 + dx, -3069.5 + dy
        if ok(x, y, ("pavement", "path_paved")):
            out.append(("furniture/bench", x, y, z(x, y), 90 if dx else 0, 1.0))
            break
    return out