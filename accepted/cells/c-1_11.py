"""Courtyards of the panel blocks north of the shopping street: worn desire lines
from every staircase door across the grass, clotheslines in the open courts, benches
and bins where people actually stand. All geometry on open ground, never in a lane."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- worn paths: a little above the yard patches (0.055), under the pavement (0.13)
PATH_DZ = 0.11
GRAVEL = ("#d8d4ca", "#cfc9bd")                      # pale gravel, only now and then
WORN = ("#c2a98c", "#b59d82", "#a9927a")             # trodden earth: desire lines are worn dirt
SOIL_T = ("#b9b4b0", "#ada7a2")                      # darker trodden patches
POST = "#6f7478"
WOODP = "#7d6a52"
WIRE = "#45484b"
CLOTH = ("#c9cdd0", "#b7c1c9", "#d1c8b9", "#a9b1b7", "#c3b5a5", "#9ea7ac", "#c7c1b3")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "bare": .05}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "cycleway", "path_unpaved", "playground", "pitch",
              "flowerbed", "yard", "grass", "wood", "bare", "industrial"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.06)


def _free(cell, sf):
    """Grass, yard and bare ground inside the cell, minus lanes and building aprons."""
    bx = cell_box(cell)
    near = bx.buffer(30)
    parts = [sf[k] for k in ("grass", "yard", "bare") if sf.get(k) is not None and not sf[k].is_empty]
    soft = unary_union(parts).intersection(bx) if parts else None
    if soft is None or soft.is_empty:
        return None
    lanes = unary_union([R.line(r).buffer(r["width"] / 2 + 0.7, cap_style=2)
                         for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                        or [Point(1e7, 1e7)])
    blds = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)] or [Point(1e7, 1e7)])
    return soft.difference(lanes).difference(blds.buffer(0.4))


def _doors(cell):
    """(x, y, outward normal, building id) of every mapped staircase entrance."""
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]
        n = len(ring)
        for e in (b.get("entrances") or []):
            i = e["edge"] % n
            p0, p1 = ring[i], ring[(i + 1) % n]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy) or 1.0
            x = p0[0] + dx / L * e["at"]
            y = p0[1] + dy / L * e["at"]
            out.append((x, y, dy / L, -dx / L, b["id"]))
    return out


def _stub(m, free, p0, nrm, length, width, r, lod):
    """One worn desire line: a slightly bent corridor from the door, kept on soft ground."""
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


def _line_spots(cell, free, n, sep, avoid=(), clear=1.2):
    """Open spots for clotheslines: on soft ground with room around, far apart."""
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
    """Two posts, two sagging wires and a bit of laundry, on open ground."""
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
    if r.random() < 0.85:                                   # laundry on the upper wire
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
    free = _free(cell, sf)
    for (x, y, nx, ny, bid) in _doors(cell):
        rr = rng((bid, round(x, 1), round(y, 1)), "door")
        if rr.random() < 0.12:                              # not every door gets a worn line
            continue
        _stub(m, free, (x, y), (nx, ny), rr.uniform(6, 17), rr.uniform(1.6, 2.3), rr, lod)
    if lod == 0:
        sf2 = surfaces(cell)
        pav = sf2.get("pavement")
        avoid = [pav.buffer(1.0)] if pav is not None and not pav.is_empty else []
        for (x, y) in _line_spots(cell, free, 3, 30, avoid):
            _clothesline(m, free, x, y, rng((round(x), round(y)), "line"))


def place(cell):
    sf = surfaces(cell)
    free = _free(cell, sf)
    r = rng(cell, "furn")
    doors = _doors(cell)
    taken = []

    def spot(x, y, nx, ny, dists):
        for d in dists:
            bx, by = x + nx * d, y + ny * d
            if free is not None and free.contains(Point(bx, by)):
                return bx, by
        return None

    # ---- benches outside the doors people use, a bin beside each
    for (x, y, nx, ny, bid) in doors:
        if len(taken) >= 4:
            break
        rr = rng((bid, round(x, 1), round(y, 1)), "bench")
        p = spot(x, y, nx, ny, (3.2, 4.6, 2.2))
        if p is None or any(math.dist(p, q) < 14 for q in taken):
            continue
        taken.append(p)
        bx, by = p
        rot = math.degrees(math.atan2(ny, nx)) + rr.uniform(-6, 6)
        name = "furniture/bench_iron" if rr.random() < 0.55 else "furniture/bench"
        yield name, bx, by, _z(bx, by, _cls(sf, bx, by)), rot, rr.uniform(0.92, 1.08)
        ox, oy = bx - ny * 1.15, by + nx * 1.15
        if free is not None and free.contains(Point(ox, oy)):
            yield "furniture/bin_steel", ox, oy, _z(ox, oy, _cls(sf, ox, oy)), rr.uniform(0, 360), 1.0

    # ---- one bench by the playground, facing it
    px, py = -1832.0, 741.0
    if free is not None and free.contains(Point(px, py)):
        yield "furniture/bench_iron", px, py, _z(px, py, _cls(sf, px, py)), r.uniform(-8, 8), 1.0
        yield "furniture/bin_steel", px + 1.2, py + 0.9, _z(px + 1.2, py + 0.9, _cls(sf, px + 1.2, py + 0.9)), 40.0, 1.0

    # ---- bike rack by the nearest door of block 607
    for (x, y, nx, ny, bid) in doors:
        if bid != "w167326074":
            continue
        p = spot(x, y, nx, ny, (3.5, 5.0))
        if p is not None:
            yield "furniture/bike_rack", p[0], p[1], _z(p[0], p[1], _cls(sf, p[0], p[1])), \
                math.degrees(math.atan2(nx, -ny)), 1.0
        break

    # ---- waste containers at the ends of the two longest blocks
    by_b = {}
    for d in doors:
        by_b.setdefault(d[4], []).append(d)
    for bid, ds in sorted(by_b.items(), key=lambda kv: -len(kv[1]))[:2]:
        rr = rng((bid, "cont"), "cont")
        x, y, nx, ny, _ = rr.choice(sorted(ds, key=lambda d: (d[0], d[1])))
        p = spot(x, y, nx, ny, (6.0, 4.5, 7.5))
        if p is None:
            continue
        cx, cy = p
        ang = math.degrees(math.atan2(nx, -ny))
        n = 2 if rr.random() < 0.6 else 1
        for k in range(n):
            ux, uy = cx - ny * 1.55 * k, cy + nx * 1.55 * k
            if free is not None and free.contains(Point(ux, uy)):
                yield "furniture/container_green" if rr.random() < 0.25 else "furniture/container", \
                    ux, uy, _z(ux, uy, _cls(sf, ux, uy)), ang + rr.uniform(-4, 4), 1.0