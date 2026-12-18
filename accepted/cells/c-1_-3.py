"""Cell c-1_-3 — north end of the ring road (bul. Александър Пушкин / Околовръстен път).

What is here: a fenced sports centre with an open-air pool at the north-west, Фантастико
on the west side, 1970s-80s brick apartment blocks with garden courts in the middle,
small eat-halls and a row of garage co-ops along the service road in the south.

build() adds the small things the map data does not carry:
  * a concrete deck ring around the pool water,
  * worn soil desire lines from the apartment blocks to the nearest pavement,
  * two clotheslines in the garden courts (a real Bulgarian signature),
  * a concrete substation box by the garages.
place() adds benches, bins and the waste containers the bins data misses here.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

from ks import D, Mesh, ground, rng, surfaces

# ---------------------------------------------------------------- constants
DECK_RING = 1.6          # concrete walk around the pool, metres
DECK_DZ = 0.10           # deck above terrain (yard sits at 0.06)
PATH_DZ = 0.08           # worn soil paths above terrain
PATH_HALF_W = 1.0        # half width of a desire line
LINE_H = 2.05            # clothesline wire height
POST_R = 0.035           # clothesline post radius
WIRE_R = 0.012
SUB_POS = (-1922.0, -2003.0)          # substation by the garage row
SUB_SIZE = (2.6, 1.7, 2.3)            # body w, d, h

_S = {}                                  # surfaces cache


def _sf(cell):
    if cell not in _S:
        _S[cell] = surfaces(cell)
    return _S[cell]


_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13,
       "yard": 0.06, "grass": 0.06, "bare": 0.06, "industrial": 0.06, "soil": 0.06}


def _z(cell, x, y):
    """ground + the dz of the surface the object stands on"""
    S = _sf(cell)
    p = Point(x, y)
    for k in ("pavement", "path_paved", "cycleway", "carriageway", "yard", "grass", "bare", "industrial"):
        g = S.get(k)
        if g is not None and g.covers(p):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def _face(cell, x, y):
    """heading (deg) from (x, y) towards the nearest road - benches face it"""
    best, bd = 0.0, 1e18
    for r in D.roads:
        if len(r["pts"]) < 2 or r["kind"] in ("footway", "steps", "cycleway"):
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, math.degrees(math.atan2(q.y - y, q.x - x))
    return best


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    S = _sf(cell)
    step = 2.0 if lod == 0 else 4.0
    sides = 6 if lod == 0 else 4
    blds = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
    cut = shapely.union_all([S[k] for k in ("building", "carriageway", "pavement", "path_paved", "cycleway", "water") if k in S])

    # ---- concrete deck around the pool (sports centre, north-west)
    water = S.get("water")
    if water is not None and not water.is_empty:
        deck = water.buffer(DECK_RING).difference(water).difference(blds).difference(S.get("carriageway", shapely.Point(1e9, 1e9)))
        m.drape("concrete", deck, dz=DECK_DZ, step=step, color="#b6b2a6")
        # a short soil path from the deck to the sports hall door
        hall = next((b for b in D.buildings if b["cell"] == cell and b["id"] == "w516609902"), None)
        if hall is not None:
            h = hall.poly()
            p0 = deck.centroid
            p1 = h.exterior.interpolate(0.5, normalized=True)
            q = nearest_points(p0.buffer(30).centroid, h)[0]
            seg = LineString([tuple(p0.coords[0]), (q.x, q.y)]).buffer(0.8)
            m.drape("soil", seg.difference(cut), dz=PATH_DZ, step=step)

    # ---- worn desire lines: block centres to the nearest pavement
    pav = shapely.union_all([S[k] for k in ("pavement", "path_paved") if k in S])
    if not pav.is_empty:
        for bid in ("w484823789", "w484823859", "w353242813", "w430872259", "w484823865", "w484823820"):
            b = next((x for x in D.buildings if x["cell"] == cell and x["id"] == bid), None)
            if b is None:
                continue
            c = Point(b["centre"])
            q = nearest_points(c, pav)[1]
            if c.distance(q) > 26:
                continue
            seg = LineString([(c.x, c.y), (q.x, q.y)]).buffer(PATH_HALF_W, cap_style=2)
            m.drape("soil", seg.difference(cut), dz=PATH_DZ, step=step)

    if lod == 1:
        return m

    # ---- two clotheslines in the garden courts
    r = rng(cell, "line")
    for (ax, ay), (bx, by) in (((-1855.3, -2113.8), (-1855.3, -2121.2)), ((-1857.5, -2003.0), (-1847.0, -2004.6))):
        za = _z(cell, ax, ay)
        zb = _z(cell, bx, by)
        for (px, py), pz in (((ax, ay), za), ((bx, by), zb)):
            m.tube("metal_dark", [(px, py, pz), (px, py, pz + LINE_H + 0.1)], POST_R, sides)
        # one sagging wire between the posts
        n = 5
        pts = []
        for i in range(n):
            t = i / (n - 1)
            x = ax + (bx - ax) * t
            y = ay + (by - ay) * t
            z = za + (zb - za) * t + LINE_H - 0.10 * math.sin(math.pi * t)     # a little sag
            pts.append((x, y, z))
        m.tube("metal_dark", pts, WIRE_R, 4)
        # a few faded sheets on the wire
        for t in (0.22, 0.5, 0.78):
            if r.random() < 0.25:
                continue
            x = ax + (bx - ax) * t
            y = ay + (by - ay) * t
            z = za + (zb - za) * t + LINE_H - 0.10 * math.sin(math.pi * t)
            wd, ht = r.uniform(0.7, 1.1), r.uniform(0.9, 1.25)
            dx, dy = (bx - ax), (by - ay)
            L = math.hypot(dx, dy)
            ux, uy = dx / L * wd / 2, dy / L * wd / 2
            col = r.choice(("#c9c3b4", "#8d99a2", "#a8695c", "#9aa08d", "#b4a98f"))
            m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z), (x + ux, y + uy, z - ht), (x - ux, y - uy, z - ht), color=col)

    # ---- concrete substation by the garage row
    x, y = SUB_POS
    z0 = float(ground(x, y))
    w, d, h = SUB_SIZE
    m.box("concrete", (x, y, z0 + 0.09), (w + 0.25, d + 0.25, 0.18), color="#a5a196")           # plinth
    m.box("concrete", (x, y, z0 + 0.18 + h / 2), (w, d, h), color="#b1ada1")                    # body
    m.box("concrete", (x, y, z0 + 0.18 + h + 0.05), (w + 0.12, d + 0.12, 0.10), color="#98948a")  # lid
    for s in (-1, 1):                                                                             # louvre vents
        m.box("metal_dark", (x + s * w * 0.28, y - d / 2 - 0.015, z0 + 0.18 + h * 0.62), (0.62, 0.03, 0.34), color="#6d6a63")
    m.box("metal_dark", (x - w / 2 - 0.015, y, z0 + 0.18 + h * 0.5), (0.03, 0.55, 1.7), color="#7c7870")   # door seam side
    return m


# ---------------------------------------------------------------- place
def place(cell):
    yield "furniture/bench", -1977.0, -2069.5, _z(cell, -1977.0, -2069.5), 0.0, 1.0            # pool yard, faces the pool
    yield "furniture/bench", -1883.0, -2190.5, _z(cell, -1883.0, -2190.5), _face(cell, -1883.0, -2190.5), 1.0
    yield "furniture/bench", -1934.5, -2021.5, _z(cell, -1934.5, -2021.5), _face(cell, -1934.5, -2021.5), 1.0
    yield "furniture/bin_steel", -1963.0, -2092.0, _z(cell, -1963.0, -2092.0), 25.0, 1.0        # Фантастико entrance
    yield "furniture/bin_steel", -1970.0, -2074.5, _z(cell, -1970.0, -2074.5), 0.0, 1.0         # pool gate side
    yield "furniture/container", -1910.0, -2006.0, _z(cell, -1910.0, -2006.0), 38.0, 1.0        # garage row
    yield "furniture/trashbag", -1908.4, -2004.9, _z(cell, -1908.4, -2004.9), 130.0, 0.9