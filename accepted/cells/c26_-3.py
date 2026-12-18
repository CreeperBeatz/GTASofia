"""c26_-3 - the back of the zoo: the serpentine bird pavilion ("Птици") gets its cage
frame (posts, cross beams and rails over the shed roof, wood, weathered), and a few
benches and a picnic table appear along the east and south paths of the aviary."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng

WOOD = ["#7d6c52", "#6b5d49", "#8a7859", "#75654c"]     # weathered cage wood
RAIL = "#5f5648"


def _aviary():
    b = D.by_id["w231915118"]
    return b, Polygon(b["ring"])


def build(cell, m, lod):
    b, poly = _aviary()
    ext = poly.exterior
    z1 = b.z1                       # top of the shed walls
    top = z1 + 2.6                  # cage head
    step = 2.8 if lod == 0 else 5.6
    r = rng("c26_-3", "aviary-cage")
    pts = [ext.interpolate(d) for d in np.arange(0.0, ext.length, step)]
    n = len(pts)
    if n < 8: return
    cols = [r.choice(WOOD) for _ in pts]
    # uprights from just under the eaves to the cage head
    for i, p in enumerate(pts):
        m.box("wood", (p.x, p.y, (z1 - .6 + top) / 2), (.14, .14, top - z1 + .6), 0, cols[i])
    if lod == 0:
        # cross beams over the corridor at every upright
        for i, p in enumerate(pts):
            q0, q1 = pts[i - 1], pts[(i + 1) % n]
            t = np.array([q1.x - q0.x, q1.y - q0.y])
            if not np.hypot(*t): continue
            t /= np.hypot(*t)
            nrm = np.array([-t[1], t[0]])
            if not poly.contains(Point(p.x + nrm[0] * .4, p.y + nrm[1] * .4)): nrm = -nrm
            inter = LineString([(p.x, p.y), (p.x + nrm[0] * 14, p.y + nrm[1] * 14)]).intersection(poly.boundary)
            geoms = inter.geoms if inter.geom_type == "MultiPoint" else ([inter] if inter.geom_type == "Point" else [])
            best, bd = None, .6
            for g in geoms:
                d = math.hypot(g.x - p.x, g.y - p.y)
                if d > bd: bd, best = d, g
            if best is not None:
                m.tube("wood", [(p.x, p.y, top), (best.x, best.y, top)], .05, 4, WOOD[1])
        # rail lines all round, dense enough to read as a cage from far off
        for h in (top, top - .55, top - 1.1, top - 1.65, top - 2.2):
            for i in range(n):
                p, q = pts[i], pts[(i + 1) % n]
                m.tube("wood", [(p.x, p.y, h), (q.x, q.y, h)], .045, 4, RAIL)


def place(cell):
    g = ground
    # benches under the trees beside the east path, looking at the bird house
    yield "furniture/bench", 3529, -2016, g(3529, -2016) + .06, 180, 1.0
    yield "furniture/bench_iron", 3529, -2028, g(3529, -2028) + .06, 180, 0.96
    yield "furniture/bin_steel", 3528, -2022, g(3528, -2022) + .06, 20, 1.0
    # south path: a bench and a picnic table in the shade
    yield "furniture/bench", 3487, -2110, g(3487, -2110) + .06, 117, 1.0
    yield "furniture/picnic_table", 3490.5, -2113.5, g(3490.5, -2113.5) + .06, 30, 1.0