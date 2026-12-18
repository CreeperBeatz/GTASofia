"""c21_17 (old Centre / Triaditsa, around Knyaz Boris I x Alabin): street life of
the perimeter blocks -- worn soil paths across the courtyards from the facade
doors to the middle, the gate path from the street-side yard edge, paved door
steps from the footway to the mapped entrances, clothes lines in the big yards,
low fences and hedges of the few old houses; on the pavements benches, bins and
bike racks at the tram stops (the shelters themselves are placed by furniture).
Everything stands on the real surfaces and never in a lane."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "wood")
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#c8c0b0"]      # faded town paint
_YARD_MIN = 150.0                                          # m2: courtyards worth dressing
_PATH_W = (1.0, 1.5)                                       # worn courtyard path width, m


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
        hs = [b.poly() for b in D.buildings if cell_box(cell).buffer(30).intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        hsu = shapely.union_all(hs); shapely.prepare(hsu)
        c = _C[cell] = (preps, inner, hs, hsu, sf)
    return c


def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None


def _free(sf, inner):
    """Ground a fence, a line or a worn path may stand on: yards, grass, bare -- minus
    roads, pavements and buildings."""
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "industrial"))
    g = U(("yard", "grass", "bare", "wood")).difference(blocked).intersection(inner)
    shapely.prepare(g)
    return g


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _path(m, x0, y0, x1, y1, width, base, top, dz, clip=None):
    """A worn strip from (x0, y0) to (x1, y1), stopped where `clip` (or the cell) ends."""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2: return
    n = max(2, math.ceil(L / .8))
    pts = [(x0, y0)]
    for i in range(1, n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if clip is not None and not clip.contains(Point(x, y)): break
        pts.append((x, y))
    if len(pts) < 2: return
    line = LineString(pts)
    m.drape(base, line.buffer(width / 2 + .3, cap_style=1), dz - .03, 3.)
    m.drape(top, line.buffer(width / 2, cap_style=1), dz, 2.)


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


def _fence(m, x0, y0, x1, y1, metal, color):
    """Low fence: painted wooden pickets or dark iron bars with two rails."""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.2))
    mat = "metal_dark" if metal else "wood"
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, mat, .05 if metal else .09, None if metal else color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in ((h - .1, h * .55) if metal else (h - .12, h * .52)):
        m.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .03, .08), rot=a, color=None if metal else color)
    if metal:                                                        # vertical bars between the posts
        nb = max(2, round(L / .35))
        for i in range(1, nb):
            t = i / nb
            m.box("metal_dark", (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, zm + h / 2 - .08), (.02, .02, h - .16), rot=a)


def _hedge(m, x0, y0, x1, y1, r):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 3: return
    n = max(2, math.ceil(L / .9))
    hp = np.array([(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)])
    kit.hedge(m, hp, [ground(x, y) for x, y in hp], r.uniform(1., 1.2), 0, r, half=.32)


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


def _roads_near(x, y, rad):
    out = []
    for r in D.roads:
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.distance(Point(x, y)) < rad: out.append(ln)
    return out


def build(cell, m, lod):
    if lod > 0: return
    preps, inner, hs, hsu, sf = _ctx(cell)
    free = _free(sf, inner)

    # ---- the courtyards: worn paths from the facade doors to the middle of the yard,
    #      the gate path from the yard edge towards the street, a clothes line now and then
    yards = [p for p in _polys(sf.get("yard")) if p.area > _YARD_MIN]
    for yard in sorted(yards, key=lambda p: -p.area)[:12]:
        c = yard.representative_point()
        r = rng((round(c.x), round(c.y)), "yard")
        # boundary samples that touch a facade: the doors of the staircases
        ring = list(yard.exterior.coords)
        doors = []
        for i in range(len(ring) - 1):
            x, y = ring[i]
            if not inner.contains(Point(x, y)): continue
            if hsu.distance(Point(x, y)) < .9: doors.append((x, y, math.atan2(y - c.y, x - c.x)))
        doors.sort(key=lambda d: d[2])
        kept = []
        for x, y, a in doors:                                        # spread the picks around the yard
            if all(abs((a - b + math.pi) % (2 * math.pi) - math.pi) > .9 for _, _, b in kept): kept.append((x, y, a))
        for x, y, _ in kept[:3]:
            w = r.uniform(*_PATH_W)
            _path(m, x, y, c.x, c.y, w, "gravel", "soil", .10, yard)
        # the gate path: the yard edge closest to a street, towards the middle
        roads = _roads_near(c.x, c.y, 40.)
        if roads:
            best = min(((min(ln.distance(Point(x, y)) for ln in roads), x, y) for x, y in ring[:-1]))
            if best[0] < 16.:
                _path(m, best[1], best[2], c.x, c.y, r.uniform(1.4, 1.8), "gravel", "soil", .10, yard)
        # a clothes line between two far-apart doors
        if yard.area > 320 and len(kept) >= 2 and r.random() < .65:
            (ax, ay, _), (bx, by, _) = kept[0], kept[-1]
            s = _seg(free, ax + (c.x - ax) * .15, ay + (c.y - ay) * .15, bx + (c.x - bx) * .15, by + (c.y - by) * .15)
            if s: _clothesline(m, *s, r)

    # ---- paved door steps: from the mapped entrance across the footway
    for b in D.in_cell("buildings", cell):
        ents = b.get("entrances") or []
        for e in ents[:1]:
            ring, edges = b["ring"], b["edges"]
            i = e.get("edge", 0) % len(ring)
            ed = next((ed for ed in edges if ed.get("i") == i), None)
            if ed is None: continue
            p0, p1 = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.
            t = min(.85, max(.15, (e.get("at") or L / 2) / L))
            nx, ny = ed["normal"]
            ex, ey = p0[0] + (p1[0] - p0[0]) * t + nx * .15, p0[1] + (p1[1] - p0[1]) * t + ny * .15
            r = rng(b.id, "step")
            pts, d = [(ex, ey)], 0.
            while d < 22.:
                x, y = ex + nx * (d + .7), ey + ny * (d + .7)
                if not inner.contains(Point(x, y)): break
                s = _surf(preps, x, y)
                if s in ("carriageway", "tram_bed", "building", "cut", "water", "cycleway"): break
                if s not in ("pavement", "path_paved", "yard", "grass", "bare", "parking"): break
                pts.append((x, y)); d += .7
            if len(pts) < 3: continue
            line = LineString(pts)
            if _surf(preps, *pts[-1]) in ("yard", "grass"):           # entrance into the courtyard: worn path
                m.drape("gravel", line.buffer(.95, cap_style=1), .07, 3.)
                m.drape("soil", line.buffer(.7, cap_style=1), .10, 2.)
            else:                                                     # paved door step to the footway
                m.drape("paving_slab", line.buffer(.8, cap_style=1), .13, 2.)

    # ---- the old houses: low fence or hedge along the street, gate at the door
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or (b.get("levels") or 9) > 3: continue
        cands = [ed for ed in b.edges if ed.get("road") and ed.get("len", 0) > 5 and ed.get("party", 0) < .5]
        if not cands: continue
        ed = max(cands, key=lambda ed: ed["len"])
        r = rng(b.id, "front")
        if r.random() >= .85: continue
        p, q = b.ring[ed["i"]], b.ring[(ed["i"] + 1) % len(b.ring)]
        nx, ny = ed["normal"]
        L = ed["len"]
        ents = b.get("entrances") or []
        tt = .5
        for e in ents:
            if e.get("edge", -1) == ed["i"]: tt = min(.8, max(.2, (e.get("at") or L / 2) / L)); break
        g = min(1.3 / L, .15)
        metal = r.random() < .45
        color = r.choice(_FENCE)
        for off in (1.1, 1.8, 2.6, 3.4, 4.6):
            ax, ay = p[0] + nx * off, p[1] + ny * off
            bx, by = q[0] + nx * off, q[1] + ny * off
            pts = [(ax + (bx - ax) * u, ay + (by - ay) * u) for u in [i / 12. for i in range(13)]]
            if not all(inner.contains(Point(x, y)) and free.contains(Point(x, y)) and not R.in_lane(x, y, .3) for x, y in pts): continue
            for u0, u1 in ((0, max(0., tt - g)), (min(1., tt + g), 1)):
                if u1 - u0 < .12: continue
                x0, y0 = ax + (bx - ax) * u0, ay + (by - ay) * u0
                x1, y1 = ax + (bx - ax) * u1, ay + (by - ay) * u1
                s = _seg(free, x0, y0, x1, y1)
                if not s: continue
                if metal or r.random() < .72: _fence(m, *s, metal, color)
                else: _hedge(m, *s, r)
            break


def place(cell):
    preps, inner, hs, hsu, sf = _ctx(cell)

    def surf(x, y):
        return _surf(preps, x, y)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(surf(x, y), .06)

    def find(x, y, want, rad=3.2):
        """a standing spot near (x, y): wanted surface, inside the cell, out of the lane,
        clear of the buildings"""
        rings = [(0., 0.)]
        for k in (1.2, 2.4, 3.6):
            rings += [(math.cos(a) * k, math.sin(a) * k) for a in [i * math.pi / 4 for i in range(8)]]
        for dx, dy in rings:
            px, py = x + dx, y + dy
            s = surf(px, py)
            if s not in want or not inner.contains(Point(px, py)): continue
            if R.in_lane(px, py, .55): continue
            if hsu.distance(Point(px, py)) < 1.2: continue
            return px, py
        return None

    def face(x, y, rad=45.):
        """angle towards the nearest street (the bench looks at it)"""
        best, ba = 1e9, 0.
        for ln in _roads_near(x, y, rad):
            q = ln.interpolate(ln.project(Point(x, y)))
            d = math.hypot(q.x - x, q.y - y)
            if d < best: best, ba = d, math.degrees(math.atan2(q.y - y, q.x - x))
        return ba

    out = []
    r = rng(cell, "street")
    # benches on the pavements: Knyaz Boris I (two sides), the tram stop, Alabin by the
    # Vitosha stop, and one each on the two little grass places in the blocks
    for x, y, want, fr in [
        (2414, 1870, ("pavement",), True),          # Knyaz Boris I, west footway
        (2432, 1880, ("pavement",), True),          # Knyaz Boris I, east footway
        (2449, 1961, ("pavement",), True),          # Alabin, beside the tram stop
        (2585, 1939, ("pavement",), True),          # Alabin, by the Vitosha stop
        (2477, 1813, ("grass", "yard"), False),     # the grass place south of Dencoglu
        (2575, 1905, ("grass",), False),            # the grass place east of Lavel
    ]:
        s = find(x, y, want)
        if not s: continue
        rot = face(*s) + r.uniform(-6, 6) if fr else r.uniform(0, 360)
        out.append(("furniture/bench" if r.random() < .6 else "furniture/bench_iron", s[0], s[1], z(*s), rot, .95 + .1 * r.random()))
    # bins: at the tram stop, by the Vitosha stop and on the Knyaz Boris footway
    for x, y in [(2448, 1962), (2584, 1938), (2432, 1877)]:
        s = find(x, y, ("pavement", "path_paved", "yard"))
        if s: out.append(("furniture/bin_steel", s[0], s[1], z(*s), r.uniform(0, 360), 1.0))
    # bike racks: at both tram stops, aligned with the street
    for x, y in [(2449.5, 1963), (2583.5, 1937.5)]:
        s = find(x, y, ("pavement",))
        if s: out.append(("furniture/bike_rack", s[0], s[1], z(*s), face(*s, 30.) + r.uniform(-8, 8), 1.0))
    return out