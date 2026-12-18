"""Hand-made details of c13_-9 - the village side of the old Околовръстен път.

Front gardens for the one- and two-storey houses along the village street (low
plaster walls or clipped hedges, gate gap, paved apron), paved forecourts in
front of the kiosk and the brick shop, and a few street props (bench, bins,
bollards) that the point data does not carry.
Standalone file: every helper below is copied here on purpose.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, roads, kit
from ks import Wall

VILLAGE = ["w1233291824", "m2098416621", "m2096116650", "w1285888171", "m2090316658", "w1285888170",
           "m2092916664", "w1285888169", "w1285888168", "w431096039", "w431096038",
           "w431095995", "w431096051", "w431096048", "m2084316701"]
SHOPS = ["w431096024", "w431096028"]
PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#d1c7b3", "#cabfae")
CAP = "#b3aea4"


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


def _free(pt, pav, hs, m=.35):
    if roads.in_lane(pt[0], pt[1], m): return False
    if pav is not None and pav.buffer(m).contains(Point(pt)): return False
    if hs.buffer(-.1).contains(Point(pt)): return False
    return True


def _run_free(P, pav, hs, m=.35):
    return all(_free(q, pav, hs, m) for q in _resample(P, 2.0))


def _wall_run(m, P, h, color, lod):
    P = _resample(P, 2.2)
    z = ground([p[0] for p in P], [p[1] for p in P])
    for a, b, za, zb in zip(P[:-1], P[1:], z[:-1], z[1:]):
        z0, z1 = min(za, zb) - .06, max(za, zb) + h
        w = Wall(a, b, z0, z1)
        m.wall("plaster", w, color=color)
        if lod == 0:
            vt = (max(za, zb) + h) - z0 - .07
            m.panel("concrete", w, 0, vt, w.L, .07, .035, CAP)


def _nearest(b, rs):
    cx = sum(p[0] for p in b["ring"]) / len(b["ring"]); cy = sum(p[1] for p in b["ring"]) / len(b["ring"])
    best = None
    for r in rs:
        d = roads.line(r).distance(Point(cx, cy))
        if best is None or d < best[0]: best = (d, r)
    return best


def _front_edge(b, L):
    ring = b["ring"]; n = len(ring); best = None
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d = L.distance(Point(mid))
        if best is None or d < best[0]: best = (d, p, q, mid)
    return best


def _garden(m, b, road, pav, hs, lod):
    L = roads.line(road); halfw = (road.get("width") or 6.0) / 2
    d, p, q, mid = _front_edge(b, L)
    if d < halfw + 1.2 or d > 28: return
    np_ = L.interpolate(L.project(Point(mid)))
    vx, vy = np_.x - mid[0], np_.y - mid[1]
    vl = math.hypot(vx, vy) or 1e-9
    vx, vy = vx / vl, vy / vl
    line = None
    for s in [halfw + .9 + k * .5 for k in range(9)]:
        if s > d - 1.2: break
        P = [(p[0] + vx * s, p[1] + vy * s), (q[0] + vx * s, q[1] + vy * s)]
        if _run_free(P, pav, hs): line = (P, s); break
    if line is None: return
    (P, s) = line
    r = rng(b["id"], "garden")
    kind = r.choice(["wall", "wall", "hedge"])
    h = r.uniform(1.05, 1.45) if kind == "wall" else r.uniform(1.0, 1.2)
    col = r.choice(PLASTER)
    Lf = math.dist(P[0], P[1])
    t = Lf / 2
    gate = min(1.2, Lf / 4)
    segs = [(P[0], (P[0][0] + (P[1][0] - P[0][0]) * (t - gate) / Lf, P[0][1] + (P[1][1] - P[0][1]) * (t - gate) / Lf)),
            ((P[0][0] + (P[1][0] - P[0][0]) * (t + gate) / Lf, P[0][1] + (P[1][1] - P[0][1]) * (t + gate) / Lf), P[1])]
    for a, bq in segs:
        if math.dist(a, bq) < .8: continue
        if kind == "wall": _wall_run(m, [a, bq], h, col, lod)
        else: kit.hedge(m, [list(a), list(bq)], ground([a[0], bq[0]], [a[1], bq[1]]), h, lod, r)
    for e, e2 in ((P[0], p), (P[1], q)):
        if math.dist(e, e2) < 1.6: continue
        if not _run_free([e, e2], pav, hs): continue
        if kind == "wall": _wall_run(m, [e, e2], h, col, lod)
        else: kit.hedge(m, [list(e), list(e2)], ground([e[0], e2[0]], [e[1], e2[1]]), h, lod, r)
    apr = Polygon([p, q, (q[0] + vx * (s + .5), q[1] + vy * (s + .5)), (p[0] + vx * (s + .5), p[1] + vy * (s + .5))])
    m.drape("paving_slab", apr, .13, 3.0, "#c9c4b8")


def _apron(m, b, road, pav, hs, lod):
    """Paved forecourt in front of a shop, between wall and street."""
    L = roads.line(road); halfw = (road.get("width") or 6.0) / 2
    d, p, q, mid = _front_edge(b, L)
    if d < halfw + .4 or d > 20: return
    np_ = L.interpolate(L.project(Point(mid)))
    vx, vy = np_.x - mid[0], np_.y - mid[1]
    vl = math.hypot(vx, vy) or 1e-9
    vx, vy = vx / vl, vy / vl
    s = min(d - halfw - .3, 2.6)
    if s < .8: return
    apr = Polygon([p, q, (q[0] + vx * s, q[1] + vy * s), (p[0] + vx * s, p[1] + vy * s)])
    m.drape("paving_slab", apr, .13, 3.0, "#c9c4b8")


def build(cell, m, lod):
    pav = surfaces(cell).get("pavement")
    hs = _buildings_hs(cell)
    rs = _cell_roads(cell)
    for bid in VILLAGE:
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        nb = _nearest(b, rs)
        if nb is None: continue
        _garden(m, b, nb[1], pav, hs, lod)
    for bid in SHOPS:
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        nb = _nearest(b, rs)
        if nb is None: continue
        _apron(m, b, nb[1], pav, hs, lod)


# ---------------------------------------------------------------- props
def _place_props(cell):
    pav = surfaces(cell).get("pavement"); hs = _buildings_hs(cell)
    rs = _cell_roads(cell)
    out = []
    kiosk = D.by_id.get("w431096024")
    if kiosk is not None:
        nb = _nearest(kiosk, rs)
        if nb:
            L = roads.line(nb[1])
            d, p, q, mid = _front_edge(kiosk, L)
            np_ = L.interpolate(L.project(Point(mid)))
            vx, vy = np_.x - mid[0], np_.y - mid[1]
            vl = math.hypot(vx, vy) or 1e-9
            x, y = mid[0] + vx / vl * min(d - 2.2, 1.8), mid[1] + vy / vl * min(d - 2.2, 1.8)
            if _free((x, y), pav, hs, .3):
                out.append(("furniture/bench_iron", x, y, ground(x, y), math.degrees(math.atan2(vy, vx)) + 180, 1.0))
    shop = D.by_id.get("w431096028")
    if shop is not None:
        nb = _nearest(shop, rs)
        if nb:
            L = roads.line(nb[1])
            d, p, q, mid = _front_edge(shop, L)
            np_ = L.interpolate(L.project(Point(mid)))
            vx, vy = np_.x - mid[0], np_.y - mid[1]
            vl = math.hypot(vx, vy) or 1e-9
            nx, ny = -vy / vl, vx / vl
            Lf = math.dist(p, q)
            for k in range(3):
                t = (k + .5) / 3 * Lf
                x, y = p[0] + (q[0] - p[0]) * t / Lf + nx * 1.0, p[1] + (q[1] - p[1]) * t / Lf + ny * 1.0
                if _free((x, y), pav, hs, .3):
                    out.append(("furniture/bollard", x, y, ground(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
            x, y = p[0] + (q[0] - p[0]) * .8 / Lf + nx * 1.4, p[1] + (q[1] - p[1]) * .8 / Lf + ny * 1.4
            if _free((x, y), pav, hs, .3):
                out.append(("furniture/bin_steel", x, y, ground(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    return out


def place(cell):
    yield from _place_props(cell)
