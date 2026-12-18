"""Cell c-7_-1 — Gardova glava West, east end.

The worn everyday layer the map data does not carry: dirt paths through the
courtyard west of Белоток (by the 7-floor tower), through the middle courtyard
between the garage rows, along the south yard by the river, clothes lines by
the garages and the shed, small fenced vegetable plots in the yard gaps, and
benches / bins / shrubs where people actually sit. The бул. Цар Борис III
corridor in the north keeps its mapped surfaces. Nothing here touches traffic
lanes or the inside of buildings.
"""
import math

import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/grass/bare (all at 0.06 or less): 3 cm clear
PATH_W = 1.5            # half-width of the worn ribbon
FENCE_H = 0.5           # low vegetable plot fence: crops must show over it
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.6, 5.0
ROW_H = 0.45            # crop rows inside the plots
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths: (points, width multiplier)
PATHS = [
    # west courtyard: from the tower round past the house row to the shed
    ([(-3172, -1744), (-3180, -1736), (-3186, -1727), (-3188, -1717),
      (-3186, -1707), (-3182, -1697)], 1.0),
    ([(-3180, -1736), (-3188, -1740)], 0.7),                 # spur to w170854224
    # middle courtyard: between the garages w536176802 / w364581197 and the houses
    ([(-3138, -1736), (-3130, -1728), (-3125, -1721), (-3127, -1712),
      (-3135, -1706), (-3141, -1702)], 0.9),
    # north yard under the Цар Борис III embankment
    ([(-3190, -1772), (-3170, -1766), (-3152, -1762)], 0.8),
    # south yard by the river
    ([(-3182, -1646), (-3162, -1639), (-3142, -1633), (-3122, -1628), (-3104, -1624)], 0.9),
    ([(-3090, -1620), (-3070, -1615), (-3050, -1610)], 0.7),
]

# clothes lines: (post_a, post_b, n_posts)
LINES = [
    ((-3132, -1716), (-3125, -1717), 2),    # by the garage w536176802
    ((-3139, -1701), (-3132, -1702), 2),    # by the garage w364581197
    ((-3196, -1697), (-3189, -1698), 2),    # by the garage w170854322
]

# vegetable plots: (centre x, centre y, rotation deg) — kept only if fully inside a yard/grass
PLOTS = [
    (-3182, -1644, 0), (-3175, -1642, 0), (-3168, -1645, 0),
    (-3188, -1638, 0), (-3190, -1720, 90), (-3190, -1712, 90),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", -3183.0, -1712.0, 170, 0.95),
    ("furniture/bench", -3133.0, -1708.0, 250, 0.95),
    ("furniture/bin_steel", -3134.0, -1714.0, 0, 1.0),
    ("furniture/bin_steel", -3186.0, -1701.0, 0, 1.0),
    ("trees/shrub", -3177.0, -1731.0, 0, 1.0),
    ("trees/shrub", -3147.0, -1710.0, 0, 0.9),
    ("trees/shrub", -3130.0, -1634.0, 0, 0.85),
    ("trees/fruit", -3189.0, -1682.0, 0, 0.9),
]

# classes the worn paths drape over (all at dz 0.06 or less)
PATH_GROUND = ("yard", "grass", "bare")
# classes a prop must stand on
PROP_GROUND = ("yard", "grass", "bare")


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, parking, tram and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps", "tram_bed"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _ground_geoms(sf):
    geoms = [sf[k] for k in PATH_GROUND if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(geoms) if geoms else None


def build(cell, m, lod):
    sf = surfaces(cell)
    gg = _ground_geoms(sf)
    if gg is None:
        return
    r = rng(cell, "courtyards")

    # ---- worn dirt paths, draped 3 cm over the yard / grass / bare
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(gg)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
        posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(len(posts) - 1):
            x0, y0 = posts[i]; x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)

    # ---- small fenced vegetable plots in the yard gaps
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not gg.contains(rect):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        zs = [ground(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
              ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
               (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(zs) + .09          # soil 3 cm over the ground drape, never coplanar
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):                                   # fence boards
            p, q = ring[i], ring[(i + 1) % 4]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", (mx, my, ztop + FENCE_H / 2 - .05), (L, FENCE_T, FENCE_H),
                  rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 3)                       # 2-4 crop rows per plot
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow      # never hugging the fence
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            # natural grass green, lightened a touch so rows read as crops not hedges
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01),
                  (L, .4 + .1 * r.random(), ROW_H), rot=ang, color=tint, bottom=False)


def place(cell):
    sf = surfaces(cell)
    pg = shapely.union_all([sf[k] for k in PROP_GROUND
                            if sf.get(k) is not None and not sf[k].is_empty])
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        if shapely.contains(pg, Point(x, y)):
            z += 0.06                                          # stands on the yard, not the dirt
        yield name, x, y, z, rot, sc