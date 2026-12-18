"""Cell c59_-1 (NPZ Iskar, south-west): the garage row w167326919 and its yard.

The place: a one-storey garage co-op standing in a wooded clearing beside the
tram line to Искърско шосе, between landuse=construction and wood. The garage
doors face NE; in front of them a concrete apron, a gravel yard, a light wire
fence with an open gate, parked cars, containers and a bench under the one tree
that grew in the gateway. Worn dirt paths lead from the yard to the tram
platforms and off to the north. Everything is placed from the map data, no
landmarks invented.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

GID = "w167326919"

# ---------------------------------------------------------------- the garage frame
def _frame():
    """P0, d (along the door wall), n (outwards, NE), L of the door wall (ring edge 0)."""
    b = D.by_id[GID]
    P0 = np.array(b["ring"][0], float)
    P1 = np.array(b["ring"][1], float)
    d = P1 - P0
    L = float(np.hypot(*d))
    d = d / L
    n = np.array([-d[1], d[0]])
    if n[1] < 0:
        n = -n
    return P0, d, n, L


def _w(P0, d, n, u, v):
    return (float(P0[0] + u * d[0] + v * n[0]), float(P0[1] + u * d[1] + v * n[1]))


def _rot_deg(v):
    return math.degrees(math.atan2(v[1], v[0]))


# worn paths, world coords: from the gate off to the north-east, and from the
# west end of the yard along the building to the tram platforms
_PATH_A = [(10170.3, -1654.9), (10174.0, -1648.0), (10179.0, -1640.0), (10184.0, -1631.5), (10188.0, -1623.0)]
_PATH_B = [(10161.0, -1661.0), (10152.0, -1658.5), (10142.0, -1655.0), (10130.0, -1652.0),
           (10118.0, -1649.0), (10106.0, -1647.0), (10099.0, -1645.5)]

# yard fence: parallel to the doors at v=8.6, gate gap u 6.0..8.4 (under the tree)
_FV = 8.6
_FU0, _FU1 = -2.5, 14.32          # along the wall (L = 11.82)
_GATE = (6.0, 8.4)


def build(cell, m, lod):
    P0, d, n, L = _frame()
    step = 2 if lod == 0 else 4
    # gravel yard over the whole clearing in front of the doors
    yard = Polygon([_w(P0, d, n, _FU0, .1), _w(P0, d, n, _FU1, .1), _w(P0, d, n, _FU1, 7.6), _w(P0, d, n, _FU0, 7.6)])
    m.drape("gravel", yard, .03, step)
    # concrete apron right in front of the shutter doors
    apron = Polygon([_w(P0, d, n, 0., .1), _w(P0, d, n, L, .1), _w(P0, d, n, L, 3.4), _w(P0, d, n, 0., 3.4)])
    m.drape("concrete", apron, .07, step, color="#a5a199")
    # worn dirt paths (above the gravel, below nothing else)
    for pts, wd in ((_PATH_A, .7), (_PATH_B, .7)):
        g = LineString(pts).buffer(wd, cap_style=2)
        m.drape("gravel", g, .05, step, color="#a29a8c")
    if lod != 0:
        return
    # light pipe fence: posts + two rails, open gate at the tree
    segs = [((-2.5, _FV), (_GATE[0], _FV)), ((_GATE[1], _FV), (_FU1, _FV)),
            ((-2.5, 3.4), (-2.5, _FV)), ((_FU1, 3.4), (_FU1, _FV))]
    posts = set()
    for (a, b) in segs:
        la = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(round(la / 2.6)))
        for i in range(k + 1):
            t = i / k
            posts.add((round(a[0] + (b[0] - a[0]) * t, 2), round(a[1] + (b[1] - a[1]) * t, 2)))
    for (u, v) in sorted(posts):
        x, y = _w(P0, d, n, u, v)
        gz = ground(x, y)
        m.tube("metal_dark", [(x, y, gz - .05), (x, y, gz + 1.65)], .045, 5, "#6b675e")
    for (a, b) in segs:
        for h in (.55, 1.15):
            (x0, y0), (x1, y1) = _w(P0, d, n, *a), _w(P0, d, n, *b)
            m.tube("metal", [(x0, y0, ground(x0, y0) + h), (x1, y1, ground(x1, y1) + h)], .02, 4, "#7a766c")
    # expansion joints on the apron: thin dark strips every 3 m
    for u in np.arange(3.0, L - .1, 3.0):
        (x0, y0), (x1, y1) = _w(P0, d, n, float(u), .15), _w(P0, d, n, float(u), 3.35)
        m.tube("flat", [(x0, y0, ground(x0, y0) + .075), (x1, y1, ground(x1, y1) + .075)], .02, 4, "#8b877d")


# ---------------------------------------------------------------- the tram platforms
def _plat_lines():
    ls = []
    for t in getattr(D, "tram", []):
        if len(t.get("pts", [])) > 1:
            ls.append(LineString([p[:2] for p in t["pts"]]))
    for r in D.roads:
        if r["kind"] == "rail_tram" and not r.get("tunnel") and not r.get("bridge") and len(r.get("pts", [])) > 1:
            ls.append(LineString([p[:2] for p in r["pts"]]))
    return ls


def _plat_center(st, lines):
    """Same side choice as ground/tram.py: the centre line of the platform slab."""
    x, y = float(st["x"]), float(st["y"])
    best, bd = None, 30.0
    for g in lines:
        dd = g.distance(Point(x, y))
        if dd < bd:
            best, bd = g, dd
    if best is None:
        return None
    s = best.project(Point(x, y))
    a, b = best.interpolate(max(0., s - .6)), best.interpolate(min(best.length, s + .6))
    d = np.array([b.x - a.x, b.y - a.y])
    l = math.hypot(*d)
    d = d / l if l > 1e-9 else np.array([1., 0.])
    nrm = np.array([-d[1], d[0]])
    r = rng(x, y, "plat")
    want = 1 if r.random() < .5 else -1
    hl = r.uniform(19, 26)
    near = [g for g in lines if g is not best and g.distance(Point(x, y)) < 40]

    def score(sgn):
        c = np.array([x, y]) + nrm * sgn * 2.75
        ring = Polygon([(c[0] + d[0] * al + nrm[0] * be, c[1] + d[1] * al + nrm[1] * be)
                        for al, be in ((-hl, -1.5), (hl, -1.5), (hl, 1.5), (-hl, 1.5))])
        return min([ring.distance(g) for g in near] or [99.])

    side = want if score(want) >= score(-want) else -want
    return np.array([x, y]) + nrm * side * 2.75, d


def place(cell):
    P0, d, n, L = _frame()
    r = rng("c59_-1", "cars")
    rot_wall = _rot_deg(-n)                                  # cars nose-in to the doors
    # parked cars in front of the shutters, one bay left empty, a van at the end
    bays = [1.48, 4.43, 7.39, 10.34]
    for i, u in enumerate(bays):
        if r.random() < .25:
            continue
        x, y = _w(P0, d, n, u, 3.3)
        yield "vehicles/" + r.choice(["hatch", "punto", "wagon", "compact"]), x, y, ground(x, y) + .07, rot_wall, 1.0
    x, y = _w(P0, d, n, L + 1.6, 1.2)
    yield "vehicles/logan", x, y, ground(x, y) + .03, rot_wall + 18, 1.0
    x, y = _w(P0, d, n, -1.4, 2.0)
    yield "vehicles/ducato", x, y, ground(x, y) + .03, rot_wall - 10, 1.0
    # containers and a bin at the east end of the yard
    rot_yd = _rot_deg(d)
    x, y = _w(P0, d, n, -1.7, 4.8)
    yield "furniture/container_green", x, y, ground(x, y) + .03, rot_yd, 1.0
    x, y = _w(P0, d, n, -1.1, 2.7)
    yield "furniture/bin_steel", x, y, ground(x, y) + .03, rot_yd, 1.0
    # bench under the tree in the gateway
    x, y = _w(P0, d, n, 6.7, 7.4)
    yield "furniture/bench", x, y, ground(x, y) + .03, rot_wall + 90, 1.0
    # a bench and a bin on each tram platform
    lines = _plat_lines()
    for st in D.points.get("tram_stop", []):
        if st.get("cell") != cell:
            continue
        pc = _plat_center(st, lines)
        if pc is None:
            continue
        c, d2 = pc
        z = ground(c[0], c[1]) + .22
        bx, by = c[0] + d2[0] * 2.5, c[1] + d2[1] * 2.5
        yield "furniture/bench", bx, by, z, _rot_deg(d2), 1.0
        gx, gy = c[0] - d2[0] * 3.2, c[1] - d2[1] * 3.2
        yield "furniture/bin_steel", gx, gy, z, _rot_deg(d2), 1.0