"""c-14_-6, Kiliite north-east: the villa quarter. Scattered 1-2 storey houses with deep
gardens, two garage rows, winding narrow streets. The generic modules leave the plots bare:
this file adds what a resident's eye expects - worn paths from the pavement to each front
door, concrete aprons in front of the garages, clothes lines, low wire garden fences with
a gap at the path, soil flowerbeds with dry-coloured clumps, a bench or two under the
street trees, waste containers by the garages. Nothing in the traffic lanes, nothing inside
the buildings; every height from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as sbox
from ks import D, ground, rng, surfaces

PATH_W = 1.15          # worn path width
FENCE_OFF = 2.4        # garden fence set-back from the facade
FENCE_H = 1.05
LINE_H = 2.0           # clothes line height
FLOWERS = ["#a8524a", "#b98f3e", "#7d5a70", "#b56a7a", "#8a6a4a"]
CLOTH = ["#c8c2b4", "#8b95a0", "#a8705a", "#6d7a6a"]


def _roads(cell):
    bx = sbox(*D.cells[cell]["bounds"]).buffer(60)
    out = []
    for rd in D.roads:
        if rd.get("kind") in ("residential", "service", "living_street", "unclassified"):
            l = shapely.LineString(rd["pts"])
            if l.intersects(bx):
                out.append((l, (rd.get("width") or 6) / 2.0))
    return out


def _front(b, roads):
    """The facade edge nearest a road: (edge index, p, q, unit tangent, unit normal towards the road)."""
    R = b["ring"]
    best = None
    for i in range(len(R)):
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
        seg = LineString([tuple(p), tuple(q)])
        for l, hw in roads:
            d = l.distance(seg)
            if best is None or d < best[0]:
                best = (d, i, p, q, l)
    if best is None:
        return None
    d, i, p, q, line = best
    L = math.hypot(*(q - p)) or 1e-9
    t = (q - p) / L
    n = np.array([t[1], -t[0]])
    c = (p + q) / 2
    if line.distance(Point(*(c + n))) > line.distance(Point(*(c - n))):
        n = -n
    return i, p, q, t, n, line


def _door(b, front):
    """Door point on the front facade (entrance record if there is one, else middle)."""
    i, p, q, t, n, line = front
    L = math.hypot(*(q - p))
    at = L / 2
    for e in b.get("entrances") or []:
        if e.get("edge") == i:
            at = min(max(e.get("at", L / 2), .6), L - .6)
    return p + t * at


def build(cell, m, lod):
    sf = surfaces(cell)
    roads = _roads(cell)
    bx = sbox(*D.cells[cell]["bounds"]).buffer(30)
    parts = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)]
    hs = shapely.union_all(parts) if parts else None
    bs = D.in_cell("buildings", cell)
    for b in bs:
        r = rng(b["id"], "cell")
        kind = (b.get("kind") or "").lower()
        front = _front(b, roads)
        if front is None:
            continue
        i, p, q, t, n, line = front
        door = _door(b, front)
        if kind in ("garage", "garages"):
            _garage_apron(m, cell, p, q, n, sf, r, hs)
            continue
        _path(m, cell, b, r, door, line, sf, lod, hs)
        if lod == 0:
            _clothes(m, cell, r, door, n, t, roads, sf, hs)
            _fence(m, cell, r, door, n, t, line, sf, hs, roads)
            _bed(m, cell, r, door, n, t, sf, hs, roads)
            _lawn(m, cell, r, door, line, n, sf, hs, roads)


def _garage_apron(m, cell, p, q, n, sf, r, hs):
    poly = Polygon([tuple(p), tuple(q), tuple(q + n * 4.2), tuple(p + n * 4.2)])
    for cls in ("carriageway", "pavement"):
        g = sf.get(cls)
        if g is not None:
            poly = poly.difference(g)
    if hs is not None:
        poly = poly.difference(hs)
    poly = poly.intersection(sbox(*D.cells[cell]["bounds"]).buffer(2.0))
    if poly.is_empty or poly.area < 4:
        return
    m.drape("gravel", poly, .09, 2)


def _inb(pt, cell):
    """False if pt lies outside the cell bounds + 2 m (the checker's hard limit)."""
    bx = D.cells[cell]["bounds"]
    return bx[0] - 2 <= pt[0] <= bx[2] + 2 and bx[1] - 2 <= pt[1] <= bx[3] + 2


def _bad(pt, hs, roads, sf, pad=1.2):
    """True if pt is in a building, a traffic lane or on the carriageway."""
    if hs is not None and hs.contains(Point(*pt)):
        return True
    for l, hw in roads:
        if l.distance(Point(*pt)) < hw - .1:
            return True
    C = sf.get("carriageway")
    if C is not None and C.contains(Point(*pt)):
        return True
    return False


def _path(m, cell, b, r, door, line, sf, lod, hs):
    proj = line.interpolate(line.project(Point(*door)))
    dv = np.asarray([proj.x, proj.y]) - door
    ln = np.hypot(*dv)
    if ln < 1:
        return
    dv /= ln
    cap = min(ln - .5, 12.0)          # worn paths are short stubs, not full driveways
    P, C = sf.get("pavement"), sf.get("carriageway")
    tt = 2.0
    while tt < cap:
        pt = door + dv * tt
        if (P is not None and P.contains(Point(*pt))) or (C is not None and C.contains(Point(*pt))):
            break
        tt += .5
    else:
        # no kerb found: deep plot behind the street - leave only a short stub
        tt = min(cap, 5.0) if ln > 15 else cap
    if tt < 1.8:
        return
    end = door + dv * tt
    mat = "paving" if r.random() < .55 else "gravel"
    bx2 = sbox(*D.cells[cell]["bounds"]).buffer(2.0)
    while tt > 1.8:
        strip = LineString([tuple(door), tuple(end)]).buffer(PATH_W / 2, cap_style=2)
        if (hs is None or strip.intersection(hs).is_empty) and strip.intersects(bx2):
            strip = strip.intersection(bx2)
            if not strip.is_empty and strip.area >= .5:
                break
        tt -= .75
        end = door + dv * tt
    else:
        return
    m.drape(mat, strip, .09, 2 if lod == 0 else 4)
    if lod == 0:                                    # small apron at the door itself
        apr = LineString([tuple(door - dv * .3), tuple(door + dv * 1.2)]).buffer(.8, cap_style=2).intersection(bx2)
        if not apr.is_empty:
            m.drape(mat, apr, .10, 2)


def _clothes(m, cell, r, door, n, t, roads, sf, hs):
    if r.random() >= .30:
        return
    pos = door + n * (3.0 + r.random() * 2.0)
    a, bb = pos - t * 1.7, pos + t * 1.7
    if not (_inb(a, cell) and _inb(bb, cell) and _inb(pos, cell)):
        return
    if _bad(a, hs, roads, sf) or _bad(bb, hs, roads, sf) or _bad(pos, hs, roads, sf):
        return
    P = sf.get("pavement")
    if (P is not None and P.contains(Point(*pos))) or (P is not None and P.contains(Point(*a))) or (P is not None and P.contains(Point(*bb))):
        return
    za, zb = ground(*a), ground(*bb)
    m.box("metal", (a[0], a[1], za + 1.05), (.06, .06, 2.1), 0, "#6d7073")
    m.box("metal", (bb[0], bb[1], zb + 1.05), (.06, .06, 2.1), 0, "#6d7073")
    m.tube("rail", [(a[0], a[1], za + LINE_H), (bb[0], bb[1], zb + LINE_H)], .012, 4, "#9a9c96")
    for k in range(r.randint(2, 4)):
        u = .15 + .7 * (k + .5) / 4
        cx, cy = a + (bb - a) * u
        cz = za + (zb - za) * u + LINE_H - .05
        w, h = .45 + r.random() * .3, .6 + r.random() * .3
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - w / 2, cy, cz), (cx + w / 2, cy, cz), (cx + w / 2, cy, cz - h), (cx - w / 2, cy, cz - h), col)
        m.quad("fabric", (cx + w / 2, cy, cz - h), (cx - w / 2, cy, cz - h), (cx - w / 2, cy, cz), (cx + w / 2, cy, cz), col)


def _fence(m, cell, r, door, n, t, line, sf, hs, roads):
    d = line.distance(Point(*door))
    if d < 9 or r.random() >= .5:
        return
    base = door + n * FENCE_OFF
    hl = 5.0
    segs = [(base - t * hl, base - t * .8), (base + t * .8, base + t * hl)]
    for a, bb in segs:
        ln = np.hypot(*(bb - a))
        npost = max(2, int(ln / 2.4) + 1)
        pts = []
        ok = True
        for k in range(npost):
            u = k / (npost - 1)
            pt = a + (bb - a) * u
            if not _inb(pt, cell) or _bad(pt, hs, roads, sf):
                ok = False
                break
            z = ground(*pt)
            m.box("metal", (pt[0], pt[1], z + FENCE_H / 2 - .05), (.06, .06, FENCE_H + .1), 0, "#5f6365")
            pts.append((pt[0], pt[1], z))
        if not ok:
            continue
        for h in (.4, .75, FENCE_H):
            m.tube("rail", [(x, y, z + h) for x, y, z in pts], .012, 3, "#8a8f8c")


def _bed(m, cell, r, door, n, t, sf, hs, roads):
    if r.random() >= .45:
        return
    side = 1 if r.random() < .5 else -1
    c = door + n * 1.9 + t * side * 2.3
    if sf.get("pavement") is not None and sf["pavement"].contains(Point(*c)):
        return
    a = c - t * 1.3 - n * .65
    b = c + t * 1.3 - n * .65
    cc = c + t * 1.3 + n * .65
    dd = c - t * 1.3 + n * .65
    if any((not _inb(pt, cell)) or _bad(pt, hs, roads, sf) for pt in (c, a, b, cc, dd)):
        return
    poly = Polygon([tuple(a), tuple(b), tuple(cc), tuple(dd)])
    for cls in ("carriageway",):
        g = sf.get(cls)
        if g is not None:
            poly = poly.difference(g)
    m.drape("soil", poly, .09, 2)
    for k in range(8):
        u, v = r.random(), r.random()
        cx, cy = a + (b - a) * u + (dd - a) * v
        z = ground(cx, cy) + .08
        h = r.uniform(.25, .42)
        col = r.choice(FLOWERS)
        w = r.uniform(.4, .7)
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot), math.sin(rot)
            dx, dy = ca * w / 2, sa * w / 2
            m.quad("plastic", (cx - dx, cy - dy, z), (cx + dx, cy + dy, z), (cx + dx, cy + dy, z + h), (cx - dx, cy - dy, z + h), col)
            m.quad("plastic", (cx + dx, cy + dy, z), (cx - dx, cy - dy, z), (cx - dx, cy - dy, z + h), (cx + dx, cy + dy, z + h), col)


def _lawn(m, cell, r, door, line, n, sf, hs, roads):
    """Bare soil / gravel patches in the front garden: lawn alone reads too uniform from the street."""
    if r.random() >= .65:
        return
    pr = line.project(Point(*door))
    p0, p1 = line.interpolate(max(0.0, pr - 1.0)), line.interpolate(min(line.length, pr + 1.0))
    rt = np.asarray([p1.x - p0.x, p1.y - p0.y])
    ln = np.hypot(*rt)
    if ln < .5:
        return
    rt /= ln
    d0 = line.distance(Point(*door))
    P, C = sf.get("pavement"), sf.get("carriageway")
    base = line.interpolate(pr)
    off_min = None
    off = 1.0
    while off < d0 - 2.0:                                  # first off that is clear of road and pavement
        pt = np.asarray([base.x, base.y]) - n * off
        if (C is None or not C.contains(Point(*pt))) and (P is None or not P.contains(Point(*pt))):
            off_min = off
            break
        off += .5
    if off_min is None:
        return
    span = min(max(d0 - off_min - 3.0, 1.5), 10.0)         # keep patches between kerb and mid-garden
    for k in range(r.randint(2, 4)):
        off = off_min + .2 + r.random() * span
        lp = line.interpolate(min(line.length, max(0.0, pr + (r.random() * 2 - 1) * 12)))
        c = np.asarray([lp.x, lp.y]) - n * off            # n points at the road, garden lies behind it
        w, h = 3.5 + r.random() * 3.0, 2.2 + r.random() * 1.6
        a = c - rt * (w / 2) - n * (h / 2)
        b = c + rt * (w / 2) - n * (h / 2)
        cc = c + rt * (w / 2) + n * (h / 2)
        dd = c - rt * (w / 2) + n * (h / 2)
        if any((not _inb(pt, cell)) or _bad(pt, hs, roads, sf) for pt in (c, a, b, cc, dd)):
            continue
        poly = Polygon([tuple(a), tuple(b), tuple(cc), tuple(dd)])
        P = sf.get("pavement")
        if P is not None:
            poly = poly.difference(P)
        if poly.is_empty or poly.area < 2:
            continue
        m.drape(r.choice(("soil", "soil", "gravel")), poly, .09, 2)


def place(cell):
    sf = surfaces(cell)
    roads = _roads(cell)
    bx = sbox(*D.cells[cell]["bounds"]).buffer(30)
    hs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)]
    hs = shapely.union_all(hs) if hs else None
    bs = [b for b in D.in_cell("buildings", cell) if (b.get("kind") or "").lower() not in ("garage", "garages")]
    # a bench or two under the street trees, on the pavement side
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    n_bench = 0
    for p in trees:
        if n_bench >= 8:
            break
        pt = Point(p["x"], p["y"])
        best = min(roads, key=lambda rl: rl[0].distance(pt)) if roads else None
        if best is None:
            continue
        l, hw = best
        d = l.distance(pt)
        if not (3.2 < d < 7.0):
            continue
        proj = l.interpolate(l.project(pt))
        dv = np.asarray((np.array([proj.x, proj.y]) - np.array([p["x"], p["y"]])), float)
        ln = np.hypot(*dv) or 1
        dv /= ln
        spot = np.array([p["x"], p["y"]]) - dv * 1.6      # between tree and road
        if _bad(spot, hs, roads, sf):
            continue
        if sf.get("pavement") is not None and sf["pavement"].contains(Point(*spot)):
            continue
        z = ground(*spot) + (.13 if sf.get("pavement") is not None and sf["pavement"].contains(Point(*spot)) else .06)
        rot = math.degrees(math.atan2(dv[1], dv[0])) + 90
        yield "furniture/bench_iron", spot[0], spot[1], z, rot, 1.0
        n_bench += 1
    # waste containers at the two garage rows
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "").lower() not in ("garage", "garages"):
            continue
        front = _front(b, roads)
        if front is None:
            continue
        i, p, q, t, n, line = front
        c = (p + q) / 2 + t * 3 + n * 5.0
        if line.distance(Point(*c)) < 3.4:
            continue
        if hs is not None and hs.contains(Point(*c)):
            continue
        if sf.get("carriageway") is not None and sf["carriageway"].contains(Point(*c)):
            continue
        yield "furniture/container", c[0], c[1], ground(*c) + .06, math.degrees(math.atan2(n[1], n[0])), 1.0
    # one old car parked in the front yard of some houses, parallel to the facade
    OLDCAR = ["vehicles/vaz", "vehicles/hatch", "vehicles/punto", "vehicles/logan", "vehicles/wagon"]
    for b in bs:
        r = rng(b["id"], "car")
        if r.random() >= .45:
            continue
        front = _front(b, roads)
        if front is None:
            continue
        i, p, q, t, n, line = front
        door = _door(b, front)
        side = 1 if r.random() < .5 else -1
        c = door + n * (3.0 + r.random() * 2.5) + t * side * (2.5 + r.random() * 3)
        if not _inb(c, cell) or _bad(c, hs, roads, sf):
            continue
        P = sf.get("pavement")
        if P is not None and P.contains(Point(*c)):
            continue
        rot = math.degrees(math.atan2(t[1], t[0])) + (r.random() * 16 - 8)
        yield r.choice(OLDCAR), c[0], c[1], ground(*c), rot, 1.0
    # a few garden shrubs and one fruit tree per house, out of the way
    for b in bs:
        r = rng(b["id"], "place")
        front = _front(b, roads)
        if front is None:
            continue
        i, p, q, t, n, line = front
        door = _door(b, front)
        for k in range(2):
            if r.random() < .5:
                continue
            side = 1 if r.random() < .5 else -1
            pt = door + n * (2.5 + r.random() * 4) + t * side * (2 + r.random() * 3)
            if any(l.distance(Point(*pt)) < hw + 1.2 for l, hw in roads):
                continue
            if hs is not None and hs.contains(Point(*pt)):
                continue
            if sf.get("carriageway") is not None and sf["carriageway"].contains(Point(*pt)):
                continue
            if sf.get("pavement") is not None and sf["pavement"].contains(Point(*pt)):
                continue
            z = ground(*pt) + .06
            if r.random() < .12:
                yield "trees/fruit", pt[0], pt[1], z, r.random() * 360, .9 + r.random() * .3
            else:
                yield "trees/shrub", pt[0], pt[1], z, r.random() * 360, .8 + r.random() * .6