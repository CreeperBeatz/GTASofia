"""c03_17 (Faculty estate south edge, former village of Drastar): yard life of the
one-storey houses -- worn soil tracks from the wall to the street, clothes lines,
tilled beds, wood piles, low plank fences; the numbered worker colony (addr 1-7)
gets worn tracks to its service road; the two 1986 dormitories get paved door
paths from the footway; the wood strip along the service road gets a walk and a
bench. Everything is placed from the real surfaces and never stands in a lane."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "wood")
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded village paint
_TRACKS = 26                                                           # worn tracks to the street
# the numbered worker colony (addr 1-7 and its two neighbours), service road w409610645
_COLONY = ("w167325126", "w167325468", "w167325624", "w167325850", "w167325971",
           "w167326044", "w167326139", "w409610581", "w425203268")
_COLONY_ROAD = "w409610645"
_DORMS = ("m1898621824", "m1898821882")
_FOOTWAY = "w444829553"                       # the footway between the two dormitories
WOOD_WALK = ((-1076, 1808), (-1064, 1826), (-1055, 1846), (-1051, 1866))   # worn walk into the wood strip


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        inner = cell_box(cell).buffer(-2.5)
        hs = [b.poly() for b in D.buildings if SBox(*D.cells[cell]["bounds"]).buffer(30).intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        c = _C[cell] = (preps, inner, hs, sf)
    return c


def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None


def _free(sf, inner):
    """Ground a worn track or a fence may stand on: yards, grass, wood, bare -- minus roads and buildings."""
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "industrial"))
    g = U(("yard", "grass", "bare", "wood")).difference(blocked).intersection(inner)
    shapely.prepare(g)
    return g


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _track(m, preps, inner, x0, y0, nx, ny, r, maxl, width, dz, mat, tint):
    """A worn strip from (x0, y0) along the unit normal (nx, ny), stopped where the walkable
    ground ends. Returns the polyline drawn (or None)."""
    pts, d = [(x0, y0)], 0.
    while d < maxl:
        x, y = x0 + nx * (d + .7), y0 + ny * (d + .7)
        if not inner.contains(Point(x, y)) or _surf(preps, x, y) not in _WALK: break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return None
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .35, cap_style=1), dz - .03, 3.)
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)
    return pts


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
    """one tilled bed with a bush or two (cheap lod: these are small, seen from the street)"""
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(SBox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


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


def build(cell, m, lod):
    if lod > 0: return
    preps, inner, hs, sf = _ctx(cell)
    free = _free(sf, inner)

    # ---- worn soil tracks from the wall of a street-facing house towards the street,
    #      and the low plank fence of the front garden with a gate where the track leaves
    made = 0
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartments") or (b.get("levels") or 9) > 3: continue
        r = rng(b.id, "front")
        if r.random() >= .8: continue
        cands = [e for e in b.edges if e.get("road") and e["len"] > 3.5 and e.get("party", 0) < .5]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        t = None
        if r.random() < .72 and made < _TRACKS:
            t = r.uniform(.3, .7)
            sx, sy = p[0] + (q[0] - p[0]) * t + nx * .15, p[1] + (q[1] - p[1]) * t + ny * .15
            if _track(m, preps, inner, sx, sy, nx, ny, r, 13., 1.15, .10, "soil", None): made += 1
        if r.random() < .62:                                          # front fence, gate gap at the track
            rf = rng(b.id, "fence")
            tt = t if t is not None else rf.uniform(.3, .7)
            L = e["len"]; g = min(.9 / L, .12)
            for off in (1.2, 1.8, 2.4, 3.0, 3.8):
                ax, ay = p[0] + nx * off, p[1] + ny * off
                bx, by = q[0] + nx * off, q[1] + ny * off
                pts = [(ax + (bx - ax) * u, ay + (by - ay) * u) for u in [i / 12. for i in range(13)]]
                if not all(inner.contains(Point(x, y)) and free.contains(Point(x, y)) and not R.in_lane(x, y, .25) for x, y in pts): continue
                col = rf.choice(_FENCE)
                for u0, u1 in ((0, max(0., tt - g)), (min(1., tt + g), 1)):
                    if u1 - u0 < .12: continue
                    x0, y0 = ax + (bx - ax) * u0, ay + (by - ay) * u0
                    x1, y1 = ax + (bx - ax) * u1, ay + (by - ay) * u1
                    s = _seg(free, x0, y0, x1, y1)
                    if s: _fence(m, *s, col)
                break
        elif r.random() < .55:                                        # a clipped hedge instead of a plank fence
            rf = rng(b.id, "hed")
            tt = t if t is not None else rf.uniform(.3, .7)
            L = e["len"]; g = min(1.1 / L, .12)
            for off in (1.2, 1.8, 2.4):
                ax, ay = p[0] + nx * off, p[1] + ny * off
                bx, by = q[0] + nx * off, q[1] + ny * off
                pts = [(ax + (bx - ax) * u, ay + (by - ay) * u) for u in [i / 12. for i in range(13)]]
                if not all(inner.contains(Point(x, y)) and free.contains(Point(x, y)) and not R.in_lane(x, y, .25) for x, y in pts): continue
                for u0, u1 in ((0, max(0., tt - g)), (min(1., tt + g), 1)):
                    if u1 - u0 < .12: continue
                    x0, y0 = ax + (bx - ax) * u0, ay + (by - ay) * u0
                    x1, y1 = ax + (bx - ax) * u1, ay + (by - ay) * u1
                    s = _seg(free, x0, y0, x1, y1)
                    if not s: continue
                    x0, y0, x1, y1 = s
                    if math.hypot(x1 - x0, y1 - y0) < 3.: continue        # short stubs read as lumps, not hedges
                    n = max(2, math.ceil(math.hypot(x1 - x0, y1 - y0) / .9))
                    hp = np.array([(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)])
                    kit.hedge(m, hp, [ground(x, y) for x, y in hp], rf.uniform(1., 1.2), 0, rf, half=.32)
                break

    # ---- the worker colony: worn tracks from every house towards its service road
    road = next((r for r in D.roads if r["id"] == _COLONY_ROAD), None)
    if road:
        ln = LineString([pt[:2] for pt in road["pts"]])
        for bid in _COLONY:
            b = D.by_id.get(bid)
            if not b: continue
            r = rng(bid, "ctrack")
            cands = [e for e in b.edges if e["len"] > 4 and e.get("party", 0) < .5]
            if not cands: continue
            e = max(cands, key=lambda e: e["len"])
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            sx, sy = (p[0] + q[0]) / 2 + e["normal"][0] * .15, (p[1] + q[1]) / 2 + e["normal"][1] * .15
            tp = ln.interpolate(ln.project(Point(sx, sy)))
            dx, dy = tp.x - sx, tp.y - sy
            L = math.hypot(dx, dy) or 1
            if L < 3: continue
            _track(m, preps, inner, sx, sy, dx / L, dy / L, r, min(24., L), 1.1, .10, "soil", None)

    # ---- the two 1986 dormitories: paved door paths from the footway between them
    fw = next((r for r in D.roads if r["id"] == _FOOTWAY), None)
    if fw:
        ln = LineString([pt[:2] for pt in fw["pts"]])
        for bid in _DORMS:
            b = D.by_id.get(bid)
            if not b: continue
            r = rng(bid, "door")
            cands = [e for e in b.edges if e["len"] > 4 and e.get("party", 0) < .5]
            if not cands: continue
            e = min(cands, key=lambda e: ln.distance(Point((b.ring[e["i"]][0] + b.ring[(e["i"] + 1) % len(b.ring)][0]) / 2,
                                                           (b.ring[e["i"]][1] + b.ring[(e["i"] + 1) % len(b.ring)][1]) / 2)))
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            sx, sy = (p[0] + q[0]) / 2 + e["normal"][0] * .15, (p[1] + q[1]) / 2 + e["normal"][1] * .15
            tp = ln.interpolate(ln.project(Point(sx, sy)))
            dx, dy = tp.x - sx, tp.y - sy
            L = math.hypot(dx, dy) or 1
            if L < 4 or L > 30: continue
            _track(m, preps, inner, sx, sy, dx / L, dy / L, r, L, 1.8, .13, "paving_slab", None)

    # ---- a worn walk into the wood strip along the service road
    line = LineString(WOOD_WALK)
    pts = []
    for u in [i / 24. for i in range(25)]:
        x, y = line.interpolate(u, normalized=True).coords[0]
        if inner.contains(Point(x, y)) and _surf(preps, x, y) in _WALK and not R.in_lane(x, y, .4):
            pts.append((x, y))
    if len(pts) > 3:
        line = LineString(pts)
        m.drape("gravel", line.buffer(.85, cap_style=1), .08, 3.)
        m.drape("soil", line.buffer(.55, cap_style=1), .11, 2.)

    # ---- yard life of the village houses
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartments") or (b.get("levels") or 9) > 3: continue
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
        if r.random() < .34:
            bed = yard.buffer(-1.8).intersection(SBox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .38:                                          # wood pile by the house side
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
    preps, inner, hs, sf = _ctx(cell)

    def surf(x, y):
        return _surf(preps, x, y)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(surf(x, y), .06)

    def ok(x, y, want, rot=None, half=0.):
        c = surf(x, y)
        if c is None or c not in want or not inner.contains(Point(x, y)): return False
        if R.in_lane(x, y, .45): return False
        p = Point(x, y)
        if any(g.distance(p) < 2.2 + half for g in hs): return False
        return True

    out = []
    # the wood strip: a bench at the walk and a picnic table in the clearing by its end
    if ok(-1073.5, 1815, ("grass", "yard", "path_paved"), half=1.2):
        out.append(("furniture/bench", -1073.5, 1815, z(-1073.5, 1815), 55, 1.0))
    if ok(-1049, 1888, ("grass", "yard", "wood"), half=1.4):
        out.append(("furniture/picnic_table", -1049, 1888, z(-1049, 1888), 15, 1.0))
    # the big grass place north of the houses: benches towards the colony and the dorm road
    if ok(-1073, 1936, ("grass", "yard"), half=1.2):
        out.append(("furniture/bench", -1073, 1936, z(-1073, 1936), 100, 1.0))
    if ok(-1097, 1955, ("grass", "yard"), half=1.2):
        out.append(("furniture/bench", -1097, 1955, z(-1097, 1955), 250, 1.0))
    # bins: at the colony track head and by the dormitory door paths
    if ok(-1094.5, 1962, ("grass", "yard", "path_unpaved"), half=.8):
        out.append(("furniture/bin_steel", -1094.5, 1962, z(-1094.5, 1962), 0, 1.0))
    if ok(-1022, 1876, ("grass", "yard", "pavement", "path_paved"), half=.8):
        out.append(("furniture/bin_steel", -1022, 1876, z(-1022, 1876), 90, 1.0))
    # a bench on the Drastar pavement where the street bends
    for x, y, rot in [(-1163, 1946, 20), (-1160, 1938, 15)]:
        if ok(x, y, ("pavement", "path_paved"), half=1.2):
            out.append(("furniture/bench_iron" if rot == 20 else "furniture/bench", x, y, z(x, y), rot, 1.0))
            break
    return out