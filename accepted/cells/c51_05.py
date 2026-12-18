"""c51_05: the service strip along bul. Асен Йорданов - garages, a shop, car washes
and the 110 kV line that crosses the cell on its way out of the district.

The power=line and its tower (D.points "tower") are rendered by nobody yet, so
this file builds the tower and the conductors; the open car-wash bay mapped at
the east end of w306228537 gets a steel canopy like the real ones here.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import D, ground, rng, cell_box

TOWER_H = 30.0
WIRE_ATT = 19.0
WIRE_TOP = 29.3
PHASES = (-2.8, 0.0, 2.8)


def _tower(m, x, y, lod):
    z0 = ground(x, y)
    if lod == 0:
        for lx, ly in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            leg = [(x + lx * 2.6, y + ly * 2.6, z0), (x + lx * .7, y + ly * .7, z0 + 24.0),
                   (x + lx * .4, y + ly * .4, z0 + TOWER_H)]
            m.tube("metal_dark", leg, .14, sides=4, color="#787e83")
        for zz, hw in ((2.0, 2.5), (7.0, 2.1), (12.0, 1.7), (17.0, 1.3), (21.0, 1.0), (24.0, .8)):
            ring = [(x - hw, y - hw, z0 + zz), (x + hw, y - hw, z0 + zz),
                    (x + hw, y + hw, z0 + zz), (x - hw, y + hw, z0 + zz)]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                m.tube("metal_dark", [a, b], .07, sides=3, color="#787e83")
        for zz, hw in ((WIRE_ATT, 3.4), (25.0, 2.4)):
            for sgn in (-1, 1):
                m.tube("metal_dark", [(x, y + sgn * hw, z0 + zz), (x, y + sgn * (hw + .7), z0 + zz)],
                       .09, sides=3, color="#787e83")
        m.tube("metal_dark", [(x, y, z0 + 24.0), (x, y, z0 + TOWER_H + 1.5)], .10, sides=4, color="#787e83")
    else:
        m.tube("metal_dark", [(x, y, z0), (x, y, z0 + TOWER_H)], .9, sides=4, color="#6d7276")
        m.box("metal_dark", (x, y, z0 + WIRE_ATT), (7.0, .3, .3), 0, "#6d7276")


def _wire(m, a, b, za, zb, off, sag, bx):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 12))
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    pts = []
    for i in range(n + 1):
        t = i / n
        s = 4.0 * sag * t * (1 - t)
        x = min(max(a[0] + dx * t + nx * off, bx[0] + .01), bx[2] - .01)
        y = min(max(a[1] + dy * t + ny * off, bx[1] + .01), bx[3] - .01)
        pts.append((x, y, za + (zb - za) * t - s))
    m.tube("metal_dark", pts, .035, sides=3, caps=False, color="#5a5e62")


def _wash(m, x, y, lod):
    """Open car-wash bay: four posts, flat deck, two side screens, a pressure unit."""
    z0 = ground(x, y)
    w, d, h = 3.4, 5.2, 3.0
    for lx, ly in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.box("metal_dark", (x + lx * (w / 2 - .12), y + ly * (d / 2 - .12), z0 + h / 2),
              (.16, .16, h), 0, "#70767a")
    m.box("metal", (x, y, z0 + h + .07), (w + .5, d + .5, .14), 0, "#9aa0a2")
    if lod == 0:
        m.box("plastic", (x - w / 2 + .05, y, z0 + .95), (.08, d - .8, 1.9), 0, "#8fa39b")   # wind screen
        m.box("metal_dark", (x + w / 2 - .3, y + d / 2 - .8, z0 + .8), (.5, .8, 1.6), 0, "#5d6367")  # pump unit
        m.box("sign", (x, y - d / 2 - .10, z0 + h - .35), (1.8, .06, .45), 0, "#3c6e46")


def build(cell, m, lod):
    bx = cell_box(cell)
    # ---- 110 kV line over the cell
    line = None
    for l in D.lines:
        if (l.get("kind") or "") == "power=line" and any(bx.bounds[0] <= p[0] <= bx.bounds[2] and bx.bounds[1] <= p[1] <= bx.bounds[3] for p in l["pts"]):
            line = l; break
    if line:
        g = LineString([p[:2] for p in line["pts"]])
        clip = g.intersection(bx)
        runs = [q for q in getattr(clip, "geoms", [clip]) if q.geom_type == "LineString" and q.length > 1]
        towers = [p for p in D.points.get("tower", []) if p["cell"] == cell]
        for t in towers: _tower(m, t["x"], t["y"], lod)
        anchors = []
        for run in runs:
            cs = [tuple(c) for c in np.asarray(run.coords)[:, :2]]
            anchors.append(cs[0])
            for t in towers:
                if run.distance(Point(t["x"], t["y"])) < 2.0: anchors.append((t["x"], t["y"]))
            anchors.append(cs[-1])
        anchors.sort(key=lambda p: g.project(Point(p)))
        for a, b in zip(anchors[:-1], anchors[1:]):
            span = math.hypot(b[0] - a[0], b[1] - a[1])
            sag = min(4.5, span * .022)
            for off in PHASES:
                _wire(m, a, b, ground(*a) + WIRE_ATT, ground(*b) + WIRE_ATT, off, sag, bx.bounds)
            if lod == 0:
                _wire(m, a, b, ground(*a) + WIRE_TOP, ground(*b) + WIRE_TOP, 0.0, sag * .9, bx.bounds)
    # ---- the mapped car wash at the east end of the Еконт building
    _wash(m, 8540.6, -571.0, lod)


def place(cell):
    g = ground
    yield "furniture/bollard", 8538.0, -575.0, g(8538.0, -575.0), 0, 1.0
    yield "furniture/bollard", 8538.0, -572.5, g(8538.0, -572.5), 0, 1.0
    yield "furniture/bin_steel", 8541.0, -560.0, g(8541.0, -560.0), 0, 1.0
    yield "furniture/bin_steel", 8530.0, -559.0, g(8530.0, -559.0), 0, 1.0