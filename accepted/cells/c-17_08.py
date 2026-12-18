"""c-17_08: the open west edge of the suburb — one dusty utility shed by the field,
a farm track (kind=track, no shared surface) worn into the grass with two dark ruts,
a rail fence and wood pile around the shed, rocks by the track. Heights from ground();
nothing raised inside a lane or a building."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit

TRACK = "w399134393"
SHED = "w441537019"

SOIL = "#c7b697"          # dry earth of the field track, lighter than the worn paths
RUT = "#a29174"           # compressed darker earth of the wheel ruts
WOODT = ["#8a6a42", "#7c6240", "#96784e", "#6f5a3e"]      # weathered fence boards
STONE = ["#a29b91", "#989187", "#aea79b"]


def _line(r):
    return LineString([p[:2] for p in r["pts"]])


def _resample(pts, step):
    L = LineString(pts)
    n = max(2, int(L.length / step) + 1)
    return [L.interpolate(L.length * i / (n - 1)) for i in range(n)]


def _gz(P):
    return [ground(float(p[0]), float(p[1])) for p in P]


def _rail_fence(m, P, z, h, lod, r):
    """posts + three horizontal boards; lod1 collapses to flat cards like the barriers"""
    col = r.choice(WOODT)
    if lod:
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            m.quad("flat", (a[0], a[1], z[i]), (b[0], b[1], z[i]), (b[0], b[1], z[i] + h), (a[0], a[1], z[i] + h), col)
        return
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = math.dist(a, b)
        if L < .3:
            continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        za, zb = z[i], z[i + 1]
        for hgt, th in ((.35, .10), (.80, .10), (h - .12, .14)):
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + hgt), (L + .06, .05, th), ang, r.choice(WOODT))
    for (x, y), zg in zip(P, z):
        m.box("wood", (x, y, zg + h / 2 - .05), (.10, .10, h), 0, col)


def build(cell, m, lod):
    bx = cell_box(cell)
    clip = bx.buffer(1.8)
    r = rng(cell, "track")

    # ---- the farm track: bare earth ribbon + two wheel ruts, following the data line
    rec = next((q for q in D.roads if q["id"] == TRACK), None)
    if rec is not None:
        L = _line(rec)
        parts = [g for g in (L.intersection(clip).geoms if L.intersection(clip).geom_type == "MultiLineString" else [L.intersection(clip)])
                 if g.geom_type == "LineString" and g.length > 8]
        for q in parts:
            P = _resample(q.coords, 3.0)
            bed = q.buffer(1.7, cap_style=2, join_style=2).intersection(clip)
            m.drape("soil", bed, .02, 8 if lod else 4, SOIL)
            if not lod:
                for s in (-1, 1):                                   # ruts at the wheel gauge
                    # offset polyline by the local normal
                    off = []
                    for i, p in enumerate(P):
                        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
                        d = np.array([b.x - a.x, b.y - a.y])
                        n = np.linalg.norm(d)
                        if n < 1e-6:
                            d = np.array([1.0, 0.0])
                            n = 1.0
                        off.append((p.x - d[1] / n * .78 * s, p.y + d[0] / n * .78 * s))
                    g = LineString(off).buffer(.18, cap_style=2).intersection(clip)
                    if not g.is_empty:
                        m.drape("soil", g, .05, 6, RUT)

    # ---- the shed: rail fence of its yard, gate gap on the east, wood pile, rocks
    b = D.by_id.get(SHED)
    if b is not None:
        poly = Polygon(b.ring)
        yard = poly.buffer(3.0, join_style=2).intersection(clip)
        ring = list(yard.exterior.coords)[:-1]
        # start the loop at the east corner and leave a gap there for the gate
        ang = [math.degrees(math.atan2(q[1] - ring[0][1], q[0] - ring[0][0])) for q in ring]
        i0 = int(np.argmax([q[0] for q in ring]))
        ring = ring[i0:] + ring[:i0]
        n = len(ring)
        mx = max(q[0] for q in ring)
        gap = {i for i in range(n) if (ring[i][0] + ring[(i + 1) % n][0]) / 2 > mx - 2.0}   # the east side stays open
        if not gap:
            gap = {1}
        for i in range(n):
            j = (i + 1) % n
            if i in gap:
                continue
            P = [ring[i], ring[j]]
            z = _gz(P)
            _rail_fence(m, P, z, 1.25, lod, rng(SHED, "fence", i))
        if not lod:
            # gate posts at the gap, a wood pile and rocks inside
            g0 = min(gap)
            for i in (g0, (max(gap) + 1) % n):
                x, y = ring[i]
                zg = ground(x, y)
                m.box("wood", (x, y, zg + .7), (.12, .12, 1.5), 0, "#7c6240")
            c = poly.centroid
            px, py = c.x - 1.0, c.y + 5.6                            # between the shed and the fence
            if not poly.buffer(.3).contains(Point(px, py)):
                for k in range(4):                                   # stacked logs
                    m.tube("bark", [(px - .8, py + .12 * k, ground(px, py) + .16 + .24 * k), (px + .8, py + .12 * k, ground(px, py) + .16 + .24 * k)], .11, 6)
            for k in range(5):                                       # field rocks
                x, y = c.x - 2.5 + rng(SHED, "rock", k).uniform(-2, 4), c.y + rng(SHED, "rock2", k).uniform(-3, 3)
                if clip.contains(Point(x, y)) and not poly.buffer(.3).contains(Point(x, y)):
                    m.prism("stone", [(x - .3, y - .22), (x + .3, y - .2), (x + .32, y + .25), (x - .28, y + .22)],
                            ground(x, y) - .05, ground(x, y) + .22, [], color=rng(SHED, "rock3", k).choice(STONE))

    # ---- a worn footpath from the shed door towards the track
    if rec is not None and b is not None:
        L = _line(rec)
        c = Polygon(b.ring).centroid
        q = L.interpolate(L.project(c))
        door = min((Point(*p) for p in b.ring), key=lambda p: p.distance(q))
        line = LineString([door, q])
        g = line.buffer(.55, cap_style=2).intersection(clip).difference(Polygon(b.ring).buffer(.4))
        if not g.is_empty and g.area > 2:
            m.drape("soil", g, .02, 8 if lod else 4, "#c9b795")


def place(cell):
    return []