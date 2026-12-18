"""c39_-25: the quiet villa rows east of Проф. Теодор Горанов, behind the long estate
wall. Place details: concrete drives to the houses, worn paths, pool decks with a
bench, clothes lines by the garage court, a bench and bin at the road bend."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DRIVE_DZ = .08
PATH_DZ = .07


def _surf(cell, x, y):
    sf = surfaces(cell)
    for k in ("carriageway", "parking", "pavement", "path_paved", "path_unpaved", "grass",
              "yard", "wood", "bare", "water", "building", "flowerbed", "playground"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return {"carriageway": .0, "parking": .0, "pavement": .13, "path_paved": .13,
                    "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
                    "bare": .04, "water": -.6, "building": .06, "flowerbed": .06,
                    "playground": .06}[k]
    return .06


def _nearest_road(c, dmax=45):
    best = None
    for r in R.drivable():
        if r["tunnel"] or r["bridge"]:
            continue
        L = R.line(r)
        d = L.distance(c)
        if d < dmax and (best is None or d < best[0]):
            best = (d, r, L)
    return best


def _front(b):
    poly = b.poly(); c = poly.centroid
    nb = _nearest_road(c)
    if nb is None:
        return None
    d, r, L = nb
    p0 = L.interpolate(L.project(c))
    v = np.array([c.x - p0.x, c.y - p0.y]); nv = float(np.hypot(*v))
    if nv < .5:
        return None
    v /= nv
    start = np.array([p0.x, p0.y]) + v * (r["width"] / 2 - .3)
    end = poly.exterior.interpolate(poly.exterior.project(Point(start)))
    return start, np.array([end.x, end.y]), r, L


def _way(m, b, width, mat, dz, color, step=4):
    fr = _front(b)
    if fr is None:
        return
    start, end, road, L = fr
    g = LineString([tuple(start), tuple(end)]).buffer(width / 2, cap_style=2)
    g = g.difference(shapely.buffer(L, road["width"] / 2)).difference(b.poly().buffer(.15)).intersection(cell_box(b["cell"]))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, step, color)


def _clothesline(m, a, b2):
    """two steel posts and a wire across a side yard"""
    for p in (a, b2):
        m.box("metal", (p[0], p[1], ground(*p) + 1.1), (.05, .05, 2.2), 0, "#7a7d80")
    m.tube("rail", [(a[0], a[1], ground(*a) + 2.15), (b2[0], b2[1], ground(*b2) + 2.1)], .008, 4, "#8b8e91")


DRIVES = ["w171854483", "w171854495", "w171854519", "w171854481", "w395179804",
          "w171854504", "m2606113494", "w395179795", "w171854465", "w171854524",
          "w171854451", "w171854482", "w171854457", "w171854501", "w804317846", "w171854477"]
PATHS = ["w171854483", "w171854465", "w804321074", "w804321075"]
LINES = [(6066.0, -6502.0, 6071.0, -6500.0), (6086.0, -6455.0, 6091.0, -6452.0)]


def build(cell, m, lod):
    r = rng(cell, "details")
    for bid in DRIVES:
        b = D.by_id[bid]
        _way(m, b, 3.0, "concrete", DRIVE_DZ, "#a5a199" if r.random() < .5 else "#9b978f", 8 if lod else 4)
    for bid in PATHS:
        _way(m, D.by_id[bid], 1.1, "gravel", PATH_DZ, "#c9c4ba", 8 if lod else 4)
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=swimming_pool":
            ring = a.get("pts") or a.get("ring")
            g = Polygon(ring)
            deck = g.buffer(1.3).difference(g.buffer(.1)).intersection(cell_box(cell))
            if not deck.is_empty:
                m.drape("paving_slab", deck, .10, 8 if lod else 3)
    for x0, y0, x1, y1 in LINES:
        if _surf(cell, (x0 + x1) / 2, (y0 + y1) / 2) in ("yard", "bare", "grass"):
            _clothesline(m, (x0, y0), (x1, y1))


def place(cell):
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=swimming_pool":
            ring = a.get("pts") or a.get("ring")
            g = Polygon(ring)
            c = g.centroid
            p = g.exterior.interpolate(g.exterior.project(c))
            v = np.array([c.x - p.x, c.y - p.y]); nv = float(np.hypot(*v)) or 1
            x, y = c.x + v[0] / nv * 1.0, c.y + v[1] / nv * 1.0
            yield "furniture/bench", x, y, ground(x, y) + .10, math.degrees(math.atan2(v[1], v[0])) + 180, 1
    # bench + bin at the bend of the service road, looking over the roofs
    x, y = 6108.0, -6427.0
    out = R.push_out(x, y, 1.0)
    if out:
        x, y = out
        yield "furniture/bench", x, y, ground(x, y), 120, 1
        yield "furniture/bin_steel", x + 2.0, y - 1.5, ground(x + 2.0, y - 1.5), 0, 1