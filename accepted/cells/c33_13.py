"""c33_13: dense central-Sofia fabric — 1950-60s brick blocks around shared yards,
old villa houses with gardens on Петър Делян / Чавдар войвода / Крали Марко, the
little playground square at Мануш войвода, and the Цар Петър Делян memorial corner.
Worn paths from every door to the pavement, benches, bins, garden beds, clothes lines.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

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


def _path(m, free, pts, r, mat="soil", dz=.085, w=.75):
    segs = []
    for i in range(len(pts) - 1):
        s = _seg(free, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        if s: segs.append(s)
    if not segs: return
    g = shapely.union_all([LineString([s[:2], s[2:]]).buffer(w, cap_style=2) for s in segs]).intersection(free)
    if not g.is_empty and g.area > 4:
        m.drape(mat, g, dz, 1.6, color=r.choice(["#a89a82", "#b0a28a", "#9d9078"]))


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    r = rng(cell, "yard")

    # ---- worn paths from the doors of the courtyard blocks to the pavement
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 3: continue
        e = b.main_edge()
        if e.get("party", 0) > .5 or e["len"] < 6: continue
        i = e["i"]; p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        nx, ny = e["normal"]
        s = _seg(free, mx + nx * 1.0, my + ny * 1.0, mx + nx * 9.0, my + ny * 9.0)
        if s and math.hypot(s[2] - s[0], s[3] - s[1]) > 3:
            _path(m, free, [s[:2], s[2:]], r)

    # ---- yard life around the low houses (gardens, clothes lines, low fences)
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
        if rb.random() < .55 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, rb)
        if rb.random() < .55:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, rb)
        if rb.random() < .3 and L > 9:
            col = rb.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)

    # ---- the playground square at Мануш войвода: a worn ring around the sets
    c = Point(4831.5, 1030)
    ring = c.buffer(4.2).difference(c.buffer(2.6)).intersection(free)
    if not ring.is_empty and ring.area > 8:
        m.drape("soil", ring, .085, 1.6, color="#a89a82")


def place(cell):
    sf, free = _site(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.06 if c is None else 0.0)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want) and not R.in_lane(x, y)
    out = []
    # playground sets (no area is mapped, only the point) and a bench + bin by it
    for nm, x, y, rot in [("swing", 4829, 1031, 20), ("slide", 4834, 1027, 200), ("seesaw", 4832, 1024, 110), ("spring_rider", 4827, 1026, 300)]:
        if ok(x, y): out.append((f"furniture/{nm}", x, y, z(x, y), rot, 1.0))
    if ok(4836, 1033): out.append(("furniture/bench", 4836, 1033, z(4836, 1033), 250, 1.0))
    if ok(4826, 1033): out.append(("furniture/bin_steel", 4826, 1033, z(4826, 1033), 0, 1.0))
    # Цар Петър Делян memorial corner: benches facing it
    for x, y, rot in [(4845, 1186.5, 130), (4849, 1192, 310)]:
        if ok(x, y): out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    # bins and bike racks at the shop frontages of Цар Иван Асен II / Страхил войвода
    for b in D.in_cell("buildings", cell):
        if not b.pois: continue
        e = b.main_edge()
        if e.get("party", 0) > .5: continue
        i = e["i"]; p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        nx, ny = e["normal"]
        x, y = mx + nx * 2.2, my + ny * 2.2
        if not ok(x, y): continue
        rot = math.degrees(math.atan2(-ny, -nx))          # back to the wall
        if b.id in ("w278567574", "w329935542", "w329935541"):
            out.append(("furniture/bin_steel", x, y, z(x, y), rot, 1.0))
        else:
            out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    return out