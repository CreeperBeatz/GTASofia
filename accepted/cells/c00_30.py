"""c00_30 - streets and courtyards, west half.

The ДКЦ 12 courtyard behind its fence, the bare grounds of the church still
under construction, the village yards along the north strip, the school gate
and the garage-coop apron at the south-west corner.

Everything is placed from the real surfaces: yard details only inside yard /
grass / bare polygons that are not roads, and never inside a building or a
traffic lane. Heights always from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .04}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded village paint


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare ground, minus the roads
    and minus the building footprints - some yards are draped under the houses)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    houses = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell) if not b.poly().is_empty])
    free = U(("yard", "grass", "bare")).difference(blocked).difference(houses).intersection(cell_box(cell))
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
    """the longest side of the minimum rotated rectangle: (mx, my, angle_rad, length)"""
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
    for i in range(r.randint(1, 3)):                                  # a few pieces of laundry
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):                                                # log ends on the front
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
    """one tilled bed with a few bushes"""
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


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


def _walk(m, free, box, pts, w, mat="gravel", dz=.13):
    """a worn walk: a buffer strip of the line, kept only where it may stand."""
    g = shapely.LineString(pts).buffer(w, cap_style=2).intersection(free).intersection(box)
    if not g.is_empty and g.area > 6:
        m.drape(mat, g, dz, 2.0)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- the ДКЦ 12 courtyard: worn walks to the entrances and a planted middle
    dk = D.by_id.get("r6991221")
    if dk is not None and dk.holes:
        court = max((shapely.Polygon(h) for h in dk.holes if not shapely.Polygon(h).is_empty),
                    key=lambda p: p.area).intersection(box)          # the courtyard is the hole, not the walls
        inner = court.difference(shapely.union_all([b.poly().buffer(.4) for b in D.in_cell("buildings", cell) if b.id != "r6991221"]))
        r = rng("r6991221", "court")
        for pts, w in [([(-1671, 4537), (-1661, 4530), (-1652, 4522)], .8),     # gate to gate across the court
                      ([(-1662, 4540), (-1661, 4532)], .7)]:
            g = shapely.LineString(pts).buffer(w, cap_style=2).intersection(inner).intersection(box)
            if not g.is_empty and g.area > 4:
                m.drape("gravel", g, .10, 2.0)
        c = court.representative_point()
        bed = court.buffer(-3.2).intersection(sbox(c.x - 2.6, c.y - 2.6, c.x + 2.6, c.y + 2.6))
        if not bed.is_empty and bed.area > 6:                                   # low flowerbed in the middle
            m.drape("soil", bed, .12, 2.0)
            for i in range(5):
                a = i * 2 * math.pi / 5 + r.uniform(0, 1)
                px, py = c.x + math.cos(a) * 1.5, c.y + math.sin(a) * 1.5
                kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .10), rot=r.uniform(0, 360), scale=r.uniform(.4, .6))
        for px, py in [(-1666, 4538), (-1655, 4523)]:                           # two young trees in the corners
            if inner.contains(Point(px, py)):
                kit.add(m, "tree/lime_b" if r.random() < .5 else "tree/fruit", 0,
                        pos=(px, py, ground(px, py) + .05), rot=r.uniform(0, 360), scale=r.uniform(.7, .9))

    # ---- the church still under construction: a bare-earth approach along its south side
    _walk(m, free, box, [(-1652, 4448), (-1636, 4450), (-1618, 4452), (-1604, 4456)], 1.1)

    # ---- the school gate: a worn walk from the gate towards the crossroads
    _walk(m, free, box, [(-1720, 4524), (-1708, 4528), (-1696, 4531)], .9)

    # ---- the garage-coop apron: worn tracks between the rows (the apron is parking, so add it)
    free_p = free.union(sf.get("parking") or shapely.Polygon())
    _walk(m, free_p, box, [(-1756, 4577), (-1742, 4581), (-1726, 4578), (-1710, 4574), (-1694, 4572)], 1.3, dz=.06)
    _walk(m, free_p, box, [(-1745, 4595), (-1738, 4585), (-1733, 4576)], .9, dz=.06)

    # ---- yard life of the village houses (north strip and along the second row)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:                                          # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2                                   # pile standing along the yard edge
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):                               # deep enough that all its corners stay off the house
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .3 and L > 9:                                # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # the school gate: a bench for waiting parents, a bin on the pavement by the path
    for x, y, rot in [(-1722.5, 4523.5, 90)]:
        if ok(x, y, ("yard", "grass", "pavement", "path_paved")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    if ok(-1717, 4526, ("yard", "grass", "pavement", "path_paved")):
        out.append(("furniture/bin_steel", -1717, 4526, z(-1717, 4526), 0, 1.0))
    # the shop row on the south side: bins on the pavement, a bike rack near the bus shelter
    for x, y, rot in [(-1660, 4586, 0), (-1612, 4590, 0)]:
        if ok(x, y, ("pavement", "path_paved")):
            out.append(("furniture/bin_steel", x, y, z(x, y), rot, 1.0))
    if ok(-1600.5, 4583, ("pavement", "path_paved", "yard", "grass")):
        out.append(("furniture/bike_rack", -1600.5, 4583, z(-1600.5, 4583), 90, 1.0))
    # the garage coop: a bench and a bin where the men stand in the evening
    if ok(-1680, 4572, ("pavement", "path_paved", "yard", "parking")):
        out.append(("furniture/bench", -1680, 4572, z(-1680, 4572), 0, 1.0))
    if ok(-1684.5, 4574, ("pavement", "path_paved", "yard", "parking")):
        out.append(("furniture/bin_steel", -1684.5, 4574, z(-1684.5, 4574), 0, 1.0))
    return out