"""c32_13: the ж.к. Яворов block yards south of Владимир Василев, the school yard of
12. СУ „Цар Иван Асен II“ with its asphalt pitches and garden with playground,
the little park at Vladimir Vasillev /George Markov, and the old house gardens
behind Цар Иван Асен II 51-59. Worn paths where people really walk, benches and
bins, garden beds and clothes lines behind the houses.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": 0.0}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#96a294", "#7d94a8", "#8a6a48", "#c8c0b0"]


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


def _seg(free, x0, y0, x1, y1):
    """the segment if every sampled point may stand on free ground, else a centred shorter piece, else None"""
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


def _path(m, pts, r, mat="soil", dz=.085, w=.75):
    """a worn path through the given waypoints, only where it stands on free ground"""
    segs = []
    for i in range(len(pts) - 1):
        s = _seg(_FREE, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        if s: segs.append(s)
    if not segs: return
    g = shapely.union_all([LineString([s[:2], s[2:]]).buffer(w, cap_style=2) for s in segs]).intersection(_FREE)
    if not g.is_empty and g.area > 4:
        m.drape(mat, g, dz, 1.6, color=r.choice(["#a89a82", "#b0a28a", "#9d9078"]))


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
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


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


_FREE = None


def build(cell, m, lod):
    global _FREE
    if lod > 0: return
    sf, free = _site(cell)
    _FREE = free
    r = rng(cell, "yard")

    # ---- worn paths through the school yard and its garden
    _path(m, [(4742, 1072), (4735, 1050), (4722, 1035), (4712, 1022)], r)          # school door -> garden playground
    _path(m, [(4712, 1022), (4700, 1030), (4688, 1040)], r)                        # -> Младен Павлов pavement
    _path(m, [(4745, 1060), (4762, 1050), (4780, 1046)], r, mat="gravel", dz=.09)  # along the pitches, east
    _path(m, [(4740, 1090), (4752, 1078), (4762, 1052)], r)                        # school -> pitch gate
    # ---- the little park west: path from the crossings to the playground
    _path(m, [(4662, 1148), (4668, 1153), (4676, 1160), (4690, 1168)], r, mat="gravel", dz=.09)
    _path(m, [(4652, 1132), (4662, 1148), (4666, 1168)], r, mat="gravel", dz=.09)
    # ---- courtyard paths between the Яворов blocks and to the service road
    _path(m, [(4664, 1121), (4664, 1112), (4668, 1104)], r)
    _path(m, [(4700, 1124), (4700, 1112), (4694, 1102)], r)
    _path(m, [(4676, 1022), (4690, 1028), (4706, 1032)], r)
    _path(m, [(4724, 1035), (4724, 1022), (4726, 1010)], r)

    # ---- yard life behind the old houses of Цар Иван Асен II / Ивац войвода
    for b in D.in_cell("buildings", cell):
        if b.get("levels", 9) > 3 or b.get("kind") not in ("house", "residential", "detached", "apartments", "office"): continue
        zone = b.poly().buffer(9).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        rb = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if rb.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, rb)
        if rb.random() < .5:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, rb)
        if rb.random() < .35 and L > 9:
            col = rb.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)


def place(cell):
    sf, free = _site(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.06 if c is None else 0.0)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    out = []
    # playground sets: the two leisure=playground points have no AREA mapped, only the point
    for nm, x, y, rot in [("swing", 4711, 1022, 340), ("slide", 4708, 1018, 160), ("seesaw", 4713, 1018, 70),
                          ("swing", 4668, 1152, 160), ("slide", 4671, 1155, 330), ("spring_rider", 4667, 1156, 250)]:
        if ok(x, y): out.append((f"furniture/{nm}", x, y, z(x, y), rot, 1.0))
    # park benches towards the walk, bins at the paths' ends
    for x, y, rot in [(4666, 1157, 250), (4678, 1163, 230), (4657, 1140, 260), (4694, 1170, 210)]:
        if ok(x, y): out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(4660, 1146), (4692, 1166), (4712, 1024)]:
        if ok(x, y): out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # school: bike racks and a bench by the door, bins at the pitch gate
    for x, y, rot in [(4748, 1074, 90), (4750, 1076, 90)]:
        if ok(x, y, ("pavement", "path_paved", "yard", "grass")): out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    if ok(4752, 1070, ("pavement", "path_paved", "yard", "grass")): out.append(("furniture/bench", 4752, 1070, z(4752, 1070), 180, 1.0))
    for x, y in [(4778, 1048), (4735, 1044)]:
        if ok(x, y): out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # courtyard bins under the Яворов blocks
    for x, y in [(4666, 1116), (4698, 1118), (4722, 1030)]:
        if ok(x, y): out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # drinking fountain in the park, a picnic table in the school garden
    if ok(4672, 1158): out.append(("furniture/drinking_fountain", 4672, 1158, z(4672, 1158), 270, 1.0))
    if ok(4704, 1036, ("grass", "yard", "bare")): out.append(("furniture/picnic_table", 4704, 1036, z(4704, 1036), 15, 1.0))
    return out