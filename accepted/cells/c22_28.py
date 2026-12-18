"""c22_28: the railway corridor at the SW corner of the cell.

What is here (and what the pictures show):
  - five parallel rail_rail tracks running SW-NE through the corner, on bare
    ground under two long walkway canopies; nothing draws the tracks anywhere,
    so this file lays ballast beds, sleepers and rails along the clipped track
    centrelines (same visual language as ground/tram.py);
  - 209 trees and bare soil elsewhere: dry-grass tufts and worn dirt paths
    break the monotonous bare drapes;
  - the construction road (2702,4008)-(2711,4024) gets truck ruts and a
    gravel heap; the paved rest spot by the drinking fountain gets a bench
    and a bin (placed below, next to the fountain the map already put there).
Heights: everything follows ground(x, y); ballast +0.07, sleepers +0.115,
rails +0.19, tufts/paths +0.075..0.08 (all clear of the ground drapes).
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks.data import D, ground, rng, surfaces

# ---- sizes (metres)
GAUGE_OFF = 0.75            # rail centre from track centre (1.5 m gauge + head)
RAIL_W = 0.07
RAIL_H = 0.11
SLEEP_EVERY = 1.8           # sleeper pitch
SLEEP_L, SLEEP_W = 2.4, 0.24
BALLAST_W = 3.8
BALLAST_TINT = "#8d867a"     # warm grey ballast; pale white reads as gravel road
RESAMPLE = 4.0              # polyline vertex spacing
TUFT_TINTS = ["#a8a06a", "#b0a878", "#9c9464", "#a49a70"]


def _track_segs(cell):
    """Clipped polylines of every rail_rail road that crosses this cell."""
    bx = sbox(*D.cells[cell]["bounds"])
    out = []
    for rd in D.roads:
        if rd.get("kind") != "rail_rail" or len(rd.get("pts", [])) < 2:
            continue
        g = LineString(rd["pts"])
        if not g.intersects(bx):
            continue
        inter = g.intersection(bx)
        parts = inter.geoms if inter.geom_type.startswith("Multi") else [inter]
        for seg in parts:
            if seg.geom_type == "LineString" and seg.length >= 5:
                out.append(list(seg.coords))
    return out


def _resample(pts, step=RESAMPLE):
    g = LineString(pts)
    n = max(2, int(g.length / step))
    return np.array([(lambda p: (p.x, p.y))(g.interpolate(g.length * i / (n - 1))) for i in range(n)])


def _normal(P):
    d = np.gradient(P, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]])
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)


def _rails(m, pts):
    """One track: ballast bed, sleepers, two rails."""
    P = _resample(pts)
    gz = ground(P[:, 0], P[:, 1])
    m.ribbon("ballast", P, BALLAST_W, gz + 0.07, color=BALLAST_TINT)
    nrm = _normal(P)
    prof = [(-RAIL_W / 2, 0), (-RAIL_W / 2, RAIL_H), (RAIL_W / 2, RAIL_H), (RAIL_W / 2, 0)]
    for s in (GAUGE_OFF, -GAUGE_OFF):
        m.sweep("rail", prof, P + nrm * s, gz + 0.19, color="#8a7d6e")
    g = LineString(P)
    k = max(1, int(g.length / SLEEP_EVERY))
    for i in range(k + 1):
        t = g.length * i / k
        p, q = g.interpolate(t), g.interpolate(min(g.length, t + 0.5))
        ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
        m.box("wood", (p.x, p.y, float(ground(p.x, p.y)) + 0.115), (SLEEP_L, SLEEP_W, 0.09), ang, "#4a4038", bottom=False)


def _tuft(m, cell, x, y, r, tint):
    """One dry-grass patch: small irregular ellipse draped just over the soil."""
    rr = r
    n = 7
    rad = rr.uniform(.35, 1.0)
    ring = [(x + rad * rr.uniform(.6, 1.15) * math.cos(2 * math.pi * i / n),
             y + rad * rr.uniform(.6, 1.15) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.drape("grass_dry", Polygon(ring), 0.075, 2.0, tint)


def _weeds(m, cell, r, n):
    """Dry-grass tufts on the bare ground."""
    bare = surfaces(cell).get("bare")
    if bare is None or bare.is_empty:
        return
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    made = tries = 0
    while made < n and tries < n * 8:
        tries += 1
        x, y = r.uniform(x0 + 3, x1 - 3), r.uniform(y0 + 3, y1 - 3)
        if not bare.contains(Point(x, y)):
            continue
        made += 1
        _tuft(m, cell, x, y, r, r.choice(TUFT_TINTS))


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    # 1. the railway itself
    for pts in _track_segs(cell):
        _rails(m, pts)
    # 2. dry grass on the bare soil
    _weeds(m, cell, r, 90)
    # 3. worn dirt paths: pavement rest spot -> toward the construction road
    #    (kept clear of the construction-road traffic lane)
    worn = [([(2648, 4004), (2662, 4014), (2674, 4026), (2668, 4046)], 1.2)]
    for pts, w in worn:
        m.ribbon("soil", pts, w, lambda a, b: ground(a, b) + 0.08, color="#a2937a")
    # 4. truck ruts where carts leave the road for the yard + gravel heaps
    #    (all west of the lane band)
    for off in (-0.7, 0.7):
        pts = [(2688 + off, 4012), (2680 + off, 4030), (2668 + off, 4046)]
        m.ribbon("soil", pts, 0.5, lambda a, b: ground(a, b) + 0.075, color="#8f8168")
    m.revolve("gravel", [(0.0, 0.0), (1.9, 0.0), (1.1, 0.75), (0.0, 0.95)],
              (2658, 4042, float(ground(2658, 4042))), 10, "#9a938a")
    m.revolve("gravel", [(0.0, 0.0), (1.2, 0.0), (0.6, 0.5), (0.0, 0.62)],
              (2650, 4034, float(ground(2650, 4034)) + 0.02), 9, "#a49c90")
    for i in range(6):                                    # loose stones by the heap
        x, y = 2656 + r.uniform(-2.5, 3.5), 4040 + r.uniform(-3, 3)
        s = r.uniform(.15, .4)
        m.box("stone", (x, y, float(ground(x, y)) + s / 2), (s * 1.6, s, s), r.uniform(0, 180), "#9d968c")


def place(cell):
    """Rest spot on the industrial pad south of the canopies, next to the
    drinking fountain the map put at (2645.9,4003.5). Verified: not inside a
    building footprint, not in a traffic lane (industrial surface)."""
    z = lambda x, y: float(ground(x, y)) + 0.06
    yield "furniture/bench", 2630.0, 4020.0, z(2630, 4020), 55, 1.0
    yield "furniture/bench_iron", 2620.0, 4030.0, z(2620, 4030), 35, 0.95
    yield "furniture/bin_steel", 2635.0, 4018.0, z(2635, 4018), 20, 1.0