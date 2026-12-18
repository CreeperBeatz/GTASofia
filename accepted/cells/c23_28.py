"""c23_28: the railway edge, the two construction frames and the bl.33/34 yards.

What is here:
  - the railway fragments that cross the SW corner of the cell (same clipped
    rail_rail centrelines as c22_28): ballast + sleepers + rails, nothing else
    in the dataset draws them;
  - worn dirt paths through the grass: gates (2924,4035) and (2945,4104) link
    the footway, the bl.33 front and the service road; the bus stop
    (2953.6,4192.7) links down to the bl.34 yard;
  - construction-site ground between and around the two frames: truck ruts
    from the gate, gravel and sand heaps, block stacks;
  - dry-grass tufts on the bare soil; benches under the trees by bl.33 and
    two site containers (placed below).
Heights follow ground(x, y); paths/tufts +0.075..0.08, over the grass drape.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks.data import D, ground, rng, surfaces

# ---- sizes (metres)
GAUGE_OFF = 0.75
RAIL_W = 0.07
RAIL_H = 0.11
SLEEP_EVERY = 1.8
SLEEP_L, SLEEP_W = 2.4, 0.24
BALLAST_W = 3.8
BALLAST_TINT = "#8d867a"     # warm grey ballast; pale white reads as gravel road
RESAMPLE = 4.0
TUFT_TINTS = ["#a8a06a", "#b0a878", "#9c9464", "#a49a70"]


def _track_segs(cell):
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


def _tuft(m, x, y, r, tint):
    n = 7
    rad = r.uniform(.35, 1.0)
    ring = [(x + rad * r.uniform(.6, 1.15) * math.cos(2 * math.pi * i / n),
             y + rad * r.uniform(.6, 1.15) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.drape("grass_dry", Polygon(ring), 0.075, 2.0, tint)


def _weeds(m, cell, r, n):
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
        _tuft(m, x, y, r, r.choice(TUFT_TINTS))


def _heap(m, x, y, rad, hgt, color, r, n=10):
    """A material heap: irregular cone on the ground."""
    pts = [(x + rad * r.uniform(.75, 1.1) * math.cos(2 * math.pi * i / n),
            y + rad * r.uniform(.75, 1.1) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.revolve("gravel", [(0.0, 0.0), (rad, 0.0), (rad * .55, hgt * .7), (0.0, hgt)],
              (x, y, float(ground(x, y))), n, color)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    # 1. railway fragments through the SW corner
    for pts in _track_segs(cell):
        _rails(m, pts)
    # 2. worn paths through the grass (gates, bl.33 front, bus stop -> bl.34)
    worn = [([(2924, 4035), (2930, 4068), (2940, 4090), (2945, 4104), (2954, 4114)], 1.3),
            ([(2953, 4190), (2957, 4165), (2960, 4140), (2962, 4128)], 1.2),
            ([(2968, 4048), (2950, 4042), (2932, 4038), (2925, 4036)], 1.1)]
    for pts, w in worn:
        m.ribbon("soil", pts, w, lambda a, b: ground(a, b) + 0.08, color="#a2937a")
    # 3. construction site: ruts from gate 2 into the frames, heaps, block stacks
    m.ribbon("soil", [(2943, 4103), (2915, 4108), (2888, 4112), (2868, 4118)], 1.0,
             lambda a, b: ground(a, b) + 0.078, color="#8f8168")
    _heap(m, 2862, 4108, 2.0, 1.0, "#9a938a", r)
    _heap(m, 2869, 4114, 1.5, 0.7, "#b0a488", r, 9)
    _heap(m, 2856, 4117, 1.2, 0.55, "#8f8a80", r, 8)
    for i in range(3):                                    # concrete block stacks
        x, y = 2866 + i * 1.3, 4121 + (i % 2) * 0.9
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + 0.3), (1.0, 0.8, 0.6), r.uniform(-8, 8), "#a9a49a")
    # 4. dry grass on the bare soil
    _weeds(m, cell, r, 80)


def place(cell):
    """Benches under the trees by the bl.33 front and the southern grass;
    two site containers in the gap between the construction frames.
    All verified: no traffic lane, not inside a building footprint."""
    zg = lambda x, y, dz: float(ground(x, y)) + dz
    yield "furniture/bench", 2963.0, 4062.0, zg(2963, 4062, 0.13), 250, 1.0
    yield "furniture/bench_iron", 2967.0, 4054.0, zg(2967, 4054, 0.06), 255, 0.95
    yield "furniture/bench", 2958.0, 4120.0, zg(2958, 4120, 0.06), 200, 0.92
    yield "furniture/container", 2868.0, 4160.0, zg(2868, 4160, 0.0), 15, 1.0
    yield "furniture/container_green", 2872.0, 4166.0, zg(2872, 4166, 0.0), -20, 1.0