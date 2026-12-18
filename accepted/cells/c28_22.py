"""c28_22 (residential block south of bul. Gen. Danail Nikolaev): the 1969 panel slabs and
the 1940s co-op blocks around the little streets Beli Iskar / Hristo Kovachev / Eksarh Yosif.
Worn soil tracks from the walls to the street, paved door paths from the slab entrances to
the footway, clothes lines and tilled beds in the shared yards, low fences and hedges,
bins and benches where the shops are. Everything is placed from the real surfaces and
never stands in a traffic lane."""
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
_WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "wood", "pavement", "path_paved")
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]
_TRACKS = 22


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
    """Ground a worn track or a fence may stand on: yards, grass, bare -- minus roads and buildings."""
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "industrial"))
    g = U(("yard", "grass", "bare", "wood", "parking")).difference(blocked).intersection(inner)
    shapely.prepare(g)
    return g


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _track(m, preps, inner, x0, y0, nx, ny, r, maxl, width, dz, mat, tint=None, walk=_WALK):
    """A worn strip from (x0, y0) along the unit normal (nx, ny), stopped where the walkable
    ground ends. Returns the polyline drawn (or None)."""
    pts, d = [(x0, y0)], 0.
    while d < maxl:
        x, y = x0 + nx * (d + .7), y0 + ny * (d + .7)
        if not inner.contains(Point(x, y)) or _surf(preps, x, y) not in walk: break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return None
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .3, cap_style=1), dz - .03, 3.)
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


def _garden(m, poly, r):
    """one tilled bed with a bush or two"""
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


def _bin(m, x, y, rot=0.):
    """a steel yard bin against a wall"""
    z = ground(x, y)
    m.box("metal_dark", (x, y, z + .45), (.85, .6, .9), rot=rot, color="#5d6a63")
    m.box("metal", (x, y, z + .93), (.9, .65, .07), rot=rot, color="#6e7a74")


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

    # ---- worn soil tracks and low fences from the street-facing wall of the low blocks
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
        if r.random() < .75 and made < _TRACKS:
            t = r.uniform(.3, .7)
            sx, sy = p[0] + (q[0] - p[0]) * t + nx * .15, p[1] + (q[1] - p[1]) * t + ny * .15
            if _track(m, preps, inner, sx, sy, nx, ny, r, 15., 1.15, .10, "soil"): made += 1
        if r.random() < .6:                                           # front fence, gate gap at the track
            rf = rng(b.id, "fence")
            tt = t if t is not None else rf.uniform(.3, .7)
            L = e["len"]; g = min(.9 / L, .12)
            for off in (1.2, 1.8, 2.4):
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

    # ---- paved door paths from the slab-building entrances towards the footway
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 5 or not b.get("entrances"): continue
        r = rng(b.id, "door")
        ents = list(b.entrances)
        r.shuffle(ents)
        for ent in ents[:3]:
            e = b.edges[ent["edge"]]
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            L = e["len"] or 1
            t = min(.95, max(.05, ent.get("at", L / 2) / L))
            nx, ny = e["normal"]
            sx, sy = p[0] + (q[0] - p[0]) * t + nx * .2, p[1] + (q[1] - p[1]) * t + ny * .2
            _track(m, preps, inner, sx, sy, nx, ny, r, 30., 1.7, .13, "paving_slab", walk=("yard", "grass", "bare", "parking", "pavement", "path_paved", "path_unpaved"))
            if r.random() < .5:                                       # a bin by the door
                bx, by = sx + nx * 1.3 + (q[0] - p[0]) / L * 1.2, sy + ny * 1.3 + (q[1] - p[1]) / L * 1.2
                if inner.contains(Point(bx, by)) and _surf(preps, bx, by) in _WALK and not R.in_lane(bx, by, .5):
                    _bin(m, bx, by, math.degrees(math.atan2(ny, nx)))

    # ---- yard life of the shared courtyards (clothes lines, beds) on the free ground
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartments"): continue
        zone = b.poly().buffer(9).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        cxs = list(yard.centroid.coords)[0]
        if r.random() < .45 and yard.area > 120:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            ang = math.atan2(c.y - ext[1], c.x - ext[0])
            hx, hy = math.cos(ang) * min(3., yard.area ** .5 * .3), math.sin(ang) * min(3., yard.area ** .5 * .3)
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .4:
            bed = yard.buffer(-1.8).intersection(SBox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)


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
    # benches and bins on the boulevard pavement by the shop slab (addr 10, Maria Evgenieva / Еконт)
    b = D.by_id.get("w362862264")
    if b:
        e = b.edges[2]
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        L = e["len"]
        for t, want in ((.2, "furniture/bench_iron"), (.55, "furniture/bench_iron")):
            x, y = p[0] + (q[0] - p[0]) * t + nx * 1.6, p[1] + (q[1] - p[1]) * t + ny * 1.6
            if ok(x, y, ("pavement", "path_paved"), half=1.1):
                out.append((want, x, y, z(x, y), math.degrees(math.atan2(-ny, -nx)), 1.0))
        for t in (.35, .75):
            x, y = p[0] + (q[0] - p[0]) * t + nx * 1.2, p[1] + (q[1] - p[1]) * t + ny * 1.2
            if ok(x, y, ("pavement", "path_paved"), half=.7):
                out.append(("furniture/bin_steel", x, y, z(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    # the 1969 slab at addr 8: bins at the two staircases on the boulevard side
    b = D.by_id.get("w519116874")
    if b:
        e = max([e for e in b.edges if e.get("road")], key=lambda e: e["len"], default=None)
        if e:
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            for t in (.25, .7):
                x, y = p[0] + (q[0] - p[0]) * t + nx * 1.1, p[1] + (q[1] - p[1]) * t + ny * 1.1
                if ok(x, y, ("pavement", "path_paved", "yard", "grass"), half=.7):
                    out.append(("furniture/bin_steel", x, y, z(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    # a bench where the footway bends by the gallery (w538850258)
    b = D.by_id.get("w538850258")
    if b:
        e = max([e for e in b.edges if e.get("road")], key=lambda e: e["len"], default=None)
        if e:
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            x, y = (p[0] + q[0]) / 2 + nx * 1.5, (p[1] + q[1]) / 2 + ny * 1.5
            if ok(x, y, ("pavement", "path_paved"), half=1.1):
                out.append(("furniture/bench_iron", x, y, z(x, y), math.degrees(math.atan2(-ny, -nx)), 1.0))
    return out