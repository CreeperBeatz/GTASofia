"""c17_31: the Triagalnika villa row (Violetta / Gen. Zhostov / Boyarska), the 2000 shop pavilion
on the tram stop corner and the tram platforms on bul. Rozhen.

Yard life behind the small houses (clothes lines, tilled beds, wood piles, low plank fences),
planters and benches on the shop forecourt, benches and bins on the tram platforms,
a gravel footpath worn across the grass from the houses to the stop.
Everything is clipped to the real free surfaces; nothing in lanes or inside buildings.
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
    # footprints and traffic lanes: nothing tall may stand on them
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell] or [shapely.Polygon()])
    from ks import roads as R
    bx = cell_box(cell).buffer(30)
    lane = shapely.union_all([shapely.LineString(r["pts"]).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in D.roads if r.get("kind") in ("primary", "primary_link", "secondary", "tertiary", "tertiary_link",
                                                                   "residential", "service", "unclassified", "living_street")
                              and not r.get("tunnel") and not r.get("bridge") and shapely.LineString(r["pts"]).intersects(bx)]
                             or [shapely.Polygon()])
    shapely.prepare(hs); shapely.prepare(lane)
    return sf, free, hs, lane


def _clear(hs, lane, pts):
    return not any(hs.covers(Point(x, y)) or lane.covers(Point(x, y)) for x, y in pts)


def _corners(x, y, w, h, a):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(x + ca * u - sa * v, y + sa * u + ca * v) for u in (-w / 2, w / 2) for v in (-h / 2, h / 2)]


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
    """the segment if every point on it may stand on free ground, else a shorter centred piece, else None"""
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


def _flowerbed(m, x, y, w, h, a, r):
    """a small fenced border of soil and shrubs at a house door"""
    poly = sbox(-w / 2, -h / 2, w / 2, h / 2)
    from shapely import affinity
    poly = affinity.rotate(poly, a, origin=(0, 0))
    poly = shapely.affinity.translate(poly, x, y)
    m.drape("soil", poly, .08, 1.5)
    n = max(2, round(w / 1.2))
    for i in range(n):
        t = (i + .5) / n - .5
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        px, py = x + ca * t * w - sa * (h / 2 - .45), y + sa * t * w + ca * (h / 2 - .45)
        kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .07), rot=r.uniform(0, 360), scale=r.uniform(.22, .3))


def build(cell, m, lod):
    if lod > 0: return
    sf, free, hs, lane = _site(cell)
    box = cell_box(cell)

    # ---- small-house yards: clothes lines, beds, wood piles, low fences
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment", "detached", "semidetached_house", "residential") or (b.get("levels") or 9) > 3: continue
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
        if r.random() < .35:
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
        # a flower bed by the front door side (towards the closest pavement)
        if r.random() < .4:
            ring = b.ring; E = {e["i"]: e for e in b.edges}
            best = None
            for i in range(len(ring)):
                e = E.get(i)
                if e is None or e.get("party", 0) > .5: continue
                p, q = ring[i], ring[(i + 1) % len(ring)]
                mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                if best is None or e.get("road_dist", 99) < best[0]: best = (e.get("road_dist", 99), mx_, my_, e)
            if best and best[0] < 25:
                _, mx_, my_, e = best
                Lw = e["len"]; nx, ny = e["normal"]
                px, py = mx_ + nx * 1.6, my_ + ny * 1.6
                if _cls(sf, px, py) in (None,) + _BLOCK: continue
                a = math.degrees(math.atan2(-nx, ny))
                w = min(Lw * .5, 4.0)
                if not _clear(hs, lane, _corners(px, py, w + .3, 1.3, a)): continue
                _flowerbed(m, px, py, w, 1.0, a, r)

    # ---- the shop forecourt on the tram-stop corner: planters, low kerb rings
    r = rng(cell, "forecourt")
    for (px, py) in [(1666.5, 4679.5), (1670.5, 4678.0), (1663.0, 4684.0)]:
        cl = _cls(sf, px, py)
        if cl not in ("path_paved", "pavement", "industrial", "yard"): continue
        a = r.uniform(0, 180)
        if not _clear(hs, lane, _corners(px, py, 1.8, 1.0, a)): continue
        z = ground(px, py) + .13
        m.box("concrete", (px, py, z + .25), (1.6, .8, .5), rot=a, color="#b5ac9c")
        kit.add(m, "tree/shrub", 0, pos=(px, py, z + .45), rot=r.uniform(0, 360), scale=r.uniform(.35, .45))

    # ---- worn gravel footpath across the grass: houses -> tram stop (the way people walk)
    path_pts = [(1652, 4700), (1660, 4694), (1668, 4690), (1676, 4687), (1684, 4683), (1692, 4679), (1699, 4674)]
    for i in range(len(path_pts) - 1):
        (x0, y0), (x1, y1) = path_pts[i], path_pts[i + 1]
        mid = Point((x0 + x1) / 2, (y0 + y1) / 2)
        if _cls(sf, mid.x, mid.y) not in (None, "grass", "yard", "bare"): continue
        seg = _seg(free, x0, y0, x1, y1)
        if not seg: continue
        from shapely.geometry import LineString
        m.drape("gravel", LineString([(seg[0], seg[1]), (seg[2], seg[3])]).buffer(.9, cap_style=2), .05, 2.0)

    # ---- benches and a bin on the tram platforms (path_paved patches east of the crossing)
    for (px, py, rot) in [(1703.0, 4664.0, 90), (1706.5, 4666.5, 90), (1718.0, 4673.5, -80)]:
        if _cls(sf, px, py) not in ("path_paved", "pavement"): continue
        # geometry only: low concrete seats; the real benches come from place()
        z = ground(px, py) + .13
        m.box("concrete", (px, py, z + .21), (1.8, .45, .42), rot=rot, color="#b0aca2")

    # ---- a few shrubs along the new flats' yard edge (1625, 4773)
    r = rng(cell, "flats")
    for i in range(6):
        px, py = 1618 + i * 3.2, 4782 + (i % 2) * 1.4
        if not free.contains(Point(px, py)): continue
        kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .06), rot=r.uniform(0, 360), scale=r.uniform(.4, .55))


def place(cell):
    sf, free, hs, lane = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # shop forecourt: two benches and bins where people wait for the tram
    for x, y, rot in [(1667.8, 4677.0, 250), (1671.6, 4680.5, 250)]:
        if ok(x, y, ("path_paved", "pavement", "industrial")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(1665.0, 4682.0), (1673.5, 4677.5)]:
        if ok(x, y, ("path_paved", "pavement", "industrial")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # tram platforms: benches and bins
    for x, y, rot in [(1701.5, 4663.0, 90), (1705.0, 4665.5, 90), (1719.5, 4672.5, -80)]:
        if ok(x, y, ("path_paved", "pavement")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(1703.0, 4667.0), (1720.5, 4675.0)]:
        if ok(x, y, ("path_paved", "pavement")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # a bench in the new flats' yard and a bin by the small parking
    if ok(1627, 4777, ("yard", "grass")):
        out.append(("furniture/bench", 1627, 4777, z(1627, 4777), 180, 1.0))
    if ok(1655, 4794, ("parking", "pavement", "yard")):
        out.append(("furniture/bin_steel", 1655, 4794, z(1655, 4794), 0, 1.0))
    # bollards across the forecourt mouth so cars do not cut through
    for x, y in [(1662.0, 4688.0), (1664.5, 4686.5), (1667.0, 4685.2)]:
        if ok(x, y, ("path_paved", "pavement", "industrial")):
            out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))
    return out