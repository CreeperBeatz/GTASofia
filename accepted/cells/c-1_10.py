"""The villa quarter south of the shopping street: a kindergarten yard with a small
play set, clotheslines in the fenced villa gardens, worn gravel lines from the
kindergarten to the street, a bench under the scrub. All geometry on open ground,
never in a lane, never inside a house."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.11                                       # over the yard patches, under the pavement
GRAVEL = ("#d8d4ca", "#cfc9bd")                      # pale gravel, only now and then
WORN = ("#c2a98c", "#b59d82", "#a9927a")             # trodden earth: desire lines are worn dirt
SOIL_T = ("#b9b4b0", "#ada7a2")                      # darker trodden patches
POST = "#6f7478"
WOODP = "#7d6a52"
WIRE = "#45484b"
CLOTH = ("#c9cdd0", "#b7c1c9", "#d1c8b9", "#a9b1b7", "#c3b5a5", "#9ea7ac", "#c7c1b3")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "bare": .05}
SOFT = ("grass", "yard", "bare")
HARD = SOFT + ("pavement", "path_paved", "path_unpaved")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in HARD + ("playground", "pitch", "flowerbed", "industrial"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.06)


def _area(cell, sf, kinds, lane_m, bld_m):
    bx = cell_box(cell)
    near = bx.buffer(30)
    parts = [sf[k] for k in kinds if sf.get(k) is not None and not sf[k].is_empty]
    g = unary_union(parts).intersection(bx) if parts else None
    if g is None or g.is_empty:
        return None
    lanes = unary_union([R.line(r).buffer(r["width"] / 2 + lane_m, cap_style=2)
                         for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                        or [Point(1e7, 1e7)])
    blds = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)] or [Point(1e7, 1e7)])
    return g.difference(lanes).difference(blds.buffer(bld_m))


def _stub(m, free, p0, nrm, length, width, r, lod):
    if free is None:
        return
    px, py = nrm[1], -nrm[0]
    bend = r.uniform(-0.22, 0.22) * min(length, 14.0)
    mid = (p0[0] + nrm[0] * length * 0.55 + px * bend, p0[1] + nrm[1] * length * 0.55 + py * bend)
    end = (p0[0] + nrm[0] * length + px * bend * 1.6, p0[1] + nrm[1] * length + py * bend * 1.6)
    g = LineString([p0, mid, end]).buffer(width / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty or g.area < 2.5:
        return
    q = r.random()
    if q < 0.22:
        m.drape("soil", g, PATH_DZ, 2 if lod == 0 else 4, r.choice(SOIL_T))
    elif q < 0.78:
        m.drape("gravel", g, PATH_DZ, 2 if lod == 0 else 4, r.choice(WORN))
    else:
        m.drape("gravel", g, PATH_DZ, 2 if lod == 0 else 4, r.choice(GRAVEL))


def _kindergarten_paths(cell, m, free, lod):
    """Worn lines from the kindergarten yard to the two streets beside it."""
    rr = rng((cell, "kg"), "kg")
    _stub(m, free, (-1957.0, 456.0), (-0.25, -0.97), 22.0, 2.2, rr, lod)     # south, to the cross street
    _stub(m, free, (-1930.0, 462.0), (0.94, -0.34), 20.0, 1.9, rr, lod)      # east, to the north-south street
    _stub(m, free, (-1992.0, 458.0), (0.985, -0.17), 34.0, 1.7, rr, lod)     # across the yard, west gate to the street corner


def _line_spots(cell, free, n, sep, avoid=(), clear=1.2):
    if free is None:
        return []
    r = rng(cell, "lines")
    bx = cell_box(cell).bounds
    g = free.buffer(-clear)
    for a in avoid:
        g = g.difference(a)
    cand = []
    step = 3.0
    yy = bx[1] + 4
    while yy <= bx[3] - 4:
        xx = bx[0] + 4
        while xx <= bx[2] - 4:
            if g.contains(Point(xx, yy)):
                cand.append((xx, yy))
            xx += step
        yy += step
    r.shuffle(cand)
    out = []
    for p in cand:
        if all(math.dist(p, q) >= sep for q in out):
            out.append(p)
        if len(out) >= n:
            break
    return out


def _clothesline(m, free, x, y, r):
    if free is None:
        return
    L = r.uniform(4.0, 5.5)                           # villa gardens are small
    ok = free.buffer(0.6)
    a = b = None
    for _ in range(10):
        ang = r.uniform(0, math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        a = (x - ca * L / 2, y - sa * L / 2)
        b = (x + ca * L / 2, y + sa * L / 2)
        if all(ok.covers(Point(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)) for t in (0, .25, .5, .75, 1)):
            break
    else:
        return
    H = r.uniform(1.85, 2.15)
    za, zb = ground(*a), ground(*b)
    col = WOODP if r.random() < 0.5 else POST         # villa lines: wooden poles as often as steel
    for (px, py), zg in ((a, za), (b, zb)):
        m.tube("metal_dark", [(px, py, zg - 0.06), (px, py, zg + H)], 0.034, 6, col)

    def wire_z(t, h):
        return za + (zb - za) * t + h - 0.22 * t * (1 - t)

    for h in (H - 0.10, H - 0.52):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, wire_z(t, h)) for t in (0, .25, .5, .75, 1)]
        m.tube("metal_dark", pts, 0.006, 4, WIRE, caps=False)
    if r.random() < 0.85:
        ca = (b[0] - a[0]) / L
        sa = (b[1] - a[1]) / L
        for _ in range(r.randint(2, 4)):
            t = r.uniform(0.1, 0.9)
            w, hg = r.uniform(0.45, 0.85), r.uniform(0.55, 0.95)
            cx = a[0] + (b[0] - a[0]) * t
            cy = a[1] + (b[1] - a[1]) * t
            zt = wire_z(t, H - 0.10) - 0.03
            c = r.choice(CLOTH)
            p1, p2 = (cx - ca * w / 2, cy - sa * w / 2), (cx + ca * w / 2, cy + sa * w / 2)
            m.quad("fabric", (*p1, zt), (*p2, zt), (*p2, zt - hg), (*p1, zt - hg), c)
            m.quad("fabric", (*p1, zt - hg), (*p2, zt - hg), (*p2, zt), (*p1, zt), c)


def build(cell, m, lod):
    sf = surfaces(cell)
    free = _area(cell, sf, SOFT, 0.7, 0.4)
    _kindergarten_paths(cell, m, free, lod)
    if lod == 0:
        # clotheslines in the villa gardens: away from houses, fences and the pavement
        pav = sf.get("pavement")
        blds = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
        avoid = [blds.buffer(4.5)]
        if pav is not None and not pav.is_empty:
            avoid.append(pav.buffer(1.5))
        for (x, y) in _line_spots(cell, free, 5, 18, avoid, clear=1.0):
            _clothesline(m, free, x, y, rng((round(x), round(y)), "line"))


def place(cell):
    sf = surfaces(cell)
    free = _area(cell, sf, SOFT, 0.7, 0.4)
    hard = _area(cell, sf, HARD, 0.5, 0.2)            # containers may also stand on the pavement
    r = rng(cell, "furn")

    def ok(g, x, y):
        return g is not None and g.contains(Point(x, y))

    # ---- the kindergarten yard: the play set clustered in the middle of the strip
    sc = 0.85
    for (name, x, y, rot) in (("furniture/slide", -1975.0, 452.0, 0.0),
                              ("furniture/swing", -1968.0, 449.5, 0.0),
                              ("furniture/climbing_frame", -1959.0, 452.5, 25.0)):
        if ok(free, x, y):
            yield name, x, y, _z(x, y, _cls(sf, x, y)), rot, sc
    for (x, y, rot) in ((-1926.0, 457.0, 185.0), (-1993.0, 461.0, 15.0)):
        if ok(free, x, y):
            yield "furniture/bench_iron", x, y, _z(x, y, _cls(sf, x, y)), rot + r.uniform(-5, 5), 1.0

    # ---- a bench at the edge of the scrub by the path, a bin beside it
    bx, by = -1870.0, 460.0
    if ok(free, bx, by):
        rot = 180.0 + r.uniform(-8, 8)                # towards the street to the west
        yield "furniture/bench_iron", bx, by, _z(bx, by, _cls(sf, bx, by)), rot, 1.0
        ox, oy = bx, by + 1.15
        if ok(free, ox, oy):
            yield "furniture/bin_steel", ox, oy, _z(ox, oy, _cls(sf, ox, oy)), 30.0, 1.0

    # ---- waste containers by the two streets, where the collection lorry can pull up
    for (cx, cy, ang) in ((-1934.0, 437.0, 17.0), (-1903.0, 578.0, -12.0)):
        rr = rng((cell, round(cx), round(cy)), "cont")
        p = None
        for (gx, gy) in ((cx, cy), (cx + 1.5, cy), (cx - 1.5, cy), (cx, cy + 1.5), (cx, cy - 1.5)):
            if ok(hard, gx, gy):
                p = (gx, gy)
                break
        if p is None:
            continue
        gx, gy = p
        for k in range(2 if rr.random() < 0.6 else 1):
            ux, uy = gx - math.sin(math.radians(ang)) * 1.55 * k, gy + math.cos(math.radians(ang)) * 1.55 * k
            if ok(hard, ux, uy):
                yield "furniture/container", ux, uy, _z(ux, uy, _cls(sf, ux, uy)), ang + rr.uniform(-4, 4), 1.0