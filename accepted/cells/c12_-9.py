"""Hand-made details of c12_-9 - Sofia edge by the Ring Road (Околовръстен път).

The old Околовръстен hamlet lines one residential lane: every house gets its
street front fenced (low plaster wall or clipped hedge, varied per house, cut
back wherever it would stand in a lane or touch a building) and a gravel
door-yard between house and fence; the industrial sheds get a gravel
work yard towards the service road; the Maxxmart commercial lot gets a bollard
row, bins and parked cars. Standalone file: every helper below is copied here
on purpose.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, roads, kit
from ks import Wall

# village houses of the old Околовръстен (fenced hamlet), and the industrial sheds (yards)
VILLAGE = ["w479949840", "w479949858", "w479949834", "w479949852", "w479949847", "m2065516698", "m2061416721"]
YARDS = ["w431096013", "m2073016765"]
PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#d1c7b3", "#cabfae")
CAP = "#b3aea4"
CAR_NAMES = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "q7", "minivan", "vaz", "ducato"]


def _resample(P, step):
    src = [tuple(p) for p in P]
    out = [src[0]]
    for a, b in zip(src[:-1], src[1:]):
        n = max(1, int(math.ceil(math.dist(a, b) / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _cell_roads(cell):
    out = []
    for r in D.roads:
        if r.get("cell") != cell: continue
        k = r.get("highway") or r.get("kind") or ""
        if k in ("path", "footway", "steps", "pedestrian", "cycleway"): continue
        if r.get("tunnel") or r.get("bridge"): continue
        out.append(r)
    return out


def _buildings_hs(cell):
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    g = []
    for b in D.buildings:
        try: p = b.poly()
        except Exception: p = Polygon(b["ring"])
        if p.intersects(bx): g.append(p)
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def _road_union():
    """Every road of the region, widened - for keeping gravel and fences clear."""
    g = []
    for r in D.roads:
        try: g.append(roads.line(r).buffer((r.get("width") or 4) / 2 + .4, cap_style=2))
        except Exception: pass
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def _free(pt, pav_in, hs_in):
    """A spot for a point object: no car may stand there and it is not in a building."""
    if roads.in_lane(pt[0], pt[1], .3): return False
    if pav_in is not None and pav_in.contains(Point(pt)): return False
    if hs_in.contains(Point(pt)): return False
    return True


def _fence_free(pt, pav_in, hs_out):
    """A spot for a fence centre line. Hedges and leaf cards reach about half a
    metre sideways, so the line itself stays a margin clear of every building."""
    if roads.in_lane(pt[0], pt[1], .6): return False
    if pav_in is not None and pav_in.contains(Point(pt)): return False
    if hs_out.contains(Point(pt)): return False
    return True


def _wall_run(m, P, h, color, lod):
    """One plaster garden wall along a polyline, following the terrain."""
    P = _resample(P, 2.2)
    z = ground([p[0] for p in P], [p[1] for p in P])
    for a, b, za, zb in zip(P[:-1], P[1:], z[:-1], z[1:]):
        z0, z1 = min(za, zb) - .06, max(za, zb) + h
        w = Wall(a, b, z0, z1)
        m.wall("plaster", w, color=color)
        if lod == 0:
            vt = (max(za, zb) + h) - z0 - .07
            m.panel("concrete", w, 0, vt, w.L, .07, .035, CAP)


def _emit(m, run, kind, h, col, lod, r):
    """Draw one free run of fence, wall or hedge."""
    if len(run) < 2 or math.dist(run[0], run[-1]) < 1.0: return
    if kind == "wall":
        _wall_run(m, run, h, col, lod)
    else:
        P = _resample(run, 2.5)                                    # keep the hedge light
        kit.hedge(m, [list(p) for p in P], ground([p[0] for p in P], [p[1] for p in P]), h, lod, r)


STREET = "w237357722"   # the residential lane that runs through the old hamlet


def _front_edge(b, L):
    ring = b["ring"]; n = len(ring); best = None
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d = L.distance(Point(mid))
        if best is None or d < best[0]: best = (d, p, q, mid)
    return best


def _plots(m, cell, pav_in, hs_out, roadG, lod):
    """The old Околовръстен hamlet stands along one residential lane: every house
    gets its street front fenced (low plaster wall or clipped hedge, gate gap in
    the middle) and a gravel door-yard between house and fence."""
    road = next((r for r in D.roads if r.get("id") == STREET), None)
    if road is None: return
    L = roads.line(road)
    halfw = (road.get("width") or 6.0) / 2
    for bid in VILLAGE:
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        d, p, q, mid = _front_edge(b, L)
        if d < halfw + 1.0 or d > 30: continue
        np_ = L.interpolate(L.project(Point(mid)))
        vx, vy = np_.x - mid[0], np_.y - mid[1]
        vl = math.hypot(vx, vy) or 1e-9
        vx, vy = vx / vl, vy / vl
        line = None
        for s in [halfw + .9 + k * .5 for k in range(9)]:
            if s > d - 1.0: break
            P = [(p[0] + vx * s, p[1] + vy * s), (q[0] + vx * s, q[1] + vy * s)]
            if all(_fence_free(t, pav_in, hs_out) for t in _resample(P, .8)): line = (P, s); break
        if line is None: continue
        (P, s) = line
        r = rng(bid, "plot")
        kind = r.choice(["wall", "wall", "hedge"])
        h = r.uniform(1.05, 1.45) if kind == "wall" else r.uniform(1.0, 1.2)
        col = r.choice(PLASTER)
        Lf = math.dist(P[0], P[1])
        t = Lf / 2; gate = min(1.2, Lf / 4)
        segs = [(P[0], (P[0][0] + (P[1][0] - P[0][0]) * (t - gate) / Lf, P[0][1] + (P[1][1] - P[0][1]) * (t - gate) / Lf)),
                ((P[0][0] + (P[1][0] - P[0][0]) * (t + gate) / Lf, P[0][1] + (P[1][1] - P[0][1]) * (t + gate) / Lf), P[1])]
        for a, b2 in segs:
            if math.dist(a, b2) < .8: continue
            _emit(m, [a, b2], kind, h, col, lod, r)
        # gravel door-yard between the house front and the fence line
        pad = Polygon([p, q, (q[0] + vx * (s - .1), q[1] + vy * (s - .1)), (p[0] + vx * (s - .1), p[1] + vy * (s - .1))])
        pad = pad.difference(Polygon(b["ring"]).buffer(.3)).difference(roadG)
        if not pad.is_empty and pad.area > 8: m.drape("gravel", pad, .04, 3.0, "#b6b1a7")


def _yard(m, b, roads_, cell, roadG, lod):
    """Gravel work yard in front of an industrial shed, towards the nearest street."""
    bx = D.cells[cell]["bounds"]
    ring = b["ring"]
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    best = None
    for r in roads_:
        L = roads.line(r)
        d = L.distance(Point(cx, cy))
        if best is None or d < best[0]: best = (d, r)
    if best is None: return
    d, r = best
    L = roads.line(r)
    np_ = L.interpolate(L.project(Point(cx, cy)))
    vx, vy = np_.x - cx, np_.y - cy
    vl = math.hypot(vx, vy) or 1e-9
    vx, vy = vx / vl, vy / vl
    pad = SBox(min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2)
    toward = SBox(min(xs) - 2 + (vx * 9 if vx > 0 else 0), min(ys) - 2 + (vy * 9 if vy > 0 else 0),
                  max(xs) + 2 + (vx * 9 if vx < 0 else 0), max(ys) + 2 + (vy * 9 if vy < 0 else 0))
    pad = pad.union(toward).intersection(SBox(bx[0], bx[1], bx[2], bx[3]))
    pad = pad.difference(roadG)
    if pad.is_empty or pad.area < 20: return
    m.drape("gravel", pad, .04, 4.0, "#b9b4aa")


def build(cell, m, lod):
    pav = surfaces(cell).get("pavement")
    pav_in = pav.buffer(.35) if pav is not None else None
    hs_out = _buildings_hs(cell).buffer(.5)
    roadG = _road_union()
    _plots(m, cell, pav_in, hs_out, roadG, lod)
    rs = _cell_roads(cell)
    for bid in YARDS:
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        _yard(m, b, rs, cell, roadG, lod)


# ---------------------------------------------------------------- props
def _cars(cell):
    """Parked cars in the Maxxmart commercial lot: rows across the long axis."""
    lot = None
    for a in D.areas:
        if a.get("cell") != cell: continue
        if not str(a.get("kind", "")).startswith("landuse=commercial"): continue
        if a.get("ring") and (lot is None or (a.get("tags") or {}).get("name")): lot = a
    if lot is None: return
    poly = Polygon(lot["ring"])
    pav = surfaces(cell).get("pavement")
    pav_in = pav.buffer(.35) if pav is not None else None
    hs_in = _buildings_hs(cell).buffer(-.1)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    mr = list(poly.minimum_rotated_rectangle.exterior.coords)[:4]
    e = [(mr[i + 1][0] - mr[i][0], mr[i + 1][1] - mr[i][1]) for i in range(2)]
    l0, l1 = math.hypot(*e[0]), math.hypot(*e[1])
    U, V = (e[0], e[1]) if l0 >= l1 else (e[1], e[0])
    ul = math.hypot(*U); vl = math.hypot(*V)
    U = (U[0] / ul, U[1] / ul); V = (V[0] / vl, V[1] / vl)
    c = (sum(p[0] for p in mr[:4]) / 4, sum(p[1] for p in mr[:4]) / 4)
    inner = poly.buffer(-1.2)
    ang = math.degrees(math.atan2(U[1], U[0]))
    out = []; seen = []
    v = -vl / 2 + 2.6
    while v < vl / 2 - 2.0:
        u = -ul / 2 + 1.6
        while u < ul / 2 - 1.4:
            x, y = c[0] + U[0] * u + V[0] * v, c[1] + U[1] * u + V[1] * v
            u += 2.7
            pt = Point(x, y)
            if not inner.contains(pt): continue
            if not _free((x, y), pav_in, hs_in): continue
            if any(math.dist((x, y), t) < 1.6 for t in trees): continue
            if any(math.dist((x, y), s) < 2.7 for s in seen): continue
            r = rng(round(x, 1), round(y, 1), "bay")
            seen.append((x, y))
            out.append(("vehicles/" + r.choice(CAR_NAMES), x, y, ground(x, y), ang + (180 if len(seen) % 2 else 0), 1.0))
        v += 5.4
    return out[:30]


def _front(cell):
    """Bollard row along the shop front and a couple of bins at the entrance."""
    b = D.by_id.get("w431096054")
    if b is None: return
    pav = surfaces(cell).get("pavement")
    pav_in = pav.buffer(.35) if pav is not None else None
    hs_in = _buildings_hs(cell).buffer(-.1)
    ring = b["ring"]; n = len(ring)
    lot = None
    for a in D.areas:
        if a.get("cell") == cell and str(a.get("kind", "")).startswith("landuse=commercial") and a.get("ring"):
            lot = Polygon(a["ring"]); break
    out = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if L < 12: continue
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if lot is not None and lot.contains(Point(mid)):
            vx, vy = q[0] - p[0], q[1] - p[1]
            vl = math.hypot(vx, vy) or 1e-9
            nx, ny = -vy / vl, vx / vl                      # outward (ring ccw)
            if lot.contains(Point(mid[0] + nx * 3, mid[1] + ny * 3)): nx, ny = -nx, -ny
            k = 1.2
            while k < L - 1.0:
                x, y = p[0] + vx / vl * k + nx * .9, p[1] + vy / vl * k + ny * .9
                if _free((x, y), pav_in, hs_in):
                    out.append(("furniture/bollard", x, y, ground(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
                k += 2.6
    for e in (b.get("entrances") or [])[:1]:
        ed = b["edges"][e["edge"]]; p, q = ring[ed["i"]], ring[(ed["i"] + 1) % n]
        t = e.get("at") or math.dist(p, q) / 2
        vl = math.dist(p, q) or 1e-9
        x, y = p[0] + (q[0] - p[0]) * t / vl, p[1] + (q[1] - p[1]) * t / vl
        nx, ny = -(q[1] - p[1]) / vl, (q[0] - p[0]) / vl
        x, y = x + nx * 1.6, y + ny * 1.6
        if _free((x, y), pav_in, hs_in):
            out.append(("furniture/bin_steel", x, y, ground(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    return out


def place(cell):
    yield from _cars(cell) or []
    yield from _front(cell) or []