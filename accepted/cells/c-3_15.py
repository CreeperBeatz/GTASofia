"""c-3_15: the transport depot on the south edge (big paved yard, warehouse, carports),
the wood with its winding paved path, and three houses at the north edge.

Worn gravel aprons and wheel stops in the yard, dirt shoulders along the path,
small-yard life behind the north houses. Props (benches, picnic tables, vans) in place().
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
    for i in range(r.randint(1, 2)):
        t = (i + 1) / 3
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")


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

    # ---- three houses at the north edge: small-yard life
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 9) > 3 or b.get("kind") not in ("house", "yes", "apartment"): continue
        if b.poly().centroid.y < 1560: continue
        zone = b.poly().buffer(6).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 25]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 2.8), math.sin(ang) * min(L * .3, 2.8)
        if L > 6 and r.random() < .6:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .5:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.15, .35):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .5 and L > 7:
            s = _seg(free, mx - math.cos(ang) * L * .4, my - math.sin(ang) * L * .4,
                     mx + math.cos(ang) * L * .4, my + math.sin(ang) * L * .4)
            if s: _fence(m, *s, r.choice(_FENCE))

    # ---- depot buildings: worn gravel aprons and wheel stops on the paved yard
    for bid in ("w174967844", "w424307444", "w729234449", "w424307450", "w424307464"):
        b = D.by_id.get(bid)
        if not b: continue
        apron = b.poly().buffer(2.8).difference(b.poly().buffer(.2)).intersection(
            shapely.union_all([sf[k] for k in ("industrial", "bare", "yard", "grass") if sf.get(k) is not None and not sf[k].is_empty])).intersection(box)
        if not apron.is_empty and apron.area > 15:
            m.drape("gravel", apron, .07, 2.5)
    # wheel stops along the warehouse front (facing the yard to the north)
    b = D.by_id.get("w174967844")
    if b:
        ring = b.ring
        north = max((e for e in b.edges), key=lambda e: (ring[e["i"]][1] + ring[(e["i"] + 1) % len(ring)][1]) / 2)
        i = north["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        for t in (.25, .5, .75):
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t + 1.6
            if _cls(sf, x, y) in ("industrial", "bare", "yard"):
                m.box("concrete", (x, y, ground(x, y) + .25), (1.5, .28, .28),
                      rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#a5a199")

    # ---- wood path: dirt shoulders where the paving ends
    pp = sf.get("path_paved")
    if pp is not None and not pp.is_empty:
        for poly in _polys(pp):
            if poly.area < 20: continue
            ring = poly.buffer(.55).difference(poly).intersection(box)
            if not ring.is_empty and ring.area > 8:
                m.drape("soil", ring, .085, 1.6)

    # ---- the leaf-litter floor alone reads as an orange carpet: scatter worn patches of
    # dry grass and bare soil over it (same idea as the shared module, more of them here)
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty:
        r = rng(cell, "woodpatch")
        x0, y0, x1, y1 = wood.bounds
        for i in range(max(8, min(26, int(wood.area / 1100)))):
            for _ in range(20):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                if wood.contains(Point(cx, cy)): break
            else: continue
            rad = r.uniform(7.0, 15.0)
            pts = [(cx + rad * math.cos(a) * r.uniform(.7, 1.25), cy + rad * math.sin(a) * r.uniform(.7, 1.25))
                   for a in [j * math.pi / 4 + r.uniform(-.3, .3) for j in range(8)]]
            blob = Polygon(pts).intersection(wood)
            if blob.area < 20: continue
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

    # ---- depot yard: working vans and a car by the buildings (industrial surface)
    for name, x, y, rot in [("vehicles/ducato", -2352.0, 1436.0, 200), ("vehicles/minivan", -2344.0, 1437.0, 190),
                            ("vehicles/wagon", -2266.0, 1414.0, 340), ("vehicles/saloon", -2289.0, 1424.0, 10),
                            ("vehicles/compact", -2320.0, 1438.0, 210)]:
        if ok(x, y, ("industrial", "bare", "yard", "parking", "carriageway")):
            out.append((name, x, y, z(x, y), rot, 1.0))
    # containers and bins by the warehouse
    for name, x, y, rot in [("furniture/container", -2358.5, 1438.0, 0), ("furniture/bin_steel", -2333.0, 1434.0, 0),
                            ("furniture/trashbag", -2331.5, 1433.4, 0)]:
        if ok(x, y, ("industrial", "bare", "yard")):
            out.append((name, x, y, z(x, y), rot, 1.0))

    # ---- wood path: benches, a picnic table, bins and an info board at the trail head
    pp = sf.get("path_paved")
    if pp is not None and not pp.is_empty:
        polys = [p for p in _polys(pp) if p.area > 30]
        for i, poly in enumerate(sorted(polys, key=lambda p: -p.area)[:3]):
            r = rng("c-3_15", f"path{i}")
            pt = poly.representative_point()
            if ok(pt.x, pt.y, ("path_paved",)):
                out.append(("furniture/bench_iron", pt.x, pt.y, float(ground(pt.x, pt.y)) + .13, r.uniform(0, 360), 1.0))
        if polys:
            big = max(polys, key=lambda p: p.area)
            q = big.representative_point()
            for dx, dy in ((1.4, .9), (-1.2, -1.0)):
                if ok(q.x + dx, q.y + dy, ("path_paved", "wood", "grass")):
                    out.append(("furniture/bin_steel", q.x + dx, q.y + dy, z(q.x + dx, q.y + dy), 0, 1.0))
            # picnic table in a clearing where the path is wide
            cl = big.intersection(sbox(q.x - 6, q.y - 6, q.x + 6, q.y + 6))
            if not cl.is_empty:
                pt = cl.representative_point()
                if ok(pt.x + 2.5, pt.y + 2.0, ("wood", "grass", "path_paved")):
                    out.append(("furniture/picnic_table", pt.x + 2.5, pt.y + 2.0, z(pt.x + 2.5, pt.y + 2.0), 30, 1.0))
        # trail head: west end of the path, near the cell edge
        west = min(polys, key=lambda p: p.bounds[0]) if polys else None
        if west is not None:
            q = min(west.exterior.coords, key=lambda p: p[0])
            x, y = q[0] + 1.5, q[1]
            if ok(x, y, ("path_paved", "wood", "grass")):
                out.append(("furniture/info_board", x, y, z(x, y), 90, 1.0))

    # ---- north houses: a bin each
    for x, y in [(-2366.0, 1591.0), (-2206.0, 1591.0), (-2201.0, 1578.0)]:
        if ok(x, y, ("yard", "grass", "bare")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    return out