"""c53_01: the 69. СУ schoolyard, the бл. 41-44 panel rows, бл. 139 and the
market shops along Иван Арабаджията.

Hand-made details: concrete walkways along the panel facades with stubs to the
stair doors, a paved school plaza with flag pole, a small playground set at the
mapped playground point, tables and crates by the shops, benches and bins.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m)
WALK_W = 1.8
WALK_DZ = .12
PATH_W = 2.2
PATH_DZ = .09
POLE_H = 9.0
FLAG = (1.7, 1.0)
_DZ = {"pavement": .13, "path_paved": .13, "carriageway": 0.0, "parking": 0.0,
       "grass": .06, "wood": .06, "yard": .06, "pitch": .04, "playground": .06}


def _sf(cell): return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("pavement", "path_paved", "carriageway", "parking", "building", "pitch", "playground", "wood", "grass", "yard"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)


def _obstacles(cell):
    bx = cell_box(cell).buffer(30)
    return unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)])


def _free(hs, x, y, margin=.4):
    return not R.in_lane(x, y, margin) and not hs.contains(Point(x, y))


def _edge_frame(b, i):
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (dy, -dx), L, (dx, dy), p


def dbl(m, mat, A, B, C, Dq, color=None):
    m.tri(mat, [A, B, C, A, C, Dq, C, B, A, Dq, C, A], None, color)


def build(cell, m, lod):
    if lod: return
    sf = _sf(cell)
    bx = cell_box(cell)
    driv = unary_union([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                        for r in D.in_cell("roads", cell) if r["kind"] in ("residential", "service") and len(r["pts"]) > 1])
    cut = unary_union([sf[k] for k in ("carriageway", "parking", "building") if sf.get(k) is not None and not sf[k].is_empty] + [driv])
    shapely.prepare(cut)

    # ---- concrete walk along the stair facade of every panel block + stubs to the stair doors
    for bid in ("w15241902", "w15241903", "w15241904", "w16298992"):
        b = D.by_id[bid]
        me = b.main_edge()["i"]
        p, q = b.ring[me], b.ring[(me + 1) % len(b.ring)]
        L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        mid = ((p[0] + q[0]) / 2 + nx * 1.9, (p[1] + q[1]) / 2 + ny * 1.9)
        a = (mid[0] - dx * (L / 2 - 4), mid[1] - dy * (L / 2 - 4))
        c = (mid[0] + dx * (L / 2 - 4), mid[1] + dy * (L / 2 - 4))
        g = LineString([a, c]).buffer(WALK_W / 2, cap_style=2).intersection(bx).difference(cut)
        if g.area > 6: m.drape("paving", g, WALK_DZ, 4)
        for e in (b.get("entrances") or []):
            if e.get("edge") != me: continue
            at = float(e.get("at") or 0)
            if not (5 < at < L - 5): continue
            s = (p[0] + dx * at + nx * .4, p[1] + dy * at + ny * .4)
            t = (p[0] + dx * at + nx * 3.2, p[1] + dy * at + ny * 3.2)
            g2 = LineString([s, t]).buffer(.9, cap_style=2).intersection(bx).difference(cut)
            if g2.area > 1.5: m.drape("paving", g2, WALK_DZ, 4)

    # ---- school plaza, flag pole, worn path towards the street
    b = D.by_id["w167326373"]
    mid, n, L, d, p = _edge_frame(b, b.main_edge()["i"])
    pad = Point(mid[0] + n[0] * 5.0, mid[1] + n[1] * 5.0).buffer(5.5, 14).intersection(bx).difference(cut)
    if pad.area > 10: m.drape("paving", pad, .13, 4)
    hs = _obstacles(cell)
    fx, fy = mid[0] + n[0] * 8.5 + d[0] * 4.0, mid[1] + n[1] * 8.5 + d[1] * 4.0
    if _free(hs, fx, fy, .2) and not cut.contains(Point(fx, fy)):
        z = float(ground(fx, fy))
        m.tube("metal", [(fx, fy, z), (fx, fy, z + POLE_H)], .055, 8)
        for k, col in enumerate(("#e9e7e2", "#3f7d4e", "#b03a30")):
            zt = z + POLE_H - .15 - k * FLAG[1]
            dbl(m, "plastic", (fx, fy, zt), (fx + d[0] * FLAG[0], fy + d[1] * FLAG[0], zt),
                (fx + d[0] * FLAG[0], fy + d[1] * FLAG[0], zt - FLAG[1]), (fx, fy, zt - FLAG[1]), col)
    ln = LineString([(mid[0] + n[0] * 6, mid[1] + n[1] * 6), (8800, -1222)])
    g = ln.buffer(PATH_W / 2, cap_style=2).difference(cut)
    if g.area > 6: m.drape("gravel", g, PATH_DZ, 4, "#d8d5cd")

    # ---- market shops: tables and crates on the open side of the rows
    r = rng(cell, "market")

    def clear(x, y, rad):
        if not _free(hs, x, y, .5): return False
        for a in range(0, 360, 60):
            if not _free(hs, x + rad * math.cos(math.radians(a)), y + rad * math.sin(math.radians(a)), .5): return False
        return True
    for bid in ("w467829063", "w467829066", "w467829067"):
        b = D.by_id[bid]
        mid, n, L, d, p = _edge_frame(b, b.main_edge()["i"])
        for side in (1, -1):
            tx, ty = mid[0] + n[0] * 3.0 * side, mid[1] + n[1] * 3.0 * side
            if _cls(sf, tx, ty) in ("pavement", "path_paved", "grass") and not cut.contains(Point(tx, ty)) and _free(hs, tx, ty, .3):
                for k in (-1.5, 1.5):
                    x, y = tx + d[0] * k, ty + d[1] * k
                    if not clear(x, y, 1.1): continue
                    rot = math.degrees(math.atan2(d[1], d[0]))
                    m.box("wood", (x, y, _z(sf, x, y) + .76), (1.6, .72, .05), rot)
                    for u in (-.65, .65):
                        m.box("wood", (x + u * d[0], y + u * d[1], _z(sf, x, y) + .37), (.07, .6, .74), rot)
                    for kk in range(r.randint(1, 3)):
                        u = r.uniform(-.5, .5); v = r.uniform(-.12, .12)
                        c = r.choice(["#7a6a52", "#5f6e63", "#8a8578", "#6a5f70"])
                        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                        m.box("wood", (x + u * ca - v * sa, y + u * sa + v * ca, _z(sf, x, y) + .94),
                              (.42, .32, .3), rot + r.uniform(-14, 14), color=c)
                break

    # ---- worn path from the shops to the pavement by the crossing
    ln = LineString([(8905, -1226), (8925, -1238)]).buffer(PATH_W / 2).difference(cut)
    if ln.area > 3: m.drape("gravel", ln, PATH_DZ, 4, "#d8d5cd")


def place(cell):
    sf = _sf(cell)
    hs = _obstacles(cell)
    r = rng(cell, "props")
    taken = [(p["x"], p["y"]) for k, lst in D.points.items() if k in ("tree", "light_pole", "recycling", "waste_disposal", "bench", "playground", "bollard") for p in lst if p["cell"] == cell]

    def free(x, y, d=2.2):
        return _free(hs, x, y, .35) and all(math.dist((x, y), t) > d for t in taken)

    # ---- the mapped playground point gets a small set (the furniture module only reads areas)
    px, py = 8950.0, -1281.9
    if _free(hs, px, py, .5):
        spots = [("furniture/swing", -3.0, 1.0, 30), ("furniture/slide", 2.5, -1.5, 210), ("furniture/spring_rider", .5, 3.2, 90)]
        for nm, u, v, rot in spots:
            x, y = px + u, py + v
            if _free(hs, x, y, .5) and not R.in_lane(x, y, .5):
                yield nm, x, y, float(ground(x, y)) + .06, rot, .9
        if free(px + 4.5, py + 3.5): yield "furniture/bench", px + 4.5, py + 3.5, _z(sf, px + 4.5, py + 3.5), 250, 1.0

    # ---- benches on the panel walkways, facing the blocks
    for (bid, off) in (("w15241902", 3.4), ("w15241903", 3.4), ("w16298992", 3.4)):
        b = D.by_id[bid]
        me = b.main_edge()["i"]
        p, q = b.ring[me], b.ring[(me + 1) % len(b.ring)]
        L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        for t in (.3, .7):
            x, y = p[0] + dx * L * t + nx * off, p[1] + dy * L * t + ny * off
            if free(x, y):
                rot = math.degrees(math.atan2(-ny, -nx))          # +x points back at the facade
                yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, _z(sf, x, y), rot, .92 + .16 * r.random()

    # ---- benches by the school plaza and the shops
    for (x, y, rot) in ((8795.0, -1226.0, 120), (8806.0, -1216.0, 300), (8916.0, -1231.0, 135), (8902.0, -1215.0, 135), (8880.0, -1200.0, 45)):
        if free(x, y): yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0

    # ---- bins
    for (x, y) in ((8812.0, -1230.0), (8798.0, -1240.0), (8912.0, -1244.0), (8898.0, -1212.0), (8946.0, -1276.0), (8866.0, -1330.0)):
        if free(x, y, 1.6): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0

    # ---- bike racks by the school
    for (x, y, rot) in ((8810.0, -1238.0, 300), (8816.0, -1232.0, 300)):
        if free(x, y, 1.8): yield "furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0