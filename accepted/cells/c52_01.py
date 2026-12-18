"""c52_01: the 89. ОУ schoolyard, the бл. 9-14 panel rows and the park between them.

Hand-made details: concrete walkways along the panel facades with stubs to the
stair entrances, a paved school plaza with a flag pole and a worn path to the
street, a footpath loop through the park, benches, bins and bike racks.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m)
WALK_W = 1.8          # concrete walk along a panel facade
WALK_DZ = .12
PATH_W = 2.2          # worn footpath
PATH_DZ = .09
POLE_H = 9.0          # flag pole
FLAG = (1.7, 1.0)     # flag size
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
    """mid point + outward normal + length of ring edge i (ccw ring)"""
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (dy, -dx), L, (dx, dy), p


def _walk(m, b, cut, u0, u1, off, w=WALK_W, dz=WALK_DZ, mat="paving"):
    """a straight paved strip parallel to ring edge 3 (the stair side) of a panel block"""
    i = 3
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx
    a = (p[0] + dx * u0 + nx * off, p[1] + dy * u0 + ny * off)
    c = (p[0] + dx * u1 + nx * off, p[1] + dy * u1 + ny * off)
    g = LineString([a, c]).buffer(w / 2, cap_style=2).difference(cut)
    if g.area < 3: return
    m.drape(mat, g, dz, 4)


def build(cell, m, lod):
    if lod: return
    sf = _sf(cell)
    bx = cell_box(cell)
    driv = unary_union([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                        for r in D.in_cell("roads", cell) if r["kind"] in ("residential", "service") and len(r["pts"]) > 1])
    cut = unary_union([sf[k] for k in ("carriageway", "parking", "building") if sf.get(k) is not None and not sf[k].is_empty] + [driv])
    shapely.prepare(cut)

    # ---- concrete walk along the stair facade of every panel block + stubs to two stair doors
    for bid in ("w15241891", "w15241892", "w15241893", "w15241894", "w16299695"):
        b = D.by_id[bid]
        me = b.main_edge()["i"]
        p, q = b.ring[me], b.ring[(me + 1) % len(b.ring)]
        L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        mid = (p[0] + q[0]) / 2 + nx * 1.9, (p[1] + q[1]) / 2 + ny * 1.9
        # walk only where the strip stays off the road and inside the cell
        a = (mid[0] - dx * (L / 2 - 4), mid[1] - dy * (L / 2 - 4))
        c = (mid[0] + dx * (L / 2 - 4), mid[1] + dy * (L / 2 - 4))
        g = LineString([a, c]).buffer(WALK_W / 2, cap_style=2).intersection(bx).difference(cut)
        if g.area > 6: m.drape("paving", g, WALK_DZ, 4)
        # stubs from the walk to the stair doors (entrances mapped on this edge)
        for e in (b.get("entrances") or []):
            if e.get("edge") != me: continue
            at = float(e.get("at") or 0)
            if not (5 < at < L - 5): continue
            s = (p[0] + dx * at + nx * .4, p[1] + dy * at + ny * .4)
            t = (p[0] + dx * at + nx * 3.2, p[1] + dy * at + ny * 3.2)
            g2 = LineString([s, t]).buffer(.9, cap_style=2).intersection(bx).difference(cut)
            if g2.area > 1.5: m.drape("paving", g2, WALK_DZ, 4)

    # ---- school plaza, flag pole, path to the street
    for bid, toward in (("w221486367", (8700, -1330)),):
        b = D.by_id[bid]
        mid, n, L, d, p = _edge_frame(b, b.main_edge()["i"])
        pad = Point(mid[0] + n[0] * 5.0, mid[1] + n[1] * 5.0).buffer(5.5, 14).intersection(bx).difference(cut)
        if pad.area > 10: m.drape("paving", pad, .13, 4)
        # flag pole at the plaza edge, away from the door
        fx, fy = mid[0] + n[0] * 8.5 + d[0] * 4.0, mid[1] + n[1] * 8.5 + d[1] * 4.0
        if _free(_obstacles(cell), fx, fy, .2) and not cut.contains(Point(fx, fy)):
            z = float(ground(fx, fy))
            m.tube("metal", [(fx, fy, z), (fx, fy, z + POLE_H)], .055, 8)
            for k, col in enumerate(("#e9e7e2", "#3f7d4e", "#b03a30")):      # white / green / red
                zt = z + POLE_H - .15 - k * FLAG[1]
                dbl(m, "plastic", (fx, fy, zt), (fx + d[0] * FLAG[0], fy + d[1] * FLAG[0], zt),
                    (fx + d[0] * FLAG[0], fy + d[1] * FLAG[0], zt - FLAG[1]), (fx, fy, zt - FLAG[1]), col)
        # worn path from the plaza towards the street
        if toward:
            ln = LineString([(mid[0] + n[0] * 6, mid[1] + n[1] * 6), toward])
            g = ln.buffer(PATH_W / 2, cap_style=2).difference(cut)
            if g.area > 6: m.drape("gravel", g, PATH_DZ, 4, "#d8d5cd")

    # ---- park: worn footpath loop + spur to the playground
    loop = []
    for a in np.linspace(0, 2 * math.pi, 13)[:-1]:
        loop.append((8722 + 26 * math.cos(a), 1233 * -1 + 21 * math.sin(a) * -1))
    loop.append(loop[0])
    g = LineString(loop).buffer(PATH_W / 2, cap_style=1).difference(cut)
    if g.area > 6: m.drape("gravel", g, PATH_DZ, 4, "#d8d5cd")
    spur = LineString([(8700, -1216), (8684, -1212)]).buffer(PATH_W / 2).difference(cut)   # to the playground
    if spur.area > 3: m.drape("gravel", spur, PATH_DZ, 4, "#d8d5cd")

    # ---- cafe / store front: a couple of tables on the pavement side
    hs = _obstacles(cell)
    r = rng(cell, "details")

    def clear(x, y, rad):
        if not _free(hs, x, y, .5): return False
        for a in range(0, 360, 60):
            if not _free(hs, x + rad * math.cos(math.radians(a)), y + rad * math.sin(math.radians(a)), .5): return False
        return True
    for bid in ("w297024953", "w315358241"):
        b = D.by_id[bid]
        mid, n, L, d, p = _edge_frame(b, b.main_edge()["i"])
        for side in (1, -1):
            tx, ty = mid[0] + n[0] * 3.2 * side, mid[1] + n[1] * 3.2 * side
            if _cls(sf, tx, ty) in ("pavement", "path_paved", "grass") and not cut.contains(Point(tx, ty)):
                for k in (-1, 1):
                    x, y = tx + d[0] * k * 3.0, ty + d[1] * k * 3.0
                    if clear(x, y, 1.1):
                        m.box("wood", (x, y, _z(sf, x, y) + .76), (1.5, .7, .05), math.degrees(math.atan2(d[1], d[0])))
                        for u in (-.6, .6):
                            m.box("wood", (x + u * d[0], y + u * d[1], _z(sf, x, y) + .37), (.07, .6, .74), math.degrees(math.atan2(d[1], d[0])))
                break


def dbl(m, mat, A, B, C, Dq, color=None):
    m.tri(mat, [A, B, C, A, C, Dq, C, B, A, Dq, C, A], None, color)


def place(cell):
    sf = _sf(cell)
    hs = _obstacles(cell)
    r = rng(cell, "props")
    taken = [(p["x"], p["y"]) for k, lst in D.points.items() if k in ("tree", "light_pole", "recycling", "waste_disposal", "bench") for p in lst if p["cell"] == cell]

    def free(x, y, d=2.2):
        return _free(hs, x, y, .35) and all(math.dist((x, y), t) > d for t in taken)

    # benches around the playground (furniture puts the gear there, not the seats)
    for (x, y, rot) in ((8666.0, -1201.0, 90), (8680.0, -1198.0, 90), (8700.0, -1224.0, 0), (8663.0, -1222.0, 0)):
        if free(x, y): yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-5, 5), 1.0

    # benches on the park loop, facing into it
    for a in (0.5, 1.6, 2.7, 3.9, 5.0):
        x, y = 8722 + 23.5 * math.cos(a), -1233 + 19.0 * math.sin(a)
        if free(x, y):
            rot = math.degrees(math.atan2(-1233 - y, 8722 - x))
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, _z(sf, x, y), rot, .92 + .16 * r.random()

    # bins: school plaza, park, panel walk
    for (x, y) in ((8748.0, -1352.0), (8735.0, -1350.0), (8706.0, -1233.0), (8742.0, -1213.0), (8652.0, -1290.0)):
        if free(x, y, 1.6): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0

    # bike racks at the school and the store
    for (x, y, rot) in ((8744.0, -1349.0, 20), (8752.0, -1348.0, 20), (8683.0, -1238.0, 135)):
        if free(x, y, 1.8): yield "furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0

    # one drinking fountain by the playground, an info board by the school
    if free(8672.0, -1204.0, 2.0): yield "furniture/drinking_fountain", 8672.0, -1204.0, _z(sf, 8672.0, -1204.0), 0, 1.0
    if free(8740.0, -1345.0, 2.4): yield "furniture/info_board", 8740.0, -1345.0, _z(sf, 8740.0, -1345.0), 200, 1.0