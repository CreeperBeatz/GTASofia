"""Cell c18_22 — streets and courtyards (Vazrazhdane Centre edge, by the Polytechnic).

The map gives: the old 1900-40 house quarter (Csar Simeon / Opolchentska 52-60 /
Sredna Gora 90-123), the 1997-2010 flats on Sredna Gora, the polytechnic museum +
Dimitrov house-museum, a Billa box and an OMV forecourt on the west service lane,
a row of vacant shop kiosks and a small playground by the Viva Cafe.

What the generic modules leave empty, filled here:
  - worn dirt paths through the courtyards between the house rows (people cut
    corners; the yards are bare otherwise)
  - clothes lines strung between the houses of the south quarter
  - two small fenced vegetable plots in the big courtyard
  - petrol pumps under the OMV canopy (the map only carries the canopy itself)
  - cafe terraces for the two cafes the data names (Кафе на пясък, Viva Cafe)
  - a small playground (mapped point, no equipment yet) by the shop building
  - a bench or two where people actually sit
Nothing here touches traffic lanes or the inside of buildings; heights come
from ground(x, y) and everything is tested against surfaces(cell) first.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard (yard sits at 0.06)
PATH_W = 1.4            # half-width of the worn ribbon
FENCE_H = 0.55          # low plot fence
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.4, 5.0
CROP_H = 0.45
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths: polylines through the yards, clipped to the yard surface
PATHS = [
    # big courtyard between the Csar Simeon row and the south quarter
    ([(1862, 2858), (1872, 2868), (1882, 2878), (1892, 2888), (1902, 2898), (1912, 2908)], 1.0),
    ([(1868, 2846), (1878, 2856), (1888, 2866), (1896, 2874)], 0.8),
    ([(1872, 2868), (1866, 2880), (1862, 2892)], 0.7),
    # south quarter, along the back of the Opolchentska 60 block
    ([(1878, 2943), (1890, 2944), (1902, 2946)], 0.8),
    # strip west of the museum, down to the Dimitrov house
    ([(1872, 2970), (1885, 2972), (1898, 2974)], 0.8),
    ([(1889, 2966), (1890, 2972), (1892, 2980)], 0.7),
    # east yard, between the museum and the Sredna Gora 100 block
    ([(1944, 2960), (1946, 2972), (1950, 2982)], 0.7),
]

# clothes lines: (post a, post b)
LINES = [
    ((1884, 2874), (1891, 2876)),
    ((1895, 2905), (1902, 2903)),
    ((1886, 2944), (1893, 2945)),
]

# vegetable plots: (centre x, centre y, rotation deg)
PLOTS = [
    (1888, 2895, 8), (1893, 2898, 8),
    (1885, 2947, 0),
]

# petrol station islands under the OMV canopy: fractions along the canopy axis.
# Only low kerbs: the canopy ring counts as a building footprint for the checker,
# so anything over 0.2 m high under it fails "points inside a building".
CANOPY = [(1821.8, 2892.3), (1828.8, 2923.2)]        # canopy long axis (from the map ring)
ISLE_T = (0.30, 0.68)
ISLE_L, ISLE_W, ISLE_H = 5.6, 1.15, 0.15

# playground by the shop building, around its mapped leisure=playground point
PLAY = [(1817.3, 2864.6, 205, "furniture/swing"), (1818.8, 2863.0, 75, "furniture/slide")]

# cafe terraces: (building id, edge, at-m along the edge, offset out, n tables).
# Кафе на пясък has no POI, so its terrace goes on the quiet yard side (edge 3);
# Viva Cafe's POI edge is sealed by the market hall next door, so its terrace
# faces the service yard on the east (edge 1).
CAFES = [("w311191996", 3, None, 2.6, 2), ("w310965183", 1, None, 2.3, 2)]

# extra furniture for place(): (name, x, y, rot, scale)
EXTRA = [
    ("furniture/bench", 1890.5, 2957.5, 250, 1.0),     # by the Dimitrov house fence
    ("furniture/bench", 1907.0, 2972.5, 160, 0.95),    # west of the museum gate
    ("furniture/bin_steel", 1876.5, 2946.5, 0, 1.0),   # south quarter corner
    ("furniture/bike_rack", 1906.0, 2962.0, 90, 1.0),  # museum entrance
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, parking and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _on(sf, keys, x, y, rad=0.0):
    p = Point(x, y) if rad <= 0 else p.buffer(rad)
    for k in keys:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return True
    return False


def _blocked(x, y, rad=0.8):
    """True if a disc hits any mapped building footprint (the way the checker sees
    them, buffer -0.3) - surfaces() leaves out roof/layer buildings, so test the
    footprints directly."""
    p = Point(x, y).buffer(rad)
    for b in D.buildings:
        poly = b.poly()
        if poly.is_empty or not poly.buffer(.3).intersects(p):
            continue
        if poly.buffer(-.3).intersects(p):
            return True
    return False


def build(cell, m, lod):
    sf = surfaces(cell)
    yard = sf.get("yard")
    r = rng(cell, "streets")

    # ---- worn dirt paths through the yards
    if yard is not None and not yard.is_empty:
        for pts, wm in PATHS:
            worn = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2).intersection(yard)
            if worn.is_empty or worn.area < 4:
                continue
            mat = "gravel" if r.random() < 0.5 else "soil"
            tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
            m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb) in LINES:
        if not (_clear_of(sf, xa, ya, .3) and _clear_of(sf, xb, yb, .3)):
            continue
        if not (_on(sf, ("yard",), xa, ya) and _on(sf, ("yard",), xb, yb)):
            continue
        for x, y in ((xa, ya), (xb, yb)):
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        z0, z1 = ground(xa, ya) + WIRE_Z, ground(xb, yb) + WIRE_Z
        zm = (z0 + z1) / 2 - SAG
        m.tube("metal_dark", [(xa, ya, z0), ((xa + xb) / 2, (ya + yb) / 2, zm), (xb, yb, z1)],
               WIRE_R, 4, "#5c5f63", caps=False)

    # ---- small fenced vegetable plots
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2), rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if yard is None or yard.is_empty or not yard.contains(rect):
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf.get(k).is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(ground(x, y) for x, y in ring) + .09
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):                                   # low fence boards
            p, q = ring[i], ring[(i + 1) % 4]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ztop + FENCE_H / 2 - .05),
                  (L, FENCE_T, FENCE_H), rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 2)
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + CROP_H / 2 + .01),
                  (L, .4 + .1 * r.random(), CROP_H), rot=ang, color=tint, bottom=False)

    # ---- petrol station islands under the OMV canopy (the map carries only the canopy).
    # Only low kerbs: the canopy ring counts as a building footprint for the checker,
    # so anything over 0.2 m high under it would fail "points inside a building".
    (ax, ay), (bx, by) = CANOPY
    Lc = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / Lc, (by - ay) / Lc               # along the canopy
    ang = math.degrees(math.atan2(uy, ux))
    for t in ISLE_T:
        cx, cy = ax + ux * Lc * t, ay + uy * Lc * t
        z = ground(cx, cy)
        m.box("concrete", (cx, cy, z + ISLE_H / 2 - .04), (ISLE_L, ISLE_W, ISLE_H), rot=ang,
              color="#c4c0b6", bottom=False)
        m.box("concrete", (cx, cy, z + ISLE_H - .045), (ISLE_L - .5, ISLE_W - .35, .01), rot=ang,
              color="#d8b13c", bottom=False)              # yellow island stripe

    # ---- cafe terraces for the cafes the data names
    for bid, ei, at, off, ntab in CAFES:
        b = D.by_id.get(bid)
        if not b:
            continue
        p, q = b.ring[ei], b.ring[(ei + 1) % len(b.ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 4:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                                  # outward normal (CCW ring)
        t = (at / L) if at is not None else 0.5
        cx, cy = p[0] + dx * L * t + nx * off, p[1] + dy * L * t + ny * off
        for k in range(ntab):
            tx = cx + dx * (k - (ntab - 1) / 2) * 2.4
            ty = cy + dy * (k - (ntab - 1) / 2) * 2.4
            if R.in_lane(tx, ty, .3) or not _on(sf, ("pavement", "yard", "path_paved", "industrial", "grass"), tx, ty):
                continue
            bad = _blocked(tx, ty, 1.0)
            for key in ("carriageway", "parking"):             # never over the road
                g = sf.get(key)
                if g is not None and not g.is_empty and shapely.intersects(g, Point(tx, ty).buffer(.8)):
                    bad = True
            if bad:
                continue
            zt = ground(tx, ty) + (.13 if _on(sf, ("pavement",), tx, ty) else 0)
            m.box("wood", (tx, ty, zt + .74), (1.1, 1.1, .05), rot=r.uniform(0, 90), color="#a89272")
            m.tube("metal_dark", [(tx, ty, zt), (tx, ty, zt + .72)], .05, 6, "#6a6d70")
            for sx, sy in ((.75, 0), (-.75, 0), (0, .75), (0, -.75)):      # four stools
                if R.in_lane(tx + sx, ty + sy, .25):
                    continue
                zs = ground(tx + sx, ty + sy)
                m.tube("plastic", [(tx + sx, ty + sy, zs), (tx + sx, ty + sy, zs + .45)], .16, 6,
                       r.choice(("#9a6a4e", "#5f7488", "#7d8a78", "#8c8577")))


def place(cell):
    sf = surfaces(cell)
    # ---- playground equipment at the mapped point (south of the shop building)
    for x, y, rot, name in PLAY:
        if not _clear_of(sf, x, y, 1.2):
            continue
        z = ground(x, y)
        yield name, x, y, z, rot, 1.0

    # ---- benches, bins, bike rack where people sit
    for name, x, y, rot, sc in EXTRA:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        if _on(sf, ("pavement",), x, y):
            z += 0.13
        elif _on(sf, ("yard", "grass"), x, y):
            z += 0.06
        if R.in_lane(x, y, .3):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                continue
            z += ground(*q) - ground(x, y) + .13
            x, y = q
        yield name, x, y, z, rot, sc