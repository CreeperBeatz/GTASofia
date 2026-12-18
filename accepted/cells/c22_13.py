"""c22_13 (Centre/Sredets west): the park side - chapel sett, the monument
"За децата на София с любов!", two forest playgrounds and the residential one,
worn dirt desire-lines through the grass, plus yard life behind the 1920s-30s
slabs (clotheslines) and the Cabana bar's summer terrace on the grass."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "parking": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _U(sf, keys):
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _site(cell):
    """surfaces + ground details may stand on: open ground minus roads and buildings"""
    sf = surfaces(cell)
    blocked = _U(sf, _BLOCK + ("pavement", "path_paved", "cycleway", "parking", "steps"))
    free = _U(sf, ("yard", "grass", "bare", "wood")).difference(blocked).intersection(cell_box(cell))
    open_ground = _U(sf, ("yard", "grass", "bare", "wood")).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free, open_ground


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


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):                                   # a few pieces of laundry
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]:
            best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _worn(m, line, ok, mat="soil", dz=.09, w=.55):
    g = line.buffer(w, 6).intersection(ok).intersection(cell_box("c22_13"))
    if not g.is_empty and g.area > 8:
        m.drape(mat, g, dz, 2.0)


def build(cell, m, lod):
    if lod > 0: return
    sf, free, open_ground = _site(cell)

    # ---- the three mapped playgrounds get their safety surface (shared module
    # only furnishes mapped playground AREAS; here they are mapped points)
    for x, y, r, mat, dz in ((2627.0, 1103.0, 4.6, "soil", .09),      # park, forest clearing
                             (2626.0, 1082.0, 4.0, "soil", .09),      # park, second clearing
                             (2760.0, 1011.0, 4.4, "sand", .08)):     # residential yard
        pad = Point(x, y).buffer(r, 20).intersection(open_ground)
        pad = pad.difference(_U(sf, _BLOCK + ("parking", "path_paved", "pavement", "steps")))
        if not pad.is_empty and pad.area > 20:
            m.drape(mat, pad, dz, 2.0)

    # ---- the monument in the wood: low seat wall around the statue, a stele, shrubs
    mx, my = 2631.5, 1163.0
    zm = ground(mx, my)
    R, n = 2.7, 16
    for i in range(n):
        a0, a1 = i * 360 / n, (i + 1) * 360 / n
        mid = (a0 + a1) / 2
        if 165 <= mid <= 215: continue                                 # gap towards the sett path (west)
        am = math.radians(mid)
        m.box("concrete", (mx + math.cos(am) * R, my + math.sin(am) * R, zm + .24),
              (2 * math.pi * R / n * 1.08, .38, .48), rot=mid + 90, color="#9d988d")
    sx, sy = mx + math.cos(math.radians(-55)) * 3.7, my + math.sin(math.radians(-55)) * 3.7
    zs = ground(sx, sy)
    m.box("stone", (sx, sy, zs + .38), (.9, .18, .76), rot=35, color="#8f8b86")          # stele
    m.box("stone", (sx - .012, sy - .008, zs + .45), (.62, .03, .34), rot=35, color="#5d5340")
    for px, py, sc in ((2629.3, 1160.6, .5), (2633.9, 1165.9, .62)):
        kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .04), rot=rng(px, py, "shrub").uniform(0, 360), scale=sc)

    # ---- worn desire-lines through the park grass
    walk_ok = _U(sf, ("grass", "wood", "path_unpaved")).difference(
        _U(sf, _BLOCK + ("path_paved", "pavement", "cycleway", "parking", "steps")))
    for x0, y0, x1, y1 in ((2646, 1144, 2633.5, 1161.5),              # from the sett to the monument
                           (2621, 1122, 2626.5, 1105),                # sett -> north playground
                           (2626.5, 1100, 2626, 1084),                # playground -> playground
                           (2609.5, 1018, 2612.5, 1031),              # chapel gate
                           (2618, 1046, 2622.5, 1063)):
        _worn(m, LineString([(x0, y0), (x1, y1)]), walk_ok)

    # ---- worn lines into the residential yards (from the mapped bike rack and waste points)
    yard_ok = _U(sf, ("yard", "grass")).difference(_U(sf, _BLOCK + ("path_paved", "pavement", "parking", "steps")))
    for x0, y0, x1, y1 in ((2716.4, 1122.8, 2745, 1150),
                           (2708.8, 1080.6, 2740, 1072),
                           (2702.5, 1040.0, 2726, 1046)):
        _worn(m, LineString([(x0, y0), (x1, y1)]), yard_ok, w=.7)

    # ---- clotheslines in the yards of the pre-war slabs
    done = 0
    for b in D.in_cell("buildings", cell):
        if done >= 3: break
        if b.get("kind") != "apartment" or (b.get("year_est") or 9999) > 1940: continue
        r = rng(b["id"], "line")
        if r.random() > .55: continue
        zone = shapely.Polygon(b["ring"]).buffer(6).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        mx2, my2, ang, L = _long_edge(yard)
        if L < 8: continue
        hx, hy = math.cos(ang) * L * .28, math.sin(ang) * L * .28
        x0, y0, x1, y1 = mx2 - hx, my2 - hy, mx2 + hx, my2 + hy
        n = 8
        if all(free.contains(Point(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)) for i in range(n + 1)):
            _clothesline(m, x0, y0, x1, y1, r)
            done += 1


def place(cell):
    sf = surfaces(cell)
    def ok(x, y, want=("grass", "wood", "yard", "bare", "pavement", "path_paved")):
        c = _cls(sf, x, y)
        if c is None or c not in want: return None
        if roads.in_lane(x, y, .25): return None
        return c
    def put(name, x, y, rot, scale=1.0, want=("grass", "wood", "yard", "bare", "pavement", "path_paved")):
        c = ok(x, y, want)
        if c: return (name, x, y, float(ground(x, y)) + _DZ.get(c, 0.0), rot, scale)
    out = [q for q in (
        # playground equipment on the three mapped points
        put("furniture/swing", 2627.0, 1103.2, 25),
        put("furniture/slide", 2628.8, 1104.9, 195, .95),
        put("furniture/slide", 2626.0, 1082.2, 80),
        put("furniture/spring_rider", 2624.5, 1083.5, 140, .9),
        put("furniture/climbing_frame", 2760.0, 1011.0, 10),
        put("furniture/seesaw", 2762.0, 1009.3, 100, .9),
        # seats towards the monument statue
        put("furniture/bench_iron", 2628.0, 1160.6, 34),
        put("furniture/bench_iron", 2635.0, 1165.8, 216),
        # a bin by the chapel benches
        put("furniture/bin_steel", 2604.8, 1013.2, 90),
        # the Cabana bar's summer terrace on the grass south of it
        put("furniture/picnic_table", 2645.5, 1129.2, 15),
        put("furniture/picnic_table", 2650.8, 1130.3, -20),
        put("furniture/bench", 2647.8, 1127.6, 105, .95),
        put("furniture/bench", 2653.0, 1128.7, 75, .95),
    ) if q]
    return out