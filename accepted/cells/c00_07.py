"""c00_07: the Zemedelska / Institutska / Lyublyana rows and the clinic at the north-west.

Yard life (clothes lines, wood piles, tilled beds, low fences) behind the small houses,
a paved forecourt with benches for the clinic, a gravel apron at the garages.
All details are clipped to the real surfaces and never enter roads, tram beds or buildings.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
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


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- small-house yards along the three rows
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .28, 3.2), math.sin(ang) * min(L * .28, 3.2)
        if r.random() < .45 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .4:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 2.6, c.y - 2, c.x + 2.6, c.y + 2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .35:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):                               # deep enough that all its corners stay off the house
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .3 and L > 9:
            s = _seg(free, mx - math.cos(ang) * L * .4, my - math.sin(ang) * L * .4,
                     mx + math.cos(ang) * L * .4, my + math.sin(ang) * L * .4)
            if s: _fence(m, *s, r.choice(_FENCE))

    # ---- clinic (Kalistratov group): paved forecourt on the road side + planters
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "hospital": continue
        ring = b.ring
        E = {e["i"]: e for e in b.edges}
        best, bd = None, 1e9
        for i in range(len(ring)):
            e = E.get(i)
            if e is None: continue
            d = e.get("road_dist", 99)
            if d < bd:
                p, q = ring[i], ring[(i + 1) % len(ring)]
                mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                L = math.hypot(q[0] - p[0], q[1] - p[1])
                nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L        # outward normal (ring is ccw)
                # make sure the normal points away from the building centre
                cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
                if nx * (mx_ - cx) + ny * (my_ - cy) < 0: nx, ny = -nx, -ny
                best, bd = (mx_, my_, nx, ny, L), d
        if not best: continue
        mx_, my_, nx, ny, L = best
        fx, fy = mx_ + nx * 3.2, my_ + ny * 3.2
        fore = sbox(fx - 5, fy - 3.5, fx + 5, fy + 3.5)
        fore = fore.difference(shapely.union_all([sf[k] for k in ("building", "carriageway", "tram_bed", "water") if sf.get(k) is not None and not sf[k].is_empty])).intersection(box)
        if not fore.is_empty and fore.area > 25:
            m.drape("paving_slab", fore, .13, 2.0)
            for s in (-1, 1):                                          # two planters flanking the door
                px, py = mx_ + nx * 1.7 + ny * s * 2.0, my_ + ny * 1.7 - nx * s * 2.0
                if _cls(sf, px, py) in (None,) + _BLOCK: continue
                z = ground(px, py)
                m.box("concrete", (px, py, z + .3), (1.5, .6, .6), rot=math.degrees(math.atan2(ny, nx)), color="#b9b4a6")
                kit.add(m, "tree/shrub", 0, pos=(px, py, z + .55), rot=0, scale=.4)

    # ---- garages: gravel apron in front
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garage", "garages"): continue
        ring = b.ring
        cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
        apron = b.poly().buffer(3.5).difference(b.poly().buffer(.2)).intersection(free)
        if not apron.is_empty and apron.area > 15:
            m.drape("gravel", apron, .08, 2.5)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # clinic forecourt: benches and a bin (found near the clinic, west-north)
    for x, y, rot in [(-1768, -74.5, 180), (-1760, -74.5, 180), (-1756, -73, 200)]:
        if ok(x, y, ("pavement", "path_paved", "grass", "yard", "bare", "industrial")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(-1764, -73.5), (-1745, -60)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # recycling area by the clinic car park (mapped point at -1779,-99)
    if ok(-1776, -97, ("yard", "grass", "bare", "industrial", "pavement")):
        out.append(("furniture/container", -1776, -97, z(-1776, -97), 90, 1.0))
    # garages: one bin each
    for x, y in [(-1770, -163), (-1780, -146)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # a bench where the pavement widens by the bus stop on Institut ska
    if ok(-1727, -60, ("pavement", "path_paved")):
        out.append(("furniture/bench", -1727, -60, z(-1727, -60), 90, 1.0))
    return out