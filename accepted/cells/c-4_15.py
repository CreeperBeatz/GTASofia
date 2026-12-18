"""c-4_15: the 315-та village row, the retail strip on бул. Президент Линкълн and the
industrial yard + wood at the east.

Yard life behind the village houses (clothes lines, wood piles, tilled beds, low fences),
gravel aprons at the garages and sheds, weathered slabs on the bare industrial plaza,
dirt shoulders along the wood path. Props (benches, bins, parked cars) in place().
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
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


def _seg(free, x0, y0, x1, y1):
    """the segment if every sampled point may stand on free ground, else a shorter centred piece, else None"""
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
    if r.random() < .5:                                       # a second, smaller stack
        m.box("wood", (x + .3 * math.cos(a + 1.2), y + .3 * math.sin(a + 1.2), z + .18), (.8, .55, .36), rot=a + .3, color="#6e5340")


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    p = poly.representative_point()
    q = poly.intersection(sbox(p.x - 1.4, p.y - 1.1, p.x + 1.4, p.y + 1.1))
    if q.is_empty: return
    pt = q.representative_point()
    kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.3, .45))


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


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- village yards along 315-та and its eastward continuation
    for b in D.in_cell("buildings", cell):
        cy = b.poly().centroid.y
        if cy < 1520 or (b.get("levels") or 9) > 3 or b.get("kind") not in ("house", "yes", "apartment"): continue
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
        if r.random() < .33:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 2.4, c.y - 1.8, c.x + 2.4, c.y + 1.8))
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

    # ---- garages and sheds: gravel apron on the street side
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garage", "garages", "shed"): continue
        apron = b.poly().buffer(3.2).difference(b.poly().buffer(.2)).intersection(free)
        if not apron.is_empty and apron.area > 12:
            m.drape("gravel", apron, .08, 2.5)

    # ---- the industrial pair (Lincoln 52 hall + the rusted shed): worn gravel aprons
    for bid in ("w174967918", "w423235955"):
        b = D.by_id.get(bid)
        if not b: continue
        apron = b.poly().buffer(3.0).difference(b.poly().buffer(.2)).intersection(
            sf.get("industrial")).intersection(box)
        if not apron.is_empty and apron.area > 20:
            m.drape("gravel", apron, .07, 2.5)

    # ---- bare plaza by the hall: the whole surface gets a worn asphalt drape (this also
    # hides the triangulation star of the base surface), then a few concrete repair slabs.
    plaza = sf.get("bare")
    if plaza is not None and not plaza.is_empty:
        r = rng("c-4_15", "plaza")
        m.drape("asphalt_old", plaza, .075, 3.0, "#b0aeaa")
        x0, y0, x1, y1 = plaza.bounds
        for i in range(6):
            for _ in range(30):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                if plaza.contains(Point(cx, cy)): break
            else: continue
            w, h = r.uniform(2.5, 5.5), r.uniform(2.0, 4.0)
            m.box("concrete", (cx, cy, ground(cx, cy) + .105), (w, h, .06),
                  rot=r.uniform(0, 180), color=r.choice(["#7b786f", "#84807a", "#716e66"]))
        pt = plaza.representative_point()
        m.box("concrete", (pt.x + 3.2, pt.y, ground(pt.x + 3.2, pt.y) + .22), (1.6, .3, .3), rot=r.uniform(0, 180), color="#a5a199")

    # ---- wood path: dirt shoulders where the paving ends (dz below the path, above the wood)
    pp = sf.get("path_paved")
    if pp is not None and not pp.is_empty:
        for poly in _polys(pp):
            if poly.area < 20: continue
            ring = poly.buffer(.55).difference(poly).intersection(box)
            if not ring.is_empty and ring.area > 8:
                m.drape("soil", ring, .085, 1.6)

    # ---- break up the orange leaf-litter carpet with worn dry-grass / soil patches
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty:
        r = rng(cell, "woodpatch")
        x0, y0, x1, y1 = wood.bounds
        for i in range(max(4, min(10, int(wood.area / 1500)))):
            for _ in range(20):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                if wood.contains(Point(cx, cy)): break
            else: continue
            rad = r.uniform(4.0, 8.0)
            pts = [(cx + rad * math.cos(a) * r.uniform(.7, 1.25), cy + rad * math.sin(a) * r.uniform(.7, 1.25))
                   for a in [j * math.pi / 4 + r.uniform(-.3, .3) for j in range(8)]]
            blob = Polygon(pts).intersection(wood)
            if blob.area < 15: continue
            if i % 2: m.drape("grass_dry", blob, .095, 6, "#b7d2cc")
            else: m.drape("soil", blob, .095, 6, "#e6e4e0")


def place(cell):
    sf, free = _site(cell)
    box = cell_box(cell)
    def cls(x, y): return _cls(sf, x, y)
    def ok(x, y, want=None):
        if not (box.bounds[0] <= x <= box.bounds[2] and box.bounds[1] <= y <= box.bounds[3]): return False
        c = cls(x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)
    out = []

    # ---- bus stops on the boulevard: shelter, bench, sign, bin (pavement side)
    stops = [(-2511.12, 1419.46), (-2480.0, 1428.0)]
    for sx, sy in stops:
        # nearest pavement point to the stop, pulled 1.6 m in from the kerb
        best = None
        for poly in _polys(sf.get("pavement")):
            d = poly.exterior.distance(Point(sx, sy))
            if best is None or d < best[0]:
                q = poly.exterior.interpolate(poly.exterior.project(Point(sx, sy)))
                toward = poly.representative_point()
                vx, vy = toward.x - q.x, toward.y - q.y
                n = math.hypot(vx, vy) or 1
                best = (d, q.x + vx / n * min(1.6, d * .5), q.y + vy / n * min(1.6, d * .5))
        if best:
            _, px, py = best
            if ok(px, py, ("pavement",)):
                out.append(("furniture/shelter", px, py, z(px, py), math.degrees(math.atan2(sy - py, sx - px)), 1.0))
                bx, by = px + math.cos(math.radians(math.degrees(math.atan2(sy - py, sx - px)) + 90)) * 1.6, py + math.sin(math.radians(math.degrees(math.atan2(sy - py, sx - px)) + 90)) * 1.6
                if ok(bx, by, ("pavement",)):
                    out.append(("furniture/bench", bx, by, z(bx, by), math.degrees(math.atan2(sy - by, sx - bx)) + 90, 1.0))
        if ok(sx + 2.5, sy + 2.0, ("pavement",)):
            out.append(("furniture/bus_sign", sx + 2.5, sy + 2.0, z(sx + 2.5, sy + 2.0), 0, 1.0))
        if ok(sx - 2.0, sy + 2.4, ("pavement", "grass", "yard")):
            out.append(("furniture/bin_steel", sx - 2.0, sy + 2.4, z(sx - 2.0, sy + 2.4), 0, 1.0))

    # ---- waste disposal point at (-2500,1420): container and bags on the parking strip
    for name, x, y, rot in [("furniture/container", -2496.5, 1411.0, 90), ("furniture/container_green", -2499.5, 1411.5, 90),
                            ("furniture/bin_steel", -2494.0, 1408.5, 0), ("furniture/trashbag", -2493.2, 1407.6, 0),
                            ("furniture/trashbag", -2501.8, 1408.0, 0)]:
        if ok(x, y, ("parking", "pavement", "yard", "bare", "industrial")):
            out.append((name, x, y, z(x, y), rot, 1.0))

    # ---- parked cars along 315-та (carriageway edge; vehicles may stand in the lane)
    for x, y, rot, kind in [(-2532, 1574.6, 4, "logan"), (-2506, 1574.4, 182, "hatch"), (-2455, 1574.8, 6, "saloon"),
                            (-2562, 1574.9, 176, "wagon")]:
        c = cls(x, y)
        if c in ("carriageway", "pavement", "parking"):
            out.append((f"vehicles/{kind}", x, y, float(ground(x, y)) + _DZ.get(c, 0.0), rot, 1.0))

    # ---- work vehicles by the industrial shed and on the plaza
    for name, x, y, rot in [("vehicles/ducato", -2520.5, 1447.0, 30), ("vehicles/wagon", -2515.0, 1443.5, 210),
                            ("vehicles/compact", -2528.0, 1492.0, 120)]:
        if ok(x, y, ("industrial", "bare", "yard", "parking")):
            out.append((name, x, y, z(x, y), rot, 1.0))

    # ---- retail strip front: two cars in the small parking by the kerb
    for x, y, rot, kind in [(-2503, 1404.5, 8, "punto"), (-2495, 1404.0, 355, "hatch5")]:
        if ok(x, y, ("parking", "pavement")):
            out.append((f"vehicles/{kind}", x, y, z(x, y), rot, 1.0))

    # ---- wood path: benches and a bin where the path bends
    pp = sf.get("path_paved")
    if pp is not None and not pp.is_empty:
        polys = [p for p in _polys(pp) if p.area > 30]
        for i, poly in enumerate(polys[:2]):
            r = rng("c-4_15", f"path{i}")
            pt = poly.representative_point()
            if ok(pt.x, pt.y, ("path_paved",)):
                out.append(("furniture/bench_iron", pt.x, pt.y, float(ground(pt.x, pt.y)) + .13, r.uniform(0, 360), 1.0))
        poly = max(polys, key=lambda p: p.area) if polys else None
        if poly is not None:
            q = poly.representative_point()
            if ok(q.x + 1.2, q.y + .8, ("path_paved", "wood", "grass")):
                out.append(("furniture/bin_steel", q.x + 1.2, q.y + .8, z(q.x + 1.2, q.y + .8), 0, 1.0))

    # ---- one hydrant in the village, on the pavement by 315-та
    if ok(-2544, 1571.5, ("pavement", "yard", "grass")):
        out.append(("furniture/hydrant", -2544, 1571.5, z(-2544, 1571.5), 0, 1.0))
    return out