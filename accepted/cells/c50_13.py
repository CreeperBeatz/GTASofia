"""c50_13: the village lane of the orchard fringe (Sofia airport side).

One-floor lime-washed houses and sheds along two unpaved tracks, each with its
own yard: a low plank or post-and-wire fence with a gate gap, a worn soil path
to the porch, a wood pile, a clothes line, a vegetable plot, bins and a car or
two on the shoulder. Everything follows the terrain; sizes in metres.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, cell_box

WOOD = ("#98826a", "#8b765e", "#a18d73", "#7d6b55")
POST = "#6f5f4c"
METAL = "#7d8388"
BIN = "#5d6a63"
ROW = "#5f7340"

# the two mapped tracks and two virtual lane lines (the SW cluster lane, the
# little street by the 157 pair that the map only shows as pavement/carriageway)
LANE_SW = [(8213, 1092), (8218, 1160)]
STREET_NE = [(8303, 1181), (8327, 1199)]


def _line(pts):
    return LineString(pts)


def _fence_run(m, a, b, r, lod, h=None):
    """One straight fence run: solid plank wall, or posts with three rails."""
    a = np.asarray(a, float)[:2]; b = np.asarray(b, float)[:2]
    L = float(math.dist(a, b))
    if L < 0.8: return
    h = h or (1.25 if r.random() < .5 else 1.05)
    z = lambda xs, ys: ground(xs, ys)
    if r.random() < .62:                                   # plank fence, one board wall
        prof = [(-.03, 0), (.03, 0), (.03, h), (-.03, h), (-.03, 0)]
        m.sweep("wood", prof, [tuple(a), tuple(b)], z=z, closed=True, color=r.choice(WOOD))
    else:                                                  # posts + three rails
        n = max(2, int(L / 2.6) + 1)
        for t in np.linspace(0, 1, n):
            x, y = a + (b - a) * t
            m.box("wood", (x, y, ground(x, y) + h / 2 - .1), (.09, .09, h + .2), color=POST)
        for v in (.45, .8, 1.15):
            if v > h: continue
            prof = [(-.012, v - .04), (.012, v - .04), (.012, v + .04), (-.012, v + .04), (-.012, v - .04)]
            m.sweep("metal", prof, [tuple(a), tuple(b)], z=z, closed=True, color=METAL)
    if lod == 0:                                           # gate posts at the ends
        for p in (a, b):
            m.box("wood", (p[0], p[1], ground(*p) + (h + .18) / 2 - .1), (.11, .11, h + .38), color=POST)


def _woodpile(m, q, r, lod):
    if lod > 0: return
    x, y = q; zb = ground(x, y)
    ang = r.uniform(0, 180)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("wood", (x, y, zb + .06), (1.2, .8, .12), rot=ang, color="#8a7458")   # pallet
    for layer in range(3):                                          # three tight layers of split logs
        for k in range(5 - layer):
            dx = (k - (4 - layer) / 2) * .21
            px, py = x + dx * ca, y + dx * sa
            m.box("wood", (px, py, zb + .12 + .105 + layer * .21), (.2, .78, .21), rot=ang, color=r.choice(WOOD))


def _clothesline(m, a, b, lod):
    if lod > 0: return
    for p in (a, b):
        m.tube("wood", [(p[0], p[1], ground(*p)), (p[0], p[1], ground(*p) + 2.0)], .035, 5, "#8b765e")
    m.tube("metal", [(a[0], a[1], ground(*a) + 1.95), (b[0], b[1], ground(*b) + 1.9)], .006, 4, "#b9bcbe")


def _vegplot(m, q, u, n, r, lod):
    if lod > 0: return
    x, y = q
    ring = [(x + u[0] * a + n[0] * b, y + u[1] * a + n[1] * b) for a, b in ((-1.4, -2.6), (1.4, -2.6), (1.4, 2.6), (-1.4, 2.6))]
    m.drape("soil", Polygon(ring), .10, 2.0)
    ang = math.degrees(math.atan2(n[1], n[0]))
    for k in range(4):
        cx, cy = x + u[0] * (k - 1.5) * .7, y + u[1] * (k - 1.5) * .7
        m.box("flat", (cx, cy, ground(cx, cy) + .20), (.34, 5.0, .24), rot=ang, color=ROW)


def _bin(m, q, lod):
    if lod > 0: return
    x, y = q; zb = ground(x, y)
    m.box("metal_dark", (x, y, zb + .36), (.55, .55, .72), color=BIN)
    m.box("metal", (x, y, zb + .76), (.6, .6, .06), color="#77807c")


def _yard(m, b, line, others, roads, r, lod, off=2.2, gate=3.0, fence=True, clutter=True):
    """Front yard of one house: fence wings with a gate gap, soil path, clutter.
    `others` holds every building of the cell incl. this one - nothing may touch any."""
    ring = b["ring"]; poly = Polygon(ring)
    c = np.array(poly.centroid.coords[0])
    F = np.array(line.interpolate(line.project(Point(c))).coords[0])
    d = c - F; dist = float(np.hypot(*d))
    if dist < 2.5: return
    u = d / dist; n = np.array([-u[1], u[0]])
    V = np.asarray(ring, float)
    v0 = V[int(np.argmin(np.hypot(*(V - F).T)))]              # the corner facing the lane
    dfront = float(math.dist(F, v0))
    t0 = max(off, dfront - 2.5)                               # fence line: by the lane, or in front of the house
    E = F + u * t0
    pb = poly.buffer(.45)
    if pb.contains(Point(*E)):                                # the line landed in the house: back it off toward the lane
        t = t0
        while t > .6 and pb.contains(Point(*(F + u * t))): t -= .1
        if t <= .6: return
        E = F + u * t
    if fence and dfront < t0 + 1.2: fence = False             # no room between lane and house for a fence
    halfW = min(13.0, max(3.5, float(np.abs((V - E) @ n).max()) + 2.0))
    obs = [(o, .9) for o in others] + [(rl, 1.3) for rl in roads]
    for _ in range(12):                                       # shorten the wings till nothing is in the way
        seg = LineString([tuple(E + n * halfW), tuple(E - n * halfW)])
        if all(seg.distance(o) > mg for o, mg in obs): break
        halfW *= .78
    if fence and halfW > gate / 2 + .5:
        g1, g2 = E + n * (gate / 2), E - n * (gate / 2)
        _fence_run(m, E + n * halfW, g1, r, lod); _fence_run(m, g2, E - n * halfW, r, lod)
        if lod == 0:
            for p in (g1, g2):
                m.box("wood", (p[0], p[1], ground(*p) + .8), (.12, .12, 1.6), color=POST)
    # worn path from the gate to the corner of the house facing the lane
    path = LineString([tuple(E), tuple(v0)]).buffer(.6, cap_style=2, join_style=2)
    if not path.intersects(poly.buffer(.25)):
        m.drape("soil", path, .08, 2.0 if lod == 0 else 6.0)
    if not clutter: return
    side = 1 if r.random() < .5 else -1
    q = E + u * 1.0 + n * side * 2.4                        # beside the gate, in front of the house
    if not poly.buffer(.9).contains(Point(q)) and not any(o.buffer(.9).contains(Point(q)) for o in others):
        if r.random() < .7: _woodpile(m, q, r, lod)
        else: _bin(m, q, lod)
    q2 = E + u * 1.2 - n * side * 2.2
    q2e = q2 + n * 3.5
    if not poly.buffer(.5).contains(Point(q2)) and not any(o.buffer(.5).contains(Point(q2)) for o in others) \
       and not any(o.buffer(.5).contains(Point(q2e)) for o in others) and r.random() < .5:
        _clothesline(m, q2, q2e, lod)
    q3 = E + u * 1.4 - n * side * 4.2                       # small plot beside the path
    ring3 = [q3 + u * a + n * bb for a, bb in ((-1.2, -1.8), (1.2, -1.8), (1.2, 1.8), (-1.2, 1.8))]
    if not poly.buffer(.4).contains(Point(q3)) and not any(o.intersects(Polygon(ring3)) for o in others):
        _vegplot(m, q3, u, n, r, lod)


def build(cell, m, lod):
    r = rng(cell, "village")
    roads = {x["id"]: _line([p[:2] for p in x["pts"]]) for x in D.in_cell("roads", cell)}
    T1 = roads.get("w1204246743"); T2 = roads.get("w1217793891")
    lane_sw, street_ne = _line(LANE_SW), _line(STREET_NE)
    B = {b["id"]: b for b in D.in_cell("buildings", cell)}
    others = [Polygon(b["ring"]) for b in B.values()]
    rlines = list(roads.values())
    plan = [
        ("w474926325", lane_sw, 2.5, True, True),
        ("w474926398", lane_sw, 2.5, True, True),
        ("w474926327", lane_sw, 2.5, True, True),
        ("m2823621154", T2, 2.2, True, True),
        ("w474926341", T2, 2.2, True, True),
        ("w474926363", T2, 2.2, True, True),
        ("w474926387", T1, 2.2, True, True),
        ("w474926353", T1, 2.2, True, False),
        ("w474926300", T1, 2.2, False, False),
        ("m2833021157", street_ne, 4.5, True, True),
        ("m2834021157", street_ne, 4.5, True, True),
    ]
    for bid, line, off, fence, clutter in plan:
        if bid in B and line is not None:
            _yard(m, B[bid], line, others, rlines, r, lod, off, fence=fence, clutter=clutter)
    # the shed by the lane: a bin and a wood pile, no fence
    if "w474926321" in B:
        q = np.array([8212.5, 1124.0])
        if lod == 0:
            _bin(m, q, lod); _woodpile(m, q + np.array([0, 3.2]), r, lod)


def place(cell):
    r = rng(cell, "props")
    G = ground
    cars = [("vehicles/vaz", 8334, 1148.5, -46), ("vehicles/wagon", 8340, 1164.5, 140),
            ("vehicles/punto", 8330.5, 1186.5, 135), ("vehicles/hatch", 8238.5, 1160.5, 90),
            ("vehicles/logan", 8212, 1136.5, 70)]
    for name, x, y, rot in cars:
        yield name, x, y, G(x, y), rot, 1.0
    for name, x, y in (("trees/fruit", 8214, 1140), ("trees/fruit", 8296, 1189), ("trees/fruit", 8322, 1166),
                       ("trees/shrub", 8205, 1129), ("trees/shrub", 8283, 1177.5), ("trees/shrub", 8233, 1151.5),
                       ("trees/shrub", 8208, 1157.5)):
        yield name, x, y, G(x, y), r.uniform(0, 360), r.uniform(.8, 1.15)
    yield "furniture/bin_steel", 8231.5, 1157.5, G(8231.5, 1157.5), 20, 1.0
    yield "furniture/block", 8212.5, 1127.5, G(8212.5, 1127.5), 15, 1.0