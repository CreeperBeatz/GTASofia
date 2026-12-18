"""Streets and courtyards west of the grocery blocks: worn desire lines from the
staircase doors of block 608 and from the low houses into the grove, clotheslines
in the open ground, benches and a picnic table on the grove track, containers by
the doors. All geometry on open ground, never in a lane."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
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


def _doors(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]
        n = len(ring)
        for e in (b.get("entrances") or []):
            i = e["edge"] % n
            p0, p1 = ring[i], ring[(i + 1) % n]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy) or 1.0
            out.append((p0[0] + dx / L * e["at"], p0[1] + dy / L * e["at"], dy / L, -dx / L, b["id"]))
    return out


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


def _grove_stubs(cell, m, free, lod):
    """Two worn lines from the low houses in the grove to the track between the trees."""
    tracks = [R.line(r) for r in D.in_cell("roads", cell) if r["kind"] == "track"]
    if not tracks:
        return
    tg = unary_union(tracks)
    for bid in ("w1241298412", "w431692648"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        xs = [p[0] for p in b["ring"]]
        ys = [p[1] for p in b["ring"]]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        q = nearest_points(Point(cx, cy), tg)[1]
        dx, dy = q.x - cx, q.y - cy
        L = math.hypot(dx, dy) or 1.0
        rr = rng((bid, "grove"), "grove")
        _stub(m, free, (cx, cy), (dx / L, dy / L), min(L + 2, 20.0), rr.uniform(1.4, 1.9), rr, lod)


def _line_spots(cell, free, n, sep, avoid=(), clear=1.2):
    if free is None:
        return []
    r = rng(cell, "lines")
    bx = cell_box(cell).bounds
    g = free.buffer(-clear)
    for a in avoid:
        g = g.difference(a)
    cand = []
    step = 3.5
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
    L = r.uniform(4.2, 6.0)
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
    H = r.uniform(1.95, 2.3)
    za, zb = ground(*a), ground(*b)
    col = POST if r.random() < 0.72 else WOODP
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
    for (x, y, nx, ny, bid) in _doors(cell):
        rr = rng((bid, round(x, 1), round(y, 1)), "door")
        if rr.random() < 0.12:
            continue
        _stub(m, free, (x, y), (nx, ny), rr.uniform(7, 18), rr.uniform(1.6, 2.3), rr, lod)
    _grove_stubs(cell, m, free, lod)
    if lod == 0:
        pav = sf.get("pavement")
        avoid = [pav.buffer(1.2)] if pav is not None and not pav.is_empty else []
        for (x, y) in _line_spots(cell, free, 3, 30, avoid):
            _clothesline(m, free, x, y, rng((round(x), round(y)), "line"))


def place(cell):
    sf = surfaces(cell)
    free = _area(cell, sf, SOFT, 0.7, 0.4)
    hard = _area(cell, sf, HARD, 0.5, 0.2)                # containers may also stand on the pavement
    r = rng(cell, "furn")
    doors = _doors(cell)

    def ok(g, x, y):
        return g is not None and g.contains(Point(x, y))

    def spot(nrm, x, y, dists):
        for d in dists:
            bx, by = x + nrm[0] * d, y + nrm[1] * d
            if ok(free, bx, by):
                return bx, by
        return None

    # ---- benches on the grove track, facing it; a bin beside each
    tracks = [R.line(q) for q in D.in_cell("roads", cell) if q["kind"] == "track"]
    tg = unary_union(tracks) if tracks else None
    n_bench = 0
    if tg is not None:
        for (x, y) in ((-2129.0, 634.0), (-2133.0, 671.0), (-2126.0, 648.0)):
            if n_bench >= 2:
                break
            if not ok(free, x, y):
                continue
            q = nearest_points(Point(x, y), tg)[1]
            rot = math.degrees(math.atan2(q.y - y, q.x - x))
            n_bench += 1
            yield "furniture/bench_iron" if r.random() < 0.6 else "furniture/bench", \
                x, y, _z(x, y, _cls(sf, x, y)), rot + r.uniform(-6, 6), r.uniform(0.92, 1.08)
            dn = math.hypot(q.x - x, q.y - y) or 1.0        # bin a step to the side of the bench
            ox, oy = x - (q.y - y) / dn * 1.15, y + (q.x - x) / dn * 1.15
            if ok(free, ox, oy):
                yield "furniture/bin_steel", ox, oy, _z(ox, oy, _cls(sf, ox, oy)), r.uniform(0, 360), 1.0

    # ---- a picnic table in the grove, off the track
    if ok(free, -2117.0, 657.0):
        yield "furniture/picnic_table", -2117.0, 657.0, _z(-2117.0, 657.0, _cls(sf, -2117.0, 657.0)), r.uniform(0, 180), 1.0

    # ---- two benches outside the doors of block 608
    n = 0
    for (x, y, nx, ny, bid) in doors:
        if n >= 2:
            break
        rr = rng((bid, round(x, 1), round(y, 1)), "bench")
        p = spot((nx, ny), x, y, (3.2, 4.6, 6.0))
        if p is None:
            continue
        n += 1
        yield "furniture/bench_iron", p[0], p[1], _z(p[0], p[1], _cls(sf, p[0], p[1])), \
            math.degrees(math.atan2(ny, nx)) + rr.uniform(-6, 6), 1.0

    # ---- waste containers: at the two ends of block 608, by the brick block and the retail
    cands = []
    if doors:
        ds = sorted(doors, key=lambda d: (d[0], d[1]))
        for d in (ds[0], ds[-1]):
            cands.append((d[0] + d[2] * 5.5, d[1] + d[3] * 5.5, d[2], d[3], "a"))
    cands.append((-2157.0, 711.0, 0.0, -1.0, "b"))        # Кукуряк 24, south-east corner
    cands.append((-2160.0, 706.0, 0.0, 1.0, "b"))
    for (cx, cy, nx, ny, key) in cands:
        rr = rng((cell, key, round(cx)), "cont")
        p = None
        for (gx, gy) in ((cx, cy), (cx + 2, cy), (cx - 2, cy), (cx, cy + 2), (cx, cy - 2)):
            if ok(hard, gx, gy):
                p = (gx, gy)
                break
        if p is None:
            continue
        cx, cy = p
        ang = math.degrees(math.atan2(nx, -ny)) if (nx or ny) else r.uniform(0, 180)
        nn = 2 if rr.random() < 0.55 else 1
        placed = 0
        for k in range(nn):
            ux, uy = cx - ny * 1.55 * k, cy + nx * 1.55 * k
            if ok(hard, ux, uy):
                yield "furniture/container_green" if rr.random() < 0.25 else "furniture/container", \
                    ux, uy, _z(ux, uy, _cls(sf, ux, uy)), ang + rr.uniform(-4, 4), 1.0
                placed += 1
        if placed:
            tx, ty = cx + 1.0, cy + 0.7                            # a bag left beside the container
            if ok(hard, tx, ty) and rr.random() < 0.5:
                yield "furniture/trashbag", tx, ty, _z(tx, ty, _cls(sf, tx, ty)), \
                    rr.uniform(0, 360), rr.uniform(0.8, 1.1)