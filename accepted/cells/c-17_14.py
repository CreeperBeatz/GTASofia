"""Podlozishte, north end (c-17_14): the houses along the residential lane and the
tracks, with the Stream (Стубела) crossing the cell from the south-west corner to the
water below the village. Yard life as in the rest of the village; the stream is a
shallow channel - gravel bed and a narrow water ribbon laid just above the grass,
following the terrain - with a willow and shrubs on its bank and a bench by the water.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, kit, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]       # faded village paint
_POST = ["#9a8a72", "#8a7a62", "#a89878", "#7d6e56"]                   # weathered posts
_HIVE = ["#c8c2b2", "#9fb2a8", "#b46a5a", "#8a97b0", "#c9b45a"]        # hive boxes
_BED_TINT = "#8f867a"                                                  # wet gravel in the channel
_WATER_TINT = "#47707f"
# place() candidates, checked against the real ground at run time
_SPOTS = [("furniture/trashbag", -5063, 1340, 200),
          ("furniture/trashbag", -5041, 1388, 300),
          ("furniture/trashbag", -5108, 1353, 80),
          ("furniture/container_green", -5070, 1358, 110),
          ("furniture/bench", -5085, 1315, 300)]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygons things may stand on: free ground minus roads and lanes."""
    from ks import roads as RO
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    box = cell_box(cell)
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(box)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable()
                              if not r.get("tunnel") and not r.get("bridge")
                              and RO.line(r).intersects(box.buffer(30))]) or shapely.Polygon()
    free2 = free.difference(lane)
    shapely.prepare(free); shapely.prepare(free2); shapely.prepare(lane)
    return sf, free, free2, lane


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


def _beam(m, mat, x0, y0, z0, x1, y1, z1, h, t, color=None):
    """A beam from 3D point to 3D point, h tall, t thick, ends cut vertical."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < .05: return
    ux, uy = dx / L, dy / L
    nx, ny = uy * t / 2, -ux * t / 2
    A = (x0 + nx, y0 + ny, z0); B = (x1 + nx, y1 + ny, z1)
    C = (x1 - nx, y1 - ny, z1); Dp = (x0 - nx, y0 - ny, z0)
    At = (A[0], A[1], z0 + h); Bt = (B[0], B[1], z1 + h); Ct = (C[0], C[1], z1 + h); Dt = (Dp[0], Dp[1], z0 + h)
    m.quad(mat, A, B, Bt, At, color)
    m.quad(mat, C, Dp, Dt, Ct, color)
    m.quad(mat, B, C, Ct, Bt, color)
    m.quad(mat, Dp, A, At, Dt, color)
    m.quad(mat, Dt, Ct, Bt, At, color)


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
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    _beam(m, "metal_dark", x0, y0, z0 - .012, x1, y1, z1 - .012, .024, .024)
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
    """one tilled bed with a bush or two"""
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, r.choice(("tree/shrub", "tree/shrub_b")), 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _fence(m, x0, y0, x1, y1, color):
    """plank fence: posts on the ground, two boards per segment following the slope"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    h = 1.0
    n = max(2, round(L / 2.4))
    P = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    Z = [ground(*p) for p in P]
    for p in P:
        _pole(m, p[0], p[1], h, "wood", .09, color)
    for i in range(n):
        for vv in (.48, .86):
            _beam(m, "wood", P[i][0], P[i][1], Z[i] + vv, P[i + 1][0], P[i + 1][1], Z[i + 1] + vv, .13, .04, color)


def _wirefence(m, x0, y0, x1, y1, r):
    """the other village fence: weathered posts, two strands of wire"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    h = 1.12
    n = max(2, round(L / 2.8))
    P = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    Z = [ground(*p) for p in P]
    for p in P:
        _pole(m, p[0], p[1], h, "wood", .09, r.choice(_POST))
    for i in range(n):
        for vv in (.45, .92):
            _beam(m, "metal_dark", P[i][0], P[i][1], Z[i] + vv, P[i + 1][0], P[i + 1][1], Z[i + 1] + vv, .02, .02)


def _beehives(m, x, y, a, r):
    """two or three hive boxes on low stands, a row along angle a"""
    for i in range(r.randint(2, 3)):
        off = (i - 1) * .62
        hx, hy = x + math.cos(a) * off, y + math.sin(a) * off
        hz = ground(hx, hy)
        rot = math.degrees(a) + r.uniform(-6, 6)
        col = r.choice(_HIVE)
        m.box("wood", (hx, hy, hz + .08), (.52, .44, .16), rot=rot, color="#6e675d")        # stand
        m.box("wood", (hx, hy, hz + .36), (.46, .4, .4), rot=rot, color=col)                # body
        m.box("wood", (hx, hy, hz + .59), (.54, .46, .06), rot=rot, color="#57504a")        # lid


def _streams(cell):
    """the mapped stream lines (Стубела) clipped to this cell"""
    box = cell_box(cell)
    out = []
    for l in D.lines:
        if l.get("kind") == "waterway=stream" and len(l.get("pts") or []) > 1:
            g = LineString([p[:2] for p in l["pts"]])
            if not g.intersects(box): continue
            q = g.intersection(box)
            for part in (q.geoms if q.geom_type.startswith("Multi") else [q]):
                if part.geom_type == "LineString" and part.length > 8:
                    out.append(part)
    return out


def _stream_channel(m, cell, lod):
    """the stream as a shallow channel: gravel bed and a narrow water ribbon laid a
    couple of cm above the grass, both draped on the terrain so they follow it."""
    sf = surfaces(cell)
    grass = sf.get("grass")
    if grass is None or grass.is_empty: return
    box = cell_box(cell)
    step = 2 if lod == 0 else 4
    for g in _streams(cell):
        bed = g.buffer(1.9).intersection(grass).intersection(box)
        if bed.is_empty or bed.area < 12: continue
        m.drape("gravel", bed, .09, step, _BED_TINT)
        wat = g.buffer(1.05).intersection(grass).intersection(box)
        if not wat.is_empty and wat.area > 6:
            m.drape("water", wat, .115, step, _WATER_TINT)


def _stream_trees(m, cell, free2, lod):
    """a willow and some shrubs on the bank - the stream is not bare grass"""
    r = rng(cell, "stream")
    for g in _streams(cell):
        kinds = ("willow", "shrub", "shrub") if g.length > 120 else ("willow", "shrub")
        for i, kind in enumerate(kinds):
            t = max(.06, min(.94, (i + 1) / (len(kinds) + 1) + r.uniform(-.05, .05)))
            p = g.interpolate(t, normalized=True)
            p2 = g.interpolate(min(.99, t + .01), normalized=True)
            dx, dy = p2.x - p.x, p2.y - p.y
            d = math.hypot(dx, dy) or 1
            side = 1 if i % 2 == 0 else -1
            off = r.uniform(2.3, 3.0) * side
            x, y = p.x - dy / d * off, p.y + dx / d * off
            if not free2.contains(Point(x, y)): continue
            z = float(ground(x, y)) + .06
            if kind == "willow":
                kit.add(m, "tree/willow", 0 if lod == 0 else 1, pos=(x, y, z), rot=r.uniform(0, 360), scale=r.uniform(.8, 1.05))
            else:
                kit.add(m, r.choice(("tree/shrub", "tree/shrub_b")), 0 if lod == 0 else 1, pos=(x, y, z), rot=r.uniform(0, 360), scale=r.uniform(.7, 1.1))


def build(cell, m, lod):
    _stream_channel(m, cell, lod)
    if lod == 0:
        sf, free, free2, lane = _site(cell)
        _stream_trees(m, cell, free2, lod)
        for b in D.in_cell("buildings", cell):
            if (b.get("levels") or 9) > 2: continue
            zone = b.poly().buffer(9).intersection(free2)
            parts = [p for p in _polys(zone) if p.area > 35]
            if not parts: continue
            yard = max(parts, key=lambda p: p.area)
            r = rng(b.id, "yard")
            c = yard.representative_point()
            mx, my, ang, L = _long_edge(yard)
            hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
            if r.random() < .5 and L > 7:                                       # clothesline across the yard
                s = _seg(free2, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
                if s: _clothesline(m, *s, r)
            if r.random() < .45:                                                # a tilled bed
                bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
                if not bed.is_empty and bed.area > 12:
                    _garden(m, bed, r)
            if r.random() < .5:                                                 # wood pile along a yard edge
                ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
                fa = ang + math.pi / 2
                ca, sa = math.cos(fa), math.sin(fa)
                for pull in (.12, .3, .5):
                    wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                    corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                    if all(free2.contains(Point(*q)) for q in corners):
                        _woodpile(m, wx, wy, fa, r)
                        break
            if r.random() < .55 and L > 6:                                      # one fence along one yard side
                ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
                s = _seg(free2, mx - ex, my - ey, mx + ex, my + ey)
                if s:
                    if r.random() < .55: _fence(m, *s, r.choice(_FENCE))
                    else: _wirefence(m, *s, r)
            if r.random() < .3 and L > 6:                                       # beehives in from the house
                ix, iy = c.x - mx, c.y - my
                d = math.hypot(ix, iy) or 1
                ox, oy = ix / d * 1.5, iy / d * 1.5
                ca, sa = math.cos(ang), math.sin(ang)
                for t in (.3, .5, .7):
                    wx, wy = mx + math.cos(ang) * L * (t - .5) + ox, my + math.sin(ang) * L * (t - .5) + oy
                    corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.95, .95) for v in (-.55, .55)]
                    if all(free2.contains(Point(*q)) for q in corners):
                        _beehives(m, wx, wy, ang, r)
                        break


def place(cell):
    sf, free, free2, lane = _site(cell)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    for name, x, y, rot in _SPOTS:
        p = Point(x, y)
        if free2.contains(p) and not lane.contains(p):
            out.append((name, x, y, z(x, y), rot, 1.0))
    return out