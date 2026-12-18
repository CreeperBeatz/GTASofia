"""c13_24: the old village core under бул. Сливница — the Габрово / Зайчар houses,
the Vega restaurant and BecBar on К. Величков, the garage-shop row, Корнер and the
little park by the tram.

Adds what the map can't know:
  - yard life behind the old houses (clothes lines, wood piles, tilled beds,
    low plank fences) where the yard is big enough;
  - café terraces: tables, chairs and planters on the pavement in front of
    Vega and BecBar (photo 085 shows exactly this on К. Величков);
  - the mapped billboard at 870.9, 3350.8 as a blank weathered panel on two
    posts, facing бул. Сливница 10 m east — no invented ad text;
  - benches and a picnic table in the park, bins by Корнер.

Bus shelters (with their own benches), container sites, lamps and cars belong
to the furniture / vehicles modules; nothing here duplicates them.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_FENCE = ["#d8d4c8", "#8fa08e", "#b9b4a6", "#8a6a48"]

_BECBAR = "w625567560"             # now a café; terraces, not a yard
_VEGA = "w434932115"               # restaurant on К. Величков
_KORNER = "w209899480"
_BILL = (870.9, 3350.8)            # mapped billboard point
_BILL_ROT = 77.4                   # бул. Сливница runs 77.4° here

# the park between Сливница and the tram (leisure=park area)
_PARK = sbox(807, 3266, 861, 3320)


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "parking"))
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
    a = math.degrees(math.atan2(y1 - y0, x1 - y0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _road_edges(bid, dmax=8.0, lmin=8.0):
    """(mx, my, nx, ny, L) of the building's long walls that face a road, outward normals."""
    b = D.by_id[bid]
    R = b.ring; E = {e["i"]: e for e in b.edges}
    cx = sum(p[0] for p in R) / len(R); cy = sum(p[1] for p in R) / len(R)
    out = []
    for i in range(len(R)):
        e = E.get(i)
        if e is None: continue
        d = e.get("road_dist")
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if d is None or d > dmax or L < lmin: continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L          # ring is ccw: outward
        if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny
        out.append((mx, my, nx, ny, L))
    return out


def _terrace(m, sf, bid, ntables):
    """café tables + chairs + planters on the pavement in front of `bid`"""
    ed = _road_edges(bid, dmax=11.0, lmin=8.0)
    if not ed: return
    ed.sort(key=lambda t: -t[4])
    mx, my, nx, ny, L = ed[0]
    tx, ty = -ny, nx
    rot = math.degrees(math.atan2(ny, nx))
    r = rng(bid, "terrace")
    for i in range(ntables):
        t = (i - (ntables - 1) / 2) * 3.2
        x, y = mx + nx * 3.6 + tx * t, my + ny * 3.6 + ty * t
        if _cls(sf, x, y) not in ("pavement", "path_paved") or roads.in_lane(x, y, .4): continue
        z = ground(x, y) + .13
        kit.add(m, "prop/table", 0, pos=(x, y, z), rot=r.uniform(0, 90))
        for s in (-1, 1):
            cx, cy = x + tx * s * .85, y + ty * s * .85
            if _cls(sf, cx, cy) in ("pavement", "path_paved") and not roads.in_lane(cx, cy, .4):
                kit.add(m, "prop/chair", 0, pos=(cx, cy, z), rot=math.degrees(math.atan2(-ty * s, -tx * s)) + 90)
    for s in (-1, 1):                                            # planters close the terrace ends
        px, py = mx + nx * 3.4 + tx * s * (ntables * 1.6 + .8), my + ny * 3.4 + ty * s * (ntables * 1.6 + .8)
        if _cls(sf, px, py) in ("pavement", "path_paved") and not roads.in_lane(px, py, .4):
            kit.add(m, "prop/planter", 0, pos=(px, py, ground(px, py) + .13), rot=rot)


def _billboard(m, sf, x, y):
    """the mapped billboard: blank weathered panel on two posts, facing Сливница"""
    c = _cls(sf, x, y)
    if c in _BLOCK or roads.in_lane(x, y, .5): return
    z = ground(x, y) + .06
    a = math.radians(_BILL_ROT)
    tx, ty = math.cos(a), math.sin(a)                # along the road
    for s in (-1, 1):
        _pole(m, x + tx * s * 1.9, y + ty * s * 1.9, 4.6, "metal_dark", .16, "#5d5f58")
    m.box("metal", (x, y, z + 3.9), (5.6, .16, 2.4), rot=_BILL_ROT, color="#b9bcb2")   # weathered blank panel
    m.box("metal_dark", (x, y, z + 2.62), (5.8, .22, .14), rot=_BILL_ROT, color="#4c4e47")  # bottom frame
    m.box("metal_dark", (x, y, z + 5.18), (5.8, .22, .14), rot=_BILL_ROT, color="#4c4e47")  # top frame


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)

    # ---- yard life behind the old village houses (not the café at BecBar)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 2: continue
        if b.id == _BECBAR: continue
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
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .3 and L > 9:
            s = _seg(free, mx - math.cos(ang) * L * .4, my - math.sin(ang) * L * .4,
                     mx + math.cos(ang) * L * .4, my + math.sin(ang) * L * .4)
            if s: _fence(m, *s, r.choice(_FENCE))

    # ---- café terraces on the pavement (К. Величков, as in photo 085)
    _terrace(m, sf, _VEGA, 4)
    _terrace(m, sf, _BECBAR, 2)

    # ---- the mapped billboard, blank and weathered, facing Сливница
    _billboard(m, sf, *_BILL)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not roads.in_lane(x, y, .3) \
            and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    def add(nm, x, y, rot=0.0, sc=1.0):
        if ok(x, y): out.append((nm, x, y, z(x, y), rot, sc))

    # ---- the park: two benches facing the tram, a picnic table, a bin
    add("furniture/bench", 830, 3290, 90)
    add("furniture/bench", 845, 3280, 90)
    add("furniture/picnic_table", 820, 3300, 20)
    add("furniture/bin_steel", 836, 3286, 0)

    # ---- Корнер: a bench and a bin by the entrance wall
    ed = _road_edges(_KORNER, dmax=9.0, lmin=10.0)
    if ed:
        mx, my, nx, ny, L = ed[0]
        tx, ty = -ny, nx
        rot = math.degrees(math.atan2(ny, nx))
        add("furniture/bench_iron", mx + nx * 2.4 + tx * 4.0, my + ny * 2.4 + ty * 4.0, rot)
        add("furniture/bin_steel", mx + nx * 1.8 - tx * 4.0, my + ny * 1.8 - ty * 4.0, rot)

    # ---- a bin at the garage-shop row doors
    ed = _road_edges("w315992085", dmax=8.0, lmin=10.0)
    if ed:
        mx, my, nx, ny, L = ed[0]
        add("furniture/bin_steel", mx + nx * 2.0, my + ny * 2.0, math.degrees(math.atan2(ny, nx)))

    return out